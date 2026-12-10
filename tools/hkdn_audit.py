"""Offline audit and privacy-minimized report package. Never reads .env or calls API."""
import csv
import hashlib
import io
import json
import platform
import subprocess
import sys
import zipfile
from collections import Counter
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from collector.core import Matcher, process
from collector.export import COLUMNS
from openpyxl import load_workbook

SOURCE = ROOT / 'outputs/submission_quality_20261011T140043_726546Z'
DOCS = ROOT / 'docs'

def write(name, data):
    (DOCS / name).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')

def main():
    sys.stdout.reconfigure(encoding='utf-8')
    before = {p: hashlib.sha256(p.read_bytes()).hexdigest() for base in ['outputs', 'submission'] for p in (ROOT/base).rglob('*') if p.is_file()}
    read = lambda name: json.loads((SOURCE/f'{name}.json').read_text(encoding='utf-8'))
    rows = read('raw')
    matcher = Matcher(json.loads((ROOT/'abbreviations.json').read_text(encoding='utf-8')))
    raw, filtered, stats = process(rows, matcher, '2021-10-11', '2026-10-11')
    assert raw == rows and filtered == [{k:v for k,v in r.items() if k not in {'confidence','human_review_status','automatic_detection_status','human_confirmed_meanings'}} for r in read('filtered')]
    assert stats['abbreviation_frequency'] == read('statistics')['abbreviation_frequency']
    selected = {r['comment_id'] for r in filtered}
    rejection = [{'raw_row_1_based':i, 'reason':'NO_ACCEPTED_ABBREVIATION'} for i,r in enumerate(raw,1) if r['comment_id'] not in selected]
    write('HKDN_REJECTION_INDEX.json', rejection)
    current = process(rows,matcher,'2021-12-10','2026-12-10')[2]
    csv_counts = {}
    for path in SOURCE.glob('*.csv'):
        assert path.read_bytes().startswith(b'\xef\xbb\xbf')
        n = len(list(csv.DictReader(io.StringIO(path.read_text(encoding='utf-8-sig')))))
        assert n == len(json.loads(path.with_suffix('.json').read_text(encoding='utf-8')))
        csv_counts[path.stem] = n
    wb = load_workbook(SOURCE/'comments.xlsx', read_only=True)
    workbook_counts = {ws.title: ws.max_row-1 for ws in wb}
    assert workbook_counts == csv_counts
    wb.close()
    fields = sorted({k for r in rows for k in r})
    assert len(fields) == 27
    source_inventory = []
    for path in sorted((ROOT/'outputs').rglob('raw.json')):
        manifest = path.parent/'manifest.json'
        if not manifest.exists():
            continue
        m = json.loads(manifest.read_text(encoding='utf-8'))
        records = json.loads(path.read_text(encoding='utf-8'))
        source_inventory.append({'path':path.relative_to(ROOT).as_posix(),'source':m.get('source'),'mode':m.get('mode'), 'rows':len(records), 'unique_ids':len({r.get('comment_id') for r in records}), 'start':m.get('start'), 'end':m.get('end'), 'bytes':path.stat().st_size})
    test = subprocess.run([sys.executable,'-m','unittest','discover','-s','tests','-v'],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,encoding='utf-8',errors='replace')
    (DOCS/'HKDN_TEST_RESULTS.txt').write_text(f'Audit date: 2026-12-10 (Asia/Saigon)\nPython: {platform.python_version()}\nExit code: {test.returncode}\n'+test.stdout,encoding='utf-8')
    assert test.returncode == 0, test.stdout
    dates = [datetime.fromisoformat(r['published_at'].replace('Z','+00:00')) for r in raw]
    stats.update(audit_date='2026-12-10',source=SOURCE.relative_to(ROOT).as_posix(), earliest_utc=min(dates).isoformat(),latest_utc=max(dates).isoformat(),raw_field_count=len(fields),raw_fields=fields,nonmatching_comments=len(rejection),out_of_historical_range=len(raw)-stats['comments_in_date_range']-stats['invalid_dates'],current_reference=current,source_videos_with_data=len({r['video_id'] for r in raw}),attempted_sources=len(read('source_summary')),empty_text=sum(not r.get('text') for r in raw),replacement_characters=sum('\ufffd' in (r.get('text') or '') for r in raw),missing_fields={k:sum(r.get(k) is None for r in raw) for k in fields},csv_counts=csv_counts,workbook_counts=workbook_counts,abbreviation_dictionary=matcher.words,top10=list(stats['abbreviation_frequency'].items())[:10],files=[{'name':p.name,'bytes':p.stat().st_size} for p in SOURCE.iterdir() if p.is_file()],dataset_inventory=source_inventory,api_requests_this_audit=0)
    assert all(hashlib.sha256(p.read_bytes()).hexdigest()==h for p,h in before.items())
    stats['prior_data_files_unchanged'] = len(before)
    write('HKDN_DATASET_AUDIT.json',stats)
    # Real-data projections only: no text, author, identifiers, API blobs or URLs.
    samples = []
    for year in sorted(stats['by_year']):
        for row in [r for r in filtered if r['published_at'].startswith(year)][:2]:
            samples.append({'published_year':year,'like_count':row.get('like_count'),'is_reply':row.get('is_reply'),'matched_abbreviations':row['matched_abbreviations'],'abbreviation_occurrences':row['abbreviation_occurrences']})
    write('HKDN_SAMPLE_MINIMIZED.json',{'note':'Chiếu các trường từ dữ liệu thật, tối đa 2 comment khớp mỗi năm. Đã bỏ toàn bộ văn bản, ID, tác giả, URL, payload; không dùng để đánh giá ngữ nghĩa.', 'rows':samples})
    print(json.dumps({k:stats[k] for k in ['total_comments','valid_comments','earliest_utc','latest_utc','current_reference','top10','prior_data_files_unchanged']},ensure_ascii=False,indent=2))

if __name__ == '__main__':
    main()
