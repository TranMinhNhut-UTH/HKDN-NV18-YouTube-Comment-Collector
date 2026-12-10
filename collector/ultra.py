"""Manual sources only, bounded low-quota collection. Dry-run never reads the key."""
import argparse
import csv
import json
import os
import sys
from datetime import datetime, timezone
from dotenv import dotenv_values
from .__main__ import inside
from .api import YouTubeClient, APIError
from .batch import new_state, add_source, expand, run_queue, save, summary
from .core import Matcher, process, video_id
from .export import export

def read_videos(path):
    with path.open(encoding='utf-8-sig', newline='') as handle:
        reader = csv.DictReader(handle)
        columns = [c for c in ['video_id','video_url','url','id'] if c in (reader.fieldnames or [])]
        if not columns:
            raise ValueError('videos.csv cần header video_id, video_url, url hoặc id')
        result = []
        for line, row in enumerate(reader, 2):
            value = next((row.get(c,'').strip() for c in columns if row.get(c,'').strip()), '')
            if not value:
                continue
            try:
                vid = video_id(value)
            except ValueError:
                raise ValueError(f'videos.csv: URL/ID không hợp lệ tại dòng {line}') from None
            if vid not in result:
                result.append(vid)
        return result

class UltraClient(YouTubeClient):
    def get(self, resource, **params):
        if resource not in {'videos','commentThreads','comments'}:
            raise APIError('endpointNotAllowed')
        return super().get(resource, **params)

def bulk_metadata(state, client, checkpoint, allowed):
    tasks = [t for t in state['tasks'] if t['resource']=='videos' and t['video_id'] in allowed]
    if not tasks:
        return
    params = {'part':'snippet,contentDetails,statistics,status','id':','.join(t['video_id'] for t in tasks)}
    page = client.get('videos', **params)
    items = {item['id']:item for item in page.get('items',[]) if item.get('id')}
    state.setdefault('response_cache',[]).append({'resource':'videos','params':params,'response':page})
    for task in tasks:
        state['tasks'].remove(task)
        expand(state,task,{'items':[items[task['video_id']]] if task['video_id'] in items else []})
    save(checkpoint,state)

def publish(state, checkpoint, session=None):
    raw,filtered,stats = process(state['rows'],Matcher(state['abbreviations']),state['start'],state['end'])
    sources = summary(state,raw,filtered)
    for row in sources:
        source = state['sources'][row['video_id']]
        row.update({k:source.get(k) for k in ['nextPageToken','top_level_complete','replies_deferred']})
    stats.update({'source_count':len(sources),'collected_source_count':sum(s['raw_comments']>0 for s in sources),
                  'request_counts':state['request_counts'],'quota_estimate':state['quota_estimate'],
                  'quota_by_endpoint':state.get('quota_by_endpoint',{}),
                  'missing_years':[y for y,n in stats['in_range_by_year'].items() if not n]})
    session = session or {'requests':0,'quota':0,'request_counts':{},'quota_by_endpoint':{}}
    manifest = {'source':'YOUTUBE_DATA_API_V3','mode':'ultra-low','start':state['start'],'end':state['end'],
                'abbreviations':state['abbreviations'],'source_summary':sources,'errors':state['errors'],
                'checkpoint':str(checkpoint),'exported_at':datetime.now(timezone.utc).isoformat(),
                'api_requests':sum(state['request_counts'].values()),'quota_estimate':state['quota_estimate'],
                'session':session,'collection_limits':state.get('limits'), 'include_replies':state.get('include_replies',False)}
    out = checkpoint.parent/('export_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S_%fZ'))
    export(out,raw,filtered,stats,manifest)
    return {'output':str(out),'raw':len(raw),'valid':len(filtered),'session':session,'stop_reason':state.get('stop_reason')}

