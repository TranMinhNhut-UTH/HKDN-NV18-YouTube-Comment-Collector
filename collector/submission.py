"""Build an offline submission from an immutable consolidated dataset."""
import argparse
import hashlib
import json
import shutil
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
import pandas as pd
from openpyxl import load_workbook
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.styles import PatternFill
from .core import Matcher, process
from .enrichment import load_meanings, meaning, excel_date
from .export import export, safe
from .quality import assess, HIGH, CONTEXT, SUSPECT, PENDING

ROOT = Path(__file__).resolve().parents[1]

def prepare(raw, words, meanings):
    matcher = Matcher(words)
    raw, filtered, stats = process(raw, matcher, '2021-10-11', '2026-10-11')
    review, excluded = [], []
    levels = {}
    for row in raw:
        matches = assess(matcher, row.get('text'), meanings)
        accepted = [m for m in matches if not m['excluded_reason']]
        if accepted:
            levels[row['comment_id']] = CONTEXT if any(m['confidence']==CONTEXT for m in accepted) else HIGH
        for token in dict.fromkeys(m['token'] for m in matches):
            items = [m for m in matches if m['token']==token]
            kept = [m for m in items if not m['excluded_reason']]
            dropped = [m for m in items if m['excluded_reason']]
            label = (CONTEXT if any(m['confidence']==CONTEXT for m in kept) else HIGH) if kept else SUSPECT
            reasons = ', '.join(sorted({m['excluded_reason'] for m in dropped}))
            review.append({'comment_id':row['comment_id'], 'Từ viết tắt':token,
                           'Nghĩa dự kiến':meaning(token, meanings)[0] if kept else 'Không gán nghĩa: khớp bị loại theo quy tắc',
                           'Bình luận nguyên bản':row.get('text'), 'Ngày đăng':excel_date(row.get('published_at')),
                           'Nguồn video':row.get('video_title') or row.get('video_id'), 'URL bình luận':row.get('comment_url'),
                           'Mức độ tin cậy':label, 'Số lần giữ':len(kept), 'Số lần loại':len(dropped), 'Lý do loại trừ':reasons,
                           'Trạng thái xác minh':PENDING, 'Kết luận người kiểm tra':'', 'Nghĩa người xác nhận':'',
                           'Người kiểm tra':'', 'Ngày xác minh':'', 'Ghi chú người kiểm tra':''})
            excluded.extend({'comment_id':row['comment_id'], **m} for m in dropped)
    for row in filtered:
        row.update(confidence=levels[row['comment_id']], human_review_status='NOT_REVIEWED',
                   automatic_detection_status='RULE_BASED_PREDICTION', human_confirmed_meanings=None)
    stats.update(unique_abbreviations=len(stats['abbreviation_frequency']),
                 abbreviation_occurrences=sum(stats['abbreviation_frequency'].values()),
                 confidence_comments=dict(Counter(levels.values())),
                 excluded_occurrences=len(excluded), excluded_reasons=dict(Counter(m['excluded_reason'] for m in excluded)),
                 human_confirmed_comments=0)
    return raw, filtered, stats, review, excluded

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input',type=Path,default=ROOT/'outputs/final_dataset_20261011T133818_035693Z')
    args = parser.parse_args()
    source = args.input.resolve()
    if not source.is_relative_to(ROOT):
        raise ValueError('Input must be inside the workspace')
    # Record all prior datasets/checkpoints before operation, without accessing .env.
    hashes = {p:hashlib.sha256(p.read_bytes()).hexdigest() for p in (ROOT/'outputs').rglob('*') if p.is_file() and not p.name.startswith('~$')}
    old_raw = json.loads((source/'raw.json').read_text(encoding='utf-8'))
    words = json.loads((ROOT/'abbreviations.json').read_text(encoding='utf-8'))
    raw, filtered, stats, review, excluded = prepare(old_raw, words, load_meanings())
    old_stats = json.loads((source/'statistics.json').read_text(encoding='utf-8'))
    sources = json.loads((source/'source_summary.json').read_text(encoding='utf-8'))
    matcher = Matcher(words)
    for s in sources:
        rows = [r for r in raw if r['video_id']==s['video_id']]
        _, valid, per = process(rows,matcher,'2021-10-11','2026-10-11')
        s.update(valid_comments=len(valid),valid_ratio=len(valid)/len(rows) if rows else 0,
                 valid_by_year=json.dumps(per['by_year']))
    out = ROOT/'outputs'/('submission_quality_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S_%fZ'))
    export(out,raw,filtered,stats,{'source':'YOUTUBE_DATA_API_V3','mode':'offline-consolidated',
           'input_dataset':str(source.relative_to(ROOT)), 'abbreviations':words,
           'source_summary':sources,'quality_presentation':True,'quality_review':review,'api_requests':0})
    # Raw presentation must be identical to the previous verified workbook.
    previous = load_workbook(source/'comments.xlsx',read_only=True)
    wb = load_workbook(out/'comments.xlsx')
    assert list(wb['raw'].values)==list(previous['raw'].values)
    previous.close()
    ws = wb['quality_review']
    headers = [c.value for c in ws[1]]
    col = headers.index('Kết luận người kiểm tra')+1
    letter = ws.cell(1,col).column_letter
    validation = DataValidation(type='list',formula1='"Xác nhận viết tắt,Khớp nhầm,Chưa đủ ngữ cảnh"')
    ws.add_data_validation(validation)
    validation.add(f'{letter}2:{letter}{ws.max_row}')
    for name in ['Kết luận người kiểm tra','Nghĩa người xác nhận','Người kiểm tra','Ngày xác minh','Ghi chú người kiểm tra']:
        for cells in ws.iter_rows(min_row=2,min_col=headers.index(name)+1,max_col=headers.index(name)+1):
            cells[0].fill = PatternFill('solid',fgColor='FFF2CC')
    for sheet in ['filtered','quality_review']:
        view = wb[sheet]
        view.sheet_view.zoomScale = 70
        view.print_options.horizontalCentered = True
        view.print_title_rows = '1:1'
        view.page_setup.orientation = 'landscape'
        view.page_setup.paperSize = view.PAPERSIZE_A3
    wb.save(out/'comments.xlsx')
    wb.close()
    csv_counts = {}
    for path in out.glob('*.csv'):
        assert path.read_bytes().startswith(b'\xef\xbb\xbf')
        data = pd.read_csv(path,keep_default_na=False)
        counterpart = json.loads(path.with_suffix('.json').read_text(encoding='utf-8'))
        assert len(data)==len(counterpart)
        csv_counts[path.stem] = len(data)
    assert raw==old_raw and len({r['comment_id'] for r in raw})==len(raw)
    assert stats['invalid_dates']==0 and stats['comments_in_date_range']==len(raw)
    assert sum(stats['by_year'].values())==len(filtered)
    assert stats['abbreviation_occurrences']==sum(r['abbreviation_occurrences'] for r in filtered)
    wb = load_workbook(out/'comments.xlsx')
    for name in wb.sheetnames:
        assert wb[name].max_row==csv_counts[name]+1 and wb[name].freeze_panes=='A2'
        assert wb[name].auto_filter.ref and wb[name].tables
    assert wb['quality_review'].data_validations.count==1
    assert all(r['human_review_status']=='NOT_REVIEWED' for r in filtered)
    wb.close()
    assert all(hashlib.sha256(p.read_bytes()).hexdigest()==h for p,h in hashes.items())
    checks = {'status':'PASS','prior_output_files_unchanged':len(hashes), 'raw_sheet_identical':True,
              'duplicate_ids':0,'invalid_dates':0,'out_of_range':0,'api_requests':0,'csv_counts':csv_counts}
    (out/'validation.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2),encoding='utf-8')
    (out/'excluded_matches.json').write_text(json.dumps(excluded,ensure_ascii=False,indent=2),encoding='utf-8')
    year_rows = '\n'.join(f"| {y} | {stats['raw_by_year'].get(y,0)} | {stats['by_year'][y]} |" for y in stats['by_year'])
    source_rows = '\n'.join(f"| {s['video_id']} | {s['raw_comments']} | {s['valid_comments']} |" for s in sources)
    report = f'''# Báo cáo tổng kết NV18 – YouTube Comment Collector

## Mục tiêu và công nghệ
Thu thập bình luận công khai có viết tắt tiếng Việt trong 11/10/2021–11/10/2026. Python, YouTube Data API v3, Requests, Pandas, OpenPyXL, python-dotenv; CLI và unit test. API key lưu ngoài sản phẩm nộp. Đợt hoàn thiện này xử lý offline, 0 request API.

## Phương pháp và quy trình
Các đợt trước lấy commentThreads và replies có phân trang. Ultra-Low Quota đọc danh sách nguồn thủ công, order=time, thường tắt replies, giới hạn requests/quota kể cả retry, lưu cache/checkpoint để resume. Phạm vi thời gian dựa trên ngày đăng bình luận ở UTC+07, không dựa trên ngày video.
Hợp nhất raw/cache/checkpoint theo comment ID. Bản tổng hợp trước có {old_stats['input_observations']} quan sát và loại {old_stats['duplicate_id_observations_removed']} bản lặp do export/cache; đây không phải tỷ lệ trùng thực tế của API. Chọn toàn bộ một bản ghi theo thời gian sửa file đầu vào; không đảm bảo là snapshot API mới nhất. Các phiên bản đã được lưu trong provenance/record_variants của bộ tổng hợp trước.
Đợt này đọc {source.relative_to(ROOT).as_posix()}/raw.json, giữ nguyên từng bản ghi và sheet raw. Unicode NFC, không phân biệt hoa/thường, ranh giới token giúp tránh chuỗi con. Bộ lọc áp dụng quy tắc loại trừ có thể kiểm tra: tên M-TP, chuỗi đánh vần bằng dấu +, cụm m.n/m.ng/a.c (không diễn giải từng chữ), emoticon :v/;v, k/m/h đứng sau số. Đây là quy tắc hẹp, có thể loại nhầm khi ngữ cảnh bất thường.

## Kết quả đã kiểm chứng
- {len(raw)} bình luận duy nhất, {len(sources)} nguồn đã thử, {sum(s['raw_comments']>0 for s in sources)} nguồn có dữ liệu.
- Trước cải tiến: {old_stats['valid_comments']} bình luận, {old_stats['unique_abbreviations']} token, {old_stats['abbreviation_occurrences']} lần xuất hiện.
- Sau loại trừ: {len(filtered)} bình luận ({len(filtered)/len(raw):.2%}), {stats['unique_abbreviations']} token, {stats['abbreviation_occurrences']} lần xuất hiện.
- Loại {len(excluded)} lần khớp theo quy tắc: {json.dumps(stats['excluded_reasons'],ensure_ascii=False)}. Comment mất mọi token chỉ ra khỏi filtered, vẫn nằm nguyên trong raw.
- Phân loại comment retained: {json.dumps(stats['confidence_comments'],ensure_ascii=False)}.
- quality_review có {len(review)} cặp comment/token, gồm cả token bị loại để kiểm tra. Phân loại từng cặp: {json.dumps(dict(Counter(r['Mức độ tin cậy'] for r in review)),ensure_ascii=False)}.
- Số trường hợp được con người xác nhận: **0**. Các mức độ tin cậy là dự đoán theo quy tắc, không phải điểm xác suất hay độ chính xác đo được.

| Năm đăng thực tế | Raw | Có viết tắt sau lọc |
|---|---:|---:|
{year_rows}

| Video ID | Raw | Có viết tắt sau lọc |
|---|---:|---:|
{source_rows}

## Chất lượng và xác minh
Các từ một ký tự, mục từ đa nghĩa/chưa có nghĩa, và ok/ad/ib được đưa vào nhóm cần ngữ cảnh. Token dài có nghĩa đơn trong từ điển được xếp độ tin cậy cao nhưng vẫn chưa được người xác nhận. Nghĩa dự kiến không phải nhãn đúng chắc chắn. m/t/k/r/bt và các nghĩa đa nghĩa không tự chuẩn hóa thành một nghĩa chắc chắn. Chuỗi ghép bị loại chưa được thay bằng token mới để tránh tự mở rộng dữ liệu.
Người dùng mở quality_review và điền các ô vàng: kết luận, nghĩa xác nhận, người kiểm tra, ngày và ghi chú. Sheet có danh sách chọn kết luận. Trạng thái gốc vẫn là chưa xác minh; không tự đổi nhãn khi mới điền một ô. Sau rà soát cần thống nhất đầy đủ thông tin và tổng hợp riêng nhãn người xác nhận. Không chỉnh nội dung raw.

## Minh chứng và kiểm thử
comments.xlsx có raw, filtered, by_year, abbreviations, abbreviation_details, source_summary, quality_review. File validation.json ở bộ output ghi các kiểm tra CSV BOM, số dòng 7 sheet, ID duy nhất, ngày hợp lệ/trong phạm vi, tổng năm/tần suất đối chiếu, sheet raw giống workbook trước, {len(hashes)} file output trước không đổi SHA-256. Unit test được ghi riêng trong TEST_RESULTS.md của bộ nộp. Bộ raw vẫn giữ metadata/API JSON công khai, không có API key hay cache request trong submission.

## Hạn chế và kết luận
Dữ liệu chỉ {len(raw)}/5.000 bình luận mục tiêu dài hạn, chưa cân bằng năm/chủ đề và không đại diện cộng đồng YouTube Việt Nam. Nguồn thiên về Schannel và âm nhạc; năm 2022 ít dữ liệu. order=time ưu tiên bình luận mới, API không hỗ trợ lọc khoảng ngày trực tiếp cho commentThreads. Không có nhãn chuẩn do người xác nhận nên chưa tính precision/recall. Có thể bỏ sót viết tắt ngoài từ điển và khớp nhầm còn lại. Định dạng CSV/Excel dùng escape để ngăn nội dung thành công thức, JSON giữ nguyên văn bản. Mốc kết thúc chỉ tính dữ liệu thực tế đã thu thập đến thời điểm chạy, không đảm bảo bao phủ mọi bình luận đến cuối ngày 11/10/2026.
MVP và quy trình dữ liệu đã hoàn thành; bộ nộp là dataset thực tế có khả năng truy nguồn và kiểm tra, cần người dùng xác minh các nhãn ngữ cảnh trước khi sử dụng như dữ liệu đã gán nhãn chuẩn.
'''
    (ROOT/'docs/NV18_FINAL_REPORT.md').write_text(report,encoding='utf-8')
    submission = ROOT/'submission'
    submission.mkdir(exist_ok=True)
    # Never replace an existing submission or reviewer edits.
    package = submission/ out.name
    package.mkdir()
    shutil.copy2(out/'comments.xlsx',package/'NV18_dataset.xlsx')
    (package/'NV18_REPORT.md').write_text(report,encoding='utf-8')
    (package/'README.md').write_text('''# Sản phẩm nộp NV18

Nộp toàn bộ thư mục này: NV18_dataset.xlsx, NV18_REPORT.md, TEST_RESULTS.md và validation.json.
Đọc báo cáo trước khi diễn giải kết quả. filtered là nhận diện tự động, chưa phải nhãn do người xác nhận.
Mở Excel, dùng bộ lọc Mức độ tin cậy và điền ô vàng trong quality_review để rà soát. Không sửa raw; giữ một bản Excel trước khi điền. Các nhãn dự đoán không được coi là xác nhận của người.
Không đính kèm .env, API key, cache/checkpoint, .venv hay những export cũ. Source code có thể nộp riêng nếu giảng viên yêu cầu, loại các mục trên.
''',encoding='utf-8')
    shutil.copy2(out/'validation.json',package/'validation.json')
    print(json.dumps({'output':str(out),'submission':str(package),'statistics':stats,'validation':checks},ensure_ascii=False,indent=2))

if __name__=='__main__':
    import sys
    sys.stdout.reconfigure(encoding='utf-8')
    main()
