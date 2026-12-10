"""Durable batch queue. API responses are cached before any rows are consumed."""
import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from dotenv import dotenv_values
from .__main__ import inside
from .api import APIError, YouTubeClient, normalize
from .core import Matcher, process, video_id
from .export import export

def save(path, state):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix('.tmp')
    with temp.open('w', encoding='utf-8') as handle:
        json.dump(state, handle, ensure_ascii=False)
        handle.flush()
        os.fsync(handle.fileno())
    temp.replace(path)

def new_state(start, end, words):
    return {'version':1, 'start':start, 'end':end, 'abbreviations':words, 'rows':[], 'sources':{},
            'tasks':[], 'pending':[], 'errors':[], 'search_cache':{}, 'quota_estimate':0, 'request_counts':{}}

def add_source(state, vid, origin):
    if vid in state['sources']:
        return
    state['sources'][vid] = {'video_id':vid, 'video_url':f'https://www.youtube.com/watch?v={vid}', 'origin':origin, 'status':'queued',
                             'nextPageToken':None, 'top_level_complete':False, 'replies_deferred':0}
    state['tasks'].append({'resource':'videos', 'video_id':vid, 'params':{'part':'snippet,contentDetails,statistics,status','id':vid}})

def expand(state, task, page):
    vid = task['video_id']
    source = state['sources'][vid]
    resource = task['resource']
    items = page.get('items', [])
    if resource == 'videos':
        if not items:
            source['status'] = 'unavailable'
            state['errors'].append({'video_id':vid, 'reason':'videoNotFoundOrUnavailable'})
            return
        v = items[0]
        sn = v.get('snippet', {})
        source['metadata'] = {'video_id':vid, 'video_title':sn.get('title'), 'channel_id':sn.get('channelId'), 'channel_title':sn.get('channelTitle'),
                              'video_published_at':sn.get('publishedAt'), 'api_video_json':json.dumps(v, ensure_ascii=False)}
        source['status'] = 'collecting'
        state['tasks'].append({'resource':'commentThreads', 'video_id':vid, 'params':{'part':'snippet','videoId':vid,'maxResults':20,'order':'time','textFormat':'plainText'}})
        return
    metadata = source['metadata']
    if resource == 'commentThreads':
        for thread in items:
            ts = thread.get('snippet', {})
            top = ts.get('topLevelComment', {})
            if top.get('id'):
                state['pending'].append(normalize(top, metadata, ts))
                if ts.get('totalReplyCount', 0):
                    state['tasks'].append({'resource':'comments','video_id':vid,'params':{'part':'snippet','parentId':top['id'],'maxResults':100,'textFormat':'plainText'}})
    else:
        state['pending'].extend(normalize(c, metadata) for c in items if c.get('id'))
    if page.get('nextPageToken'):
        state['tasks'].append({**task, 'params':{**task['params'], 'pageToken':page['nextPageToken']}})

def run_queue(state, client, checkpoint, max_comments, per_video, max_videos, include_replies=True, page_size=None):
    seen = {r['comment_id'] for r in state['rows']}
    counts = {v:sum(r['video_id']==v for r in state['rows']) for v in state['sources']}
    allowed = set(list(state['sources'])[:max_videos])
    def eligible(vid):
        return vid in allowed and counts.get(vid, 0) < per_video
    while len(state['rows']) < max_comments:
        index = next((i for i,r in enumerate(state['pending']) if eligible(r['video_id']) and (include_replies or not r.get('is_reply'))), None)
        if index is not None:
            row = state['pending'].pop(index)
            if row['comment_id'] not in seen:
                seen.add(row['comment_id'])
                state['rows'].append(row)
                counts[row['video_id']] = counts.get(row['video_id'], 0)+1
            save(checkpoint, state)
            continue
        index = next((i for i,t in enumerate(state['tasks']) if eligible(t['video_id']) and (include_replies or t['resource'] != 'comments')), None)
        if index is None:
            break
        task = state['tasks'][index]
        params = dict(task['params'])
        if page_size and task['resource'] in {'commentThreads','comments'}:
            params['maxResults'] = min(page_size, max_comments-len(state['rows']), per_video-counts.get(task['video_id'],0))
        try:
            page = client.get(task['resource'], **params)
        except APIError as exc:
            state['errors'].append({'video_id':task['video_id'], 'reason':exc.reason,'status':exc.status,'at':datetime.now(timezone.utc).isoformat()})
            save(checkpoint, state)
            if exc.reason in {'commentsDisabled','videoNotFound','forbidden'}:
                state['tasks'] = [t for t in state['tasks'] if t['video_id'] != task['video_id']]
                state['sources'][task['video_id']]['status'] = 'unavailable'
                save(checkpoint, state)
                continue
            break
        state['tasks'].pop(index)
        if state.get('cache_responses'):
            state.setdefault('response_cache', []).append({'resource':task['resource'], 'video_id':task['video_id'], 'params':params, 'response':page})
        expand(state, task, page)
        save(checkpoint, state)
    for vid, source in state['sources'].items():
        if source['status'] != 'unavailable':
            outstanding = any(t['video_id']==vid for t in state['tasks']+state['pending'])
            source['status'] = 'paused' if outstanding else 'complete'
        source['nextPageToken'] = next((t['params'].get('pageToken') for t in state['tasks'] if t['video_id']==vid and t['resource']=='commentThreads'), None)
        source['top_level_complete'] = source['status'] != 'unavailable' and not any(t['video_id']==vid and t['resource'] in {'videos','commentThreads'} for t in state['tasks']) and not any(r['video_id']==vid and not r.get('is_reply') for r in state['pending'])
        source['replies_deferred'] = sum(t['video_id']==vid and t['resource']=='comments' for t in state['tasks'])
    save(checkpoint, state)