def main(argv=None):
    for stream in (sys.stdout,sys.stderr):
        if hasattr(stream,'reconfigure'):
            stream.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(description='ULTRA-LOW: chỉ videos.csv, tuyệt đối không Search')
    parser.add_argument('--videos-csv',default='videos.csv')
    parser.add_argument('--checkpoint',default='outputs/ultra/checkpoint.json')
    parser.add_argument('--resume',action='store_true')
    parser.add_argument('--dry-run',action='store_true')
    parser.add_argument('--export-only',action='store_true',help='Xuất checkpoint offline, không cần API key')
    parser.add_argument('--include-replies',action='store_true')
    parser.add_argument('--max-videos',type=int,default=5)
    parser.add_argument('--max-comments',type=int,default=200)
    parser.add_argument('--max-new-comments',type=int,help='Resume: thêm tối đa N ID mới, giữ toàn bộ rows cũ (N <= 200)')
    parser.add_argument('--existing-sources-only',action='store_true',help='Không thêm video khi resume')
    parser.add_argument('--prioritize-oldest',action='store_true',help='Ưu tiên cursor nguồn có comment cũ nhất đã lấy')
    parser.add_argument('--max-requests',type=int,default=10)
    parser.add_argument('--max-quota',type=int,default=10)
    args = parser.parse_args(argv)
    try:
        for name, cap in [('max_videos',5),('max_comments',200),('max_requests',10),('max_quota',10)]:
            if not 1 <= getattr(args,name) <= cap:
                raise ValueError(f'{name} phải trong khoảng 1–{cap} ở chế độ ULTRA-LOW')
        checkpoint = inside(args.checkpoint)
        if args.max_new_comments is not None and (not args.resume or not 1 <= args.max_new_comments <= 200):
            raise ValueError('--max-new-comments cần --resume và giá trị 1–200')
        if args.export_only:
            if args.dry_run:
                print(json.dumps({'mode':'dry-run export-only','checkpoint':str(checkpoint),'api_requests':0}))
                return 0
            state = json.loads(checkpoint.read_text(encoding='utf-8'))
            print(json.dumps(publish(state,checkpoint),ensure_ascii=False,indent=2))
            return 0
        ids = read_videos(inside(args.videos_csv))[:args.max_videos]
        if not ids:
            raise ValueError('videos.csv không có nguồn')
        if args.resume:
            state = json.loads(checkpoint.read_text(encoding='utf-8'))
            if state.get('mode')!='ultra-low' or state.get('version')!=1:
                raise ValueError('Cần checkpoint ULTRA-LOW v1; không trộn với batch thường')
        else:
            if checkpoint.exists():
                raise ValueError('Checkpoint đã có; dùng --resume hoặc đường dẫn mới')
            words = json.loads(inside('abbreviations.json').read_text(encoding='utf-8'))
            state = new_state('2021-10-11','2026-10-11',words)
            state.update({'mode':'ultra-low','cache_responses':True,'response_cache':[],'quota_by_endpoint':{}})
        for vid in ids:
            if args.existing_sources_only and (not args.resume or vid not in state['sources']):
                raise ValueError('Nguồn chưa có trong checkpoint; không được thêm video')
            add_source(state,vid,{'method':'csv'})
        baseline = len(state['rows'])
        target = baseline + args.max_new_comments if args.max_new_comments is not None else args.max_comments
        if args.max_new_comments is not None:
            if len({r['comment_id'] for r in state['rows']}) != baseline:
                raise ValueError('Checkpoint có comment ID trùng; dừng trước API')
            for vid in ids:
                source = state['sources'][vid]
                tasks = [t for t in state['tasks'] if t['video_id']==vid and t['resource']=='commentThreads']
                if not source.get('metadata') or len(tasks)>1:
                    raise ValueError('Checkpoint metadata/cursor không an toàn')
                for task in tasks:
                    params = task['params']
                    if params.get('videoId')!=vid or params.get('order')!='time' or not params.get('pageToken') or params['pageToken']!=source.get('nextPageToken'):
                        raise ValueError('Checkpoint token/order không khớp; dừng trước API')
                if not tasks and not source.get('top_level_complete'):
                    raise ValueError('Nguồn chưa complete nhưng thiếu cursor; dừng trước API')
        if args.prioritize_oldest:
            def oldest(vid):
                return min((r.get('published_at') or '9999' for r in state['rows'] if r['video_id']==vid),default='9999')
            state['tasks'].sort(key=lambda t:oldest(t['video_id']))
        # Only selected CSV sources can run this session; cached historical sources remain intact.
        ordered = {v:state['sources'][v] for v in ids}
        ordered.update({v:s for v,s in state['sources'].items() if v not in ordered})
        state['sources'] = ordered
        if args.dry_run:
            print(json.dumps({'mode':'DRY_RUN_NO_API','sources':[{'video_id':v,'url':state['sources'][v]['video_url'],'status':state['sources'][v]['status']} for v in ids],
                              'limits':{'videos':args.max_videos,'total_dataset_comments':target,'max_new_comments':args.max_new_comments,'session_requests':args.max_requests,'session_quota_units':args.max_quota},
                              'include_replies':args.include_replies,'search_allowed':False,'page_size':100,
                              'cached_comments':len(state['rows']),'pending_requests':len(state['tasks']),
                              'checkpoint':str(checkpoint),'api_requests':0},ensure_ascii=False,indent=2))
            return 0
        key = (dotenv_values(inside('.env')).get('YOUTUBE_API_KEY') or os.getenv('YOUTUBE_API_KEY','')).strip()
        if not key:
            raise ValueError('Thiếu API key')
        state['include_replies'] = args.include_replies
        state['limits'] = vars(args)
        state['stop_reason'] = None
        error_start = len(state['errors'])
        def account(resource,cost):
            state['quota_estimate'] += cost
            state['request_counts'][resource] = state['request_counts'].get(resource,0)+1
            state['quota_by_endpoint'][resource] = state['quota_by_endpoint'].get(resource,0)+cost
            save(checkpoint,state)
        client = UltraClient(key,args.max_requests,args.max_quota,account)
        save(checkpoint,state)
        if len(state['rows']) < target:
            try:
                bulk_metadata(state,client,checkpoint,set(ids))
                run_queue(state,client,checkpoint,target,target,len(ids),include_replies=args.include_replies,page_size=100)
            except APIError as exc:
                state['errors'].append({'phase':'metadata','reason':exc.reason,'status':exc.status})
                save(checkpoint,state)
        session = {'requests':client.requests,'quota':client.quota,'request_counts':client.request_counts,'quota_by_endpoint':client.quota_by_endpoint}
        state['last_session'] = session
        session['new_comments'] = len(state['rows'])-baseline
        session['baseline_comments'] = baseline
        current_errors = state['errors'][error_start:]
        if current_errors:
            state['stop_reason'] = current_errors[-1]['reason']
        elif len(state['rows'])>=target:
            state['stop_reason'] = 'commentLimitReached'
        else:
            state['stop_reason'] = 'selectedSourcesCompleteOrDeferred'
        save(checkpoint,state)
        print(json.dumps(publish(state,checkpoint,session),ensure_ascii=False,indent=2))
        return 2 if any(e['reason'] not in {'requestLimitReached','quotaBudgetReached'} for e in current_errors) else 0
    except (ValueError,OSError,KeyError,TypeError) as exc:
        print(f'Lỗi: {exc}',file=sys.stderr)
        return 1

if __name__=='__main__':
    sys.exit(main())
