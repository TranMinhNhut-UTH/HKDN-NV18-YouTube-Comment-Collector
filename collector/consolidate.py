"""Offline-only consolidation. No API client or environment key access."""
import argparse
import hashlib
import json
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
import pandas as pd
from openpyxl import load_workbook
from .api import normalize
from .core import Matcher, process
from .export import export, safe

ROOT = Path(__file__).resolve().parents[1]

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def collect_saved():
    observations, inventory, excluded = [], [], []
    def add(path, rows, kind):
        inventory.append({'path':str(path.relative_to(ROOT)), 'kind':kind, 'observations':len(rows), 'sha256':digest(path)})
        for row in rows:
            observations.append({'path':str(path.relative_to(ROOT)), 'kind':kind, 'snapshot_mtime_ns':path.stat().st_mtime_ns,'record':row})
    for path in sorted((ROOT/'outputs').rglob('raw.json')):
        manifest = path.parent/'manifest.json'
        if not manifest.exists():
            excluded.append({'path':str(path.relative_to(ROOT)),'reason':'missing manifest'})
            continue
        m = json.loads(manifest.read_text(encoding='utf-8'))
        if m.get('source')!='YOUTUBE_DATA_API_V3' or m.get('mode')=='offline-consolidated':
            excluded.append({'path':str(path.relative_to(ROOT)),'reason':m.get('source') if m.get('source')!='YOUTUBE_DATA_API_V3' else 'derived consolidation'})
            continue
        add(path,json.loads(path.read_text(encoding='utf-8')),'raw_export')
    for path in sorted((ROOT/'outputs').rglob('checkpoint*.json')):
        state = json.loads(path.read_text(encoding='utf-8'))
        if state.get('version')!=1 or not {'rows','sources','tasks'}<=state.keys():
            raise ValueError(f'Unsupported checkpoint: {path.name}')
        add(path,state['rows']+state.get('pending',[]),'checkpoint_rows_and_pending')
        cache_rows = []
        for page in state.get('response_cache',[]):
            resource = page['resource']
            if resource not in {'comments','commentThreads'}:
                continue
            vid = page.get('video_id')
            metadata = state['sources'][vid]['metadata']
            for item in page['response'].get('items',[]):
                if resource=='commentThreads':
                    sn = item.get('snippet',{})
                    top = sn.get('topLevelComment',{})
                    if top.get('id'):
                        cache_rows.append(normalize(top,metadata,sn))
                    cache_rows.extend(normalize(c,metadata) for c in item.get('replies',{}).get('comments',[]) if c.get('id'))
                elif item.get('id'):
                    cache_rows.append(normalize(item,metadata))
        if cache_rows:
            add(path,cache_rows,'cached_api_comments')
    groups = defaultdict(list)
    missing = 0
    for obs in observations:
        if obs['record'].get('comment_id'):
            groups[obs['record']['comment_id']].append(obs)
        else:
            missing += 1
    canonical, provenance, variants = [], [], []
    for cid, entries in sorted(groups.items()):
        # Select one coherent, unchanged record; retain every snapshot in observations archive.
        selected = max(entries,key=lambda e:(e['snapshot_mtime_ns'],sum(v is not None for v in e['record'].values())))
        canonical.append(selected['record'])
        provenance.append({'comment_id':cid,'observation_count':len(entries),'selected_path':selected['path'],
                           'all_paths':sorted({e['path'] for e in entries})})
        unique = {json.dumps(e['record'],ensure_ascii=False,sort_keys=True) for e in entries}
        if len(unique)>1:
            variants.append({'comment_id':cid,'distinct_record_versions':len(unique),
                             'text_versions':len({e['record'].get('text') for e in entries}),
                             'video_ids':sorted({e['record'].get('video_id') for e in entries})})
    return canonical, observations, inventory, excluded, provenance, variants, missing

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--prepare-review',action='store_true')
    args = parser.parse_args()
    raw,observations,inventory,excluded,provenance,variants,missing = collect_saved()
    words = json.loads((ROOT/'abbreviations.json').read_text(encoding='utf-8'))
    matcher = Matcher(words)
    raw,filtered,stats = process(raw,matcher,'2021-10-11','2026-10-11')
    short = {'m','t','k','r','bt'}
    review_path = ROOT/'outputs/dataset_quality_review.json'
    if args.prepare_review:
        candidates = sorted(filtered,key=lambda r:(-len(set(matcher.find(r['text'])) & short),-len(set(matcher.find(r['text']))),r['comment_id']))[:30]
        review = [{'comment_id':r['comment_id'],'text':r['text'],'tokens':matcher.find(r['text']),
                   'assistant_review_status':'PENDING','assistant_notes':'','human_review_status':'NOT_REVIEWED','human_confirmed_meanings':None} for r in candidates]
        review_path.write_text(json.dumps(review,ensure_ascii=False,indent=2),encoding='utf-8')
        print(json.dumps(review,ensure_ascii=False,indent=2))
        return
    review = json.loads(review_path.read_text(encoding='utf-8'))
    assert len(review)>=30 and len({r['comment_id'] for r in review})==len(review)
    assert all(r['assistant_review_status']!='PENDING' and r['assistant_notes'] for r in review)
    lookup = {r['comment_id']:r for r in review}
    for row in filtered:
        check = lookup.get(row['comment_id'],{})
        row['automatic_detection_status'] = 'TOKEN_MATCH_ONLY'
        row['assistant_review_status'] = check.get('assistant_review_status','NOT_REVIEWED')
        row['assistant_review_notes'] = check.get('assistant_notes','')
        row['human_review_status'] = 'NOT_REVIEWED'
    sources = []
    registry = {}
    for path in sorted((ROOT/'outputs').rglob('checkpoint*.json')):
        state = json.loads(path.read_text(encoding='utf-8'))
        for vid,source in state.get('sources',{}).items():
            registry[vid] = source.get('metadata',{})
    for vid in sorted(set(registry) | {r['video_id'] for r in raw}):
        rows = [r for r in raw if r['video_id']==vid]
        _,valid,s = process(rows,matcher,'2021-10-11','2026-10-11')
        metadata = rows[0] if rows else registry.get(vid,{})
        sources.append({'video_id':vid,'video_url':f'https://www.youtube.com/watch?v={vid}','video_title':metadata.get('video_title'),
                        'channel_title':metadata.get('channel_title'),'raw_comments':len(rows),'valid_comments':len(valid),
                        'valid_ratio':len(valid)/len(rows) if rows else 0,'raw_by_year':json.dumps(s['in_range_by_year']),
                        'valid_by_year':json.dumps(s['by_year']),'status':'offline_merge_no_refresh'})
    stats.update({'source_count':len(sources),'input_observations':len(observations),'duplicate_id_observations_removed':sum(p['observation_count']-1 for p in provenance),
                  'ids_observed_multiple_times':sum(p['observation_count']>1 for p in provenance),'missing_comment_ids':missing,
                  'ids_with_record_variants':len(variants),'assistant_reviewed_comments':len(review),'human_reviewed_comments':0})
    stats['duplicates_removed'] = stats['duplicate_id_observations_removed']
    stats['sources_with_comments'] = sum(s['raw_comments']>0 for s in sources)
    stats['abbreviation_occurrences'] = sum(stats['abbreviation_frequency'].values())
    stats['unique_abbreviations'] = len(stats['abbreviation_frequency'])
    out = ROOT/'outputs'/('final_dataset_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S_%fZ'))
    manifest = {'source':'YOUTUBE_DATA_API_V3','mode':'offline-consolidated','abbreviations':words,'start':'2021-10-11','end':'2026-10-11',
                'source_summary':sources,'api_requests_this_operation':0,'input_inventory':inventory,'excluded':excluded,
                'selection_rule':'latest input file snapshot mtime; tie: non-null field count; unchanged full record; all observations archived',
                'all_filtered_human_review_status':'NOT_REVIEWED'}
    export(out,raw,filtered,stats,manifest)
    for name,value in [('input_observations',observations),('provenance',provenance),('record_variants',variants),('quality_review',review)]:
        (out/f'{name}.json').write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8')
    pd.DataFrame(review).map(lambda v:safe(json.dumps(v,ensure_ascii=False)) if isinstance(v,(list,dict)) else safe(v)).to_csv(out/'quality_review.csv',index=False,encoding='utf-8-sig')
    # Every CSV must have BOM, parse, and match its JSON counterpart.
    csv_checks = {}
    for csv_path in out.glob('*.csv'):
        assert csv_path.read_bytes().startswith(b'\xef\xbb\xbf')
        frame = pd.read_csv(csv_path,encoding='utf-8-sig',keep_default_na=False)
        counterpart = json.loads(csv_path.with_suffix('.json').read_text(encoding='utf-8'))
        assert len(frame)==len(counterpart)
        if csv_path.stem in {'raw','filtered'}:
            assert frame['comment_id'].tolist()==[r['comment_id'] for r in counterpart]
            assert frame['text'].tolist()==[safe(r.get('text') or '') for r in counterpart]
        csv_checks[csv_path.name] = len(frame)
    assert len({r['comment_id'] for r in raw})==len(raw)
    assert not missing and stats['invalid_dates']==0
    assert sum(stats['in_range_by_year'].values())==stats['comments_in_date_range']
    assert sum(stats['by_year'].values())==len(filtered)
    assert sum(stats['abbreviation_frequency'].values())==sum(r['abbreviation_occurrences'] for r in filtered)
    wb = load_workbook(out/'comments.xlsx',read_only=False)
    sheet_checks = {}
    for name in wb.sheetnames:
        csv_name = out/f'{name}.csv'
        expected = len(pd.read_csv(csv_name,encoding='utf-8-sig',keep_default_na=False))
        assert wb[name].max_row==expected+1
        assert wb[name].freeze_panes=='A2' and wb[name].auto_filter.ref
        sheet_checks[name] = expected
    assert [r[0] for r in wb['raw'].iter_rows(min_row=2,values_only=True)]==[r['comment_id'] for r in raw]
    raw_headers = [c.value for c in wb['raw'][1]]
    truncated_cells = 0
    for cells,row in zip(wb['raw'].iter_rows(min_row=2,values_only=True),raw):
        for value,header in zip(cells,raw_headers):
            expected_value = safe(row.get(header))
            if isinstance(expected_value,str) and len(expected_value)>32767:
                truncated_cells += 1
                expected_value = expected_value[:32767]
            if expected_value=='':
                expected_value = None
            assert value==expected_value, (row['comment_id'],header)
    headers = [c.value for c in wb['filtered'][1]]
    id_index = headers.index('comment_id')
    assert [r[id_index] for r in wb['filtered'].iter_rows(min_row=2,values_only=True)]==[r['comment_id'] for r in filtered]
    wb.close()
    assert all(digest(ROOT/i['path'])==i['sha256'] for i in inventory)
    validation = {'status':'PASS','csv_row_counts':csv_checks,'xlsx_sheet_row_counts':sheet_checks,
                  'input_hashes_unchanged':True,'duplicate_ids_in_final':0,'invalid_dates':0,
                  'out_of_range_raw':len(raw)-stats['comments_in_date_range'],'api_requests':0,'xlsx_truncated_cells':truncated_cells}
    (out/'validation.json').write_text(json.dumps(validation,indent=2),encoding='utf-8')
    print(json.dumps({'output':str(out),'stats':stats,'sources':sources,'review_tokens':dict(Counter(t for r in review for t in r['tokens'])),'validation':validation},ensure_ascii=False,indent=2))

if __name__=='__main__':
    import sys
    sys.stdout.reconfigure(encoding='utf-8')
    main()