def discover(state, client, queries, max_videos, max_search, checkpoint):
    # Underrepresented comment years guide source search only, never comment filtering.
    _, _, stats = process(state['rows'], Matcher(state['abbreviations']), state['start'], state['end'])
    years = sorted(stats['in_range_by_year'], key=lambda y:(stats['in_range_by_year'][y], y))
    calls = 0
    for query in queries:
        for year in years:
            cache_key = f'{query}|{year}'
            cached = state['search_cache'].get(cache_key)
            if cached and not cached.get('nextPageToken'):
                continue
            if len(state['sources']) >= max_videos or calls >= max_search:
                return
            params = {'part':'snippet','type':'video','q':query,'relevanceLanguage':'vi','regionCode':'VN','maxResults':min(50,max_videos-len(state['sources'])),
                      'publishedAfter':f'{year}-01-01T00:00:00Z','publishedBefore':f'{int(year)+1}-01-01T00:00:00Z'}
            if cached:
                params['pageToken'] = cached['nextPageToken']
            while calls < max_search and len(state['sources']) < max_videos:
                try:
                    page = client.get('search', **params)
                except APIError as exc:
                    state['errors'].append({'phase':'search','reason':exc.reason,'status':exc.status})
                    save(checkpoint, state)
                    return
                calls += 1
                prior = state['search_cache'].get(cache_key, {})
                state['search_cache'][cache_key] = {**page, 'items':prior.get('items',[]) + page.get('items',[])}
                for item in page.get('items', []):
                    vid = item.get('id', {}).get('videoId')
                    if vid and len(state['sources']) < max_videos:
                        add_source(state, vid, {'query':query,'target_comment_year':year,'method':'search'})
                save(checkpoint, state)
                if not page.get('nextPageToken'):
                    break
                params['pageToken'] = page['nextPageToken']

def summary(state, raw, filtered):
    result = []
    for vid, source in state['sources'].items():
        rows = [r for r in raw if r['video_id']==vid]
        valid = [r for r in filtered if r['video_id']==vid]
        meta = source.get('metadata', {})
        result.append({'video_id':vid,'video_url':source['video_url'],'video_title':meta.get('video_title'), 'channel_title':meta.get('channel_title'),
                       'video_published_at':meta.get('video_published_at'), 'status':source['status'], 'raw_comments':len(rows), 'valid_comments':len(valid),
                       'valid_ratio':len(valid)/len(rows) if rows else 0, 'origin':json.dumps(source['origin'],ensure_ascii=False),
                       'errors':'; '.join(e['reason'] for e in state['errors'] if e.get('video_id')==vid)})
    return result

def main():
    for stream in (sys.stdout,sys.stderr):
        stream.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(description='NV18 batch, checkpoint/resume')
    parser.add_argument('videos', nargs='*')
    parser.add_argument('--videos-file')
    parser.add_argument('--keyword', action='append', default=[])
    parser.add_argument('--topics-file', help='JSON topic -> list of queries')
    parser.add_argument('--checkpoint', default='outputs/batch/checkpoint.json')
    parser.add_argument('--resume', action='store_true')
    parser.add_argument('--start',default='2021-10-11')
    parser.add_argument('--end',default='2026-10-11')
    parser.add_argument('--max-videos',type=int,default=3)
    parser.add_argument('--max-comments',type=int,default=300)
    parser.add_argument('--per-video',type=int,default=100)
    parser.add_argument('--max-requests',type=int,default=60)
    parser.add_argument('--max-quota',type=int,default=150)
    parser.add_argument('--max-search',type=int,default=1)
    args = parser.parse_args()
    try:
        if min(args.max_videos,args.max_comments,args.per_video,args.max_requests,args.max_quota)<=0 or args.max_search<0:
            raise ValueError('Giới hạn phải dương; max-search có thể bằng 0')
        checkpoint = inside(args.checkpoint)
        if args.resume:
            state = json.loads(checkpoint.read_text(encoding='utf-8'))
            if state.get('version') != 1:
                raise ValueError('Checkpoint version không hỗ trợ')
        else:
            if checkpoint.exists():
                raise ValueError('Checkpoint đã tồn tại; dùng --resume hoặc đường dẫn khác')
            words = json.loads(inside('abbreviations.json').read_text(encoding='utf-8'))
            process([],Matcher(words),args.start,args.end)
            state = new_state(args.start,args.end,words)
        values = args.videos[:]
        if args.videos_file:
            values += [v.strip() for v in inside(args.videos_file).read_text(encoding='utf-8-sig').splitlines() if v.strip() and not v.startswith('#')]
        for v in values:
            vid = video_id(v)
            if vid in state['sources'] or len(state['sources']) < args.max_videos:
                add_source(state,vid,{'method':'manual'})
        queries = args.keyword[:]
        if args.topics_file:
            topics = json.loads(inside(args.topics_file).read_text(encoding='utf-8'))
            queries += [q for group in topics.values() for q in group]
        if not state['sources'] and not queries:
            raise ValueError('Cần video thủ công, --keyword hoặc --topics-file')
        key = (dotenv_values(inside('.env')).get('YOUTUBE_API_KEY') or os.getenv('YOUTUBE_API_KEY','')).strip()
        if not key:
            raise ValueError('Thiếu API key trong .env')
        def account(resource,cost):
            state['quota_estimate'] += cost
            state['request_counts'][resource] = state['request_counts'].get(resource,0)+1
            save(checkpoint,state)
        client = YouTubeClient(key,args.max_requests,args.max_quota,account)
        save(checkpoint,state)
        discover(state,client,list(dict.fromkeys(queries)),args.max_videos,args.max_search,checkpoint)
        run_queue(state,client,checkpoint,args.max_comments,args.per_video,args.max_videos)
        raw,filtered,stats = process(state['rows'],Matcher(state['abbreviations']),state['start'],state['end'])
        sources = summary(state,raw,filtered)
        stats.update({'source_count':len(sources),'collected_source_count':sum(s['raw_comments']>0 for s in sources),
                      'quota_estimate':state['quota_estimate'],'request_counts':state['request_counts'],
                      'missing_years':[y for y,n in stats['in_range_by_year'].items() if not n]})
        manifest = {'source':'YOUTUBE_DATA_API_V3','mode':'batch','collected_at':datetime.now(timezone.utc).isoformat(),
                    'start':state['start'],'end':state['end'],'abbreviations':state['abbreviations'],'errors':state['errors'],
                    'checkpoint':str(checkpoint),'source_summary':sources,'session_requests':client.requests,'session_quota_estimate':client.quota,
                    'api_requests':sum(state['request_counts'].values()),'quota_estimate':state['quota_estimate'],
                    'quota_model':'conservative weighted budget: search=100, other supported list=1; check Cloud actual quotas',
                    'limits':vars(args),'pending_rows':len(state['pending']),'pending_requests':len(state['tasks'])}
        out = checkpoint.parent / ('export_' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S_%fZ'))
        export(out,raw,filtered,stats,manifest)
        print(json.dumps({'output':str(out),'total':len(raw),'valid':len(filtered),'by_year':stats['in_range_by_year'],
                          'session_quota_estimate':client.quota,'requests':client.request_counts,'errors':state['errors']},ensure_ascii=False,indent=2))
        return 2 if state['errors'] else 0
    except (ValueError,OSError,KeyError,TypeError) as exc:
        print(f'Lỗi: {exc}',file=sys.stderr)
        return 1

if __name__ == '__main__':
    sys.exit(main())
