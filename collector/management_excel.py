"""Excel for acceptance review. Offline, plain OOXML and no confirmed AI labels."""
import argparse
import hashlib
import json
import math
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill, Alignment
from .core import Matcher, process
from .enrichment import meaning
from .export import COLUMNS, safe
from .quality import CONTEXT, PENDING
from .repair_submission import ROOT, audit, load_saved

FILTERED = ['STT','Từ viết tắt','Nghĩa dự kiến','Bình luận nguyên bản','Ngày đăng','Nguồn video',
            'Trạng thái xác minh','Mức độ tin cậy','Số lần khớp','URL bình luận','comment_id','video_id',
            'Tên tác giả','Lượt thích','Là reply','parent_id','Tên kênh']

def displayed_meaning(token, meanings):
    label = meaning(token, meanings)[0]
    return f'Cần xem xét token một ký tự; {label}' if len(token)==1 else label

REVIEW_GUIDE = [
    ('Đơn vị mỗi dòng','Một dòng quality_review là một cặp comment_id–token. Token lặp nhiều lần trong cùng comment được gom vào Số lần giữ/Số lần loại; không coi số dòng là số lần khớp.'),
    ('Đọc ngữ cảnh','Đọc Bình luận nguyên bản, token, nghĩa dự kiến và lý do loại. Có thể dùng URL nguồn hoặc tra raw bằng comment_id; không sửa raw.'),
    ('Kết luận người kiểm tra','Nhập một trong: Xác nhận viết tắt; Khớp nhầm; Chưa đủ ngữ cảnh. Không chọn xác nhận chỉ vì mức tin cậy tự động cao.'),
    ('Nghĩa người xác nhận','Chỉ điền khi đủ căn cứ từ ngữ cảnh. Với a/e/m/k/t hoặc nghĩa đa nghĩa, để trống nếu chưa xác định được; ghi lý do trong ghi chú.'),
    ('Thông tin người kiểm tra','Điền tên người kiểm tra và ngày thực tế theo dd/mm/yyyy. Các ô vàng là thông tin do người kiểm tra nhập, không phải nhãn AI.'),
    ('Ghi chú người kiểm tra','Ghi căn cứ và trường hợp giữ/loại khác nhau nếu token xuất hiện nhiều lần trong cùng comment. Không suy một kết luận cho mọi lần nếu ngữ cảnh khác nhau.'),
    ('Thống kê xác minh','Điền ô không tự cập nhật OVERVIEW hoặc Trạng thái xác minh. Bản xuất hiện tại vẫn có 0 xác nhận chính thức. Cần quy trình nhập và kiểm tra nhãn riêng trước khi tổng hợp số được người xác nhận.'),
    ('Bảo toàn và đối chiếu','Lưu bản workbook đã điền riêng, giữ bản xuất ban đầu. abbreviation_details chỉ gồm cặp giữ lại; quality_review gồm cả cặp bị loại. Không xóa hàng để che các khớp nhầm.'),
]

def detailed_tables(source):
    data = load_saved(source)
    read = lambda name: json.loads((source/f'{name}.json').read_text(encoding='utf-8'))
    stats, manifest, meanings = read('statistics'), read('manifest'), read('abbreviation_meanings')
    _, refiltered, checked = process(data['raw'],Matcher(manifest['abbreviations']),'2021-10-11','2026-10-11')
    assert {r['comment_id'] for r in refiltered}=={r['comment_id'] for r in data['filtered']}
    for key in ['total_comments','valid_comments','by_year','abbreviation_frequency']:
        assert checked[key]==stats[key]
    assert checked['invalid_dates']==0 and checked['comments_in_date_range']==len(data['raw'])
    human = {r['comment_id'] for r in data['filtered'] if r.get('human_review_status')=='CONFIRMED'}
    # No inference from predicted confidence or partially filled review cells.
    assert not human, 'Human-confirmed input needs an explicit reviewed-label import workflow'
    rows = []
    for row in data['filtered']:
        tokens = row['matched_abbreviations'].split(', ')
        assert all(row['confidence']==CONTEXT for token in tokens if len(token)==1)
        rows.append({'STT':len(rows)+1,'Từ viết tắt':row['Từ viết tắt'],'Nghĩa dự kiến':'; '.join(f'{token}: {displayed_meaning(token,meanings)}' for token in tokens),
            'Bình luận nguyên bản':row['text'],'Ngày đăng':row['Ngày đăng'],'Nguồn video':row['Nguồn video'],
            'Trạng thái xác minh':PENDING,'Mức độ tin cậy':row['confidence'],'Số lần khớp':row['abbreviation_occurrences'],
            'URL bình luận':row['comment_url'],'comment_id':row['comment_id'],'video_id':row['video_id'],
            'Tên tác giả':row.get('author'),'Lượt thích':row.get('like_count'),'Là reply':row.get('is_reply'),
            'parent_id':row.get('parent_id'),'Tên kênh':row.get('channel_title')})
    data['filtered'] = rows
    details = []
    lookup = {(r['comment_id'],r['Từ viết tắt']):r for r in data['quality_review']}
    for row in data['abbreviation_details']:
        q = lookup[(row['comment_id'],row['Từ viết tắt'])]
        details.append({'comment_id':row['comment_id'],'Từ viết tắt':row['Từ viết tắt'],
            'Số lần xuất hiện trong bình luận':row['Số lần xuất hiện'],'Nghĩa dự kiến':displayed_meaning(row['Từ viết tắt'],meanings),
            'Bình luận nguyên bản':row['Nội dung bình luận gốc'],'Ngày đăng':row['Ngày đăng'],
            'Nguồn video':q['Nguồn video'],'URL bình luận':row['URL nguồn'],
            'Mức độ tin cậy tự động':q['Mức độ tin cậy'],'Trạng thái xác minh':PENDING,
            'Cần xem xét token một ký tự':'Có' if len(row['Từ viết tắt'])==1 else 'Không'})
    data['abbreviation_details'] = details
    for row in data['quality_review']:
        row['Nghĩa dự kiến'] = displayed_meaning(row['Từ viết tắt'],meanings) if row['Số lần giữ'] else 'Không gán nghĩa: đã loại theo quy tắc'
        row['Trạng thái xác minh'] = PENDING
        row['Cần xem xét token một ký tự'] = 'Có' if len(row['Từ viết tắt'])==1 else 'Không'
    source_count = len(data['source_summary'])
    overview = [
        ('Phạm vi ngày đăng','11/10/2021–11/10/2026','UTC+07','Lọc ngày bình luận, không lọc ngày video.'),
        ('Nguồn đã thử',source_count,'video','Bao gồm nguồn không thu được bình luận.'),
        ('Nguồn có dữ liệu',sum(r['raw_comments']>0 for r in data['source_summary']),'video','Có ít nhất một bình luận.'),
        ('Bình luận duy nhất',len(data['raw']),'bình luận','Dedup theo comment ID.'),
        ('Bình luận khớp tự động',len(rows),'bình luận','Không phải số trường hợp đã xác nhận đúng.'),
        ('Token khác nhau',len(stats['abbreviation_frequency']),'token','Sau quy tắc loại trừ.'),
        ('Tỷ lệ khớp tự động',len(rows)/len(data['raw']) if data['raw'] else 0,'tỷ lệ','Bình luận khớp / tổng bình luận.'),
        ('Lần khớp tự động',sum(stats['abbreviation_frequency'].values()),'lần','Một token lặp trong comment được tính nhiều lần.'),
        ('Cặp comment-token giữ lại',len(details),'cặp','Một dòng abbreviation_details = một token khác nhau trong một bình luận.'),
        ('Con người xác nhận đúng',len(human),'bình luận','Chỉ tính nhãn xác nhận chính thức, không suy từ nhãn tự động.'),
        ('Bình luận khớp chưa xác minh',len(rows)-len(human),'bình luận','Điền ô vàng ở quality_review. Nhãn đúng chưa được thống kê lại từ các ô này.'),
        ('Độ tin cậy cao (tự động)',stats['confidence_comments'].get('Khớp có độ tin cậy cao',0),'bình luận','Không phải độ chính xác đo được.'),
        ('Cần ngữ cảnh (tự động)',stats['confidence_comments'].get(CONTEXT,0),'bình luận','Token ngắn/đa nghĩa, nghĩa chưa chắc chắn.'),
        ('Đơn vị quality_review',len(data['quality_review']),'cặp comment-token','Một dòng = một comment-token, gồm khớp giữ và khớp bị loại; không phải một lần xuất hiện.'),
        ('Raw nguyên bản',len(data['raw']),'bình luận','Giữ nội dung và metadata. Tra cứu bằng comment_id từ các sheet khác.'),
        ('Kiểm thử Microsoft Excel','Chưa kiểm chứng','trạng thái','Kiểm tra offline ZIP/XML/openpyxl; chưa xác nhận mở trong Excel thực tế.'),
    ]
    overview += [(f'Năm {year}',stats['raw_by_year'].get(year,0),'bình luận raw',f"Khớp tự động: {count}; con người xác nhận đúng: 0") for year,count in stats['by_year'].items()]
    groups = {
        'Kết quả thu thập':['Phạm vi ngày đăng','Nguồn đã thử','Nguồn có dữ liệu','Bình luận duy nhất','Raw nguyên bản'],
        'Kết quả nhận diện':['Bình luận khớp tự động','Token khác nhau','Tỷ lệ khớp tự động','Lần khớp tự động','Cặp comment-token giữ lại'],
        'Chất lượng dữ liệu':['Con người xác nhận đúng','Bình luận khớp chưa xác minh','Độ tin cậy cao (tự động)','Cần ngữ cảnh (tự động)','Đơn vị quality_review'],
        'Phân bố thời gian':[f'Năm {year}' for year in stats['by_year']],
        'Ghi chú và hạn chế':['Kiểm thử Microsoft Excel'],
    }
    lookup_overview = {row[0]:row for row in overview}
    assert set(lookup_overview)=={item for items in groups.values() for item in items}
    grouped = [{'Nhóm':group,**dict(zip(['Chỉ tiêu','Giá trị','Đơn vị','Diễn giải'],lookup_overview[item]))}
               for group,items in groups.items() for item in items]
    grouped.extend([
        {'Nhóm':'Ghi chú và hạn chế','Chỉ tiêu':'Hướng dẫn xác minh','Giá trị':'REVIEW_GUIDE','Đơn vị':'sheet','Diễn giải':'Đọc hướng dẫn rồi điền ô vàng trong quality_review; mỗi dòng là một cặp comment-token.'},
        {'Nhóm':'Ghi chú và hạn chế','Chỉ tiêu':'Giới hạn mẫu','Giá trị':'Chưa đại diện','Đơn vị':'ghi chú','Diễn giải':'Nguồn/năm chưa cân bằng, 525 chưa đạt mục tiêu dài hạn 5.000. Chưa có nhãn chuẩn để đo precision/recall.'},
    ])
    source_years = []
    for record in data['source_summary']:
        raw_years, valid_years = json.loads(record.pop('raw_by_year')), json.loads(record.pop('valid_by_year'))
        for year in stats['by_year']:
            source_years.append({'video_id':record['video_id'],'Năm':int(year),'Bình luận raw':raw_years.get(year,0),
                                'Khớp tự động':valid_years.get(year,0),'Con người xác nhận đúng':0})
        record['Phân bố raw theo năm'] = '\n'.join(f'{year}: {raw_years.get(year,0)}' for year in stats['by_year'])
        record['Phân bố khớp tự động theo năm'] = '\n'.join(f'{year}: {valid_years.get(year,0)}' for year in stats['by_year'])
    data = {'OVERVIEW':grouped,**data,'source_by_year':source_years,
            'REVIEW_GUIDE':[{'Mục':key,'Hướng dẫn':text} for key,text in REVIEW_GUIDE]}
    return data,stats

SHEET_ORDER = ['OVERVIEW','FILTERED','ABBREVIATIONS','QUALITY_REVIEW','SOURCES','RAW']
COMPACT_FILTERED = ['STT','Từ viết tắt','Nghĩa dự kiến','Ghi chú ngữ cảnh','Bình luận nguyên bản','Ngày đăng',
                    'Nguồn video','URL bình luận','Trạng thái xác minh','Mức độ tin cậy','Số lần khớp',
                    'comment_id','video_id','Tên tác giả','Lượt thích','Là reply','parent_id','Tên kênh']

def meaning_parts(token,meanings):
    entry = meanings.get(token)
    label = entry if isinstance(entry,str) else ' / '.join(entry.get('candidates',[])) if isinstance(entry,dict) else ''
    notes = []
    if len(token)==1: notes.append('Token một ký tự: cần xem xét ngữ cảnh')
    if not isinstance(entry,str): notes.append('Đa nghĩa/chưa xác định; không chọn nghĩa khi thiếu ngữ cảnh')
    if not entry: notes.append('Chưa có nghĩa trong từ điển')
    if token in {'ok','ad','ib'}: notes.append('Cần kiểm tra cách dùng trong ngữ cảnh')
    return label, '; '.join(notes)

def tables(source):
    """Compact six-sheet presentation; detailed intermediate rows are not exported."""
    old,stats = detailed_tables(source)
    meanings = json.loads((source/'abbreviation_meanings.json').read_text(encoding='utf-8'))
    raw_index = {r['comment_id']:r for r in old['raw']}
    filtered = []
    for record in old['filtered']:
        row = dict(record)
        tokens = row['Từ viết tắt'].split(', ')
        row['Nghĩa dự kiến'] = '\n'.join(f'{token}: {meaning_parts(token,meanings)[0]}' for token in tokens)
        row['Ghi chú ngữ cảnh'] = '\n'.join(f'{token}: {meaning_parts(token,meanings)[1]}' for token in tokens if meaning_parts(token,meanings)[1])
        filtered.append(row)
    abbreviations = [{'Từ viết tắt':token,'Nghĩa dự kiến':meaning_parts(token,meanings)[0],
                      'Ghi chú ngữ cảnh':meaning_parts(token,meanings)[1],'Số lần xuất hiện':count,
                      'Số bình luận chứa token':stats['abbreviation_comment_count'][token],
                      'Trạng thái xác minh':PENDING} for token,count in stats['abbreviation_frequency'].items()]
    details = {(r['comment_id'],r['Từ viết tắt']):r for r in old['abbreviation_details']}
    review = []
    for record in old['quality_review']:
        row = dict(record)
        token = row['Từ viết tắt']
        row['Nghĩa dự kiến'],row['Ghi chú ngữ cảnh'] = meaning_parts(token,meanings)
        if not row['Số lần giữ']:
            row['Nghĩa dự kiến'] = ''
            row['Ghi chú ngữ cảnh'] = 'Không gán nghĩa cho khớp bị loại; ' + row['Ghi chú ngữ cảnh']
        row['video_id'] = raw_index[row['comment_id']]['video_id']
        row['Số lần xuất hiện trong bình luận'] = row['Số lần giữ']
        row['Tổng lần nhận diện trước loại trừ'] = row['Số lần giữ']+row['Số lần loại']
        row['Loại cặp comment-token'] = 'Giữ và loại một phần' if row['Số lần giữ'] and row['Số lần loại'] else 'Giữ lại' if row['Số lần giữ'] else 'Đã loại'
        row['Hướng dẫn xác minh'] = 'Một dòng = một cặp comment-token. Điền ô vàng; nghĩa chỉ điền khi đủ ngữ cảnh. Xem 8 hướng dẫn trong OVERVIEW.'
        if row['Số lần giữ']:
            detail = details[(row['comment_id'],token)]
            assert detail['Số lần xuất hiện trong bình luận']==row['Số lần giữ']
            assert detail['Bình luận nguyên bản']==row['Bình luận nguyên bản'] and detail['Ngày đăng']==row['Ngày đăng']
            assert detail['URL bình luận']==row['URL bình luận'] and detail['Nguồn video']==row['Nguồn video']
        review.append(row)
    sources = []
    for record in old['source_summary']:
        row = {key:value for key,value in record.items() if not key.startswith('Phân bố')}
        for yearrow in old['source_by_year']:
            if yearrow['video_id']==row['video_id']:
                year = yearrow['Năm']
                row[f'{year} – Raw'] = yearrow['Bình luận raw']
                row[f'{year} – Khớp tự động'] = yearrow['Khớp tự động']
                row[f'{year} – Người xác nhận'] = yearrow['Con người xác nhận đúng']
        labels = {'video_url':'URL video','video_title':'Nguồn video','channel_title':'Tên kênh',
                  'raw_comments':'Số bình luận raw','valid_comments':'Số bình luận khớp tự động',
                  'valid_ratio':'Tỷ lệ khớp tự động','status':'Trạng thái nguồn'}
        sources.append({labels.get(key,key):value for key,value in row.items()})
    overview = [dict(r) for r in old['OVERVIEW']]
    for row in overview:
        row['Diễn giải'] = row['Diễn giải'].replace('abbreviation_details','QUALITY_REVIEW (cặp giữ lại)').replace('quality_review','QUALITY_REVIEW')
        if row['Chỉ tiêu']=='Hướng dẫn xác minh': row['Giá trị']='OVERVIEW / QUALITY_REVIEW'
    overview.extend({'Nhóm':'Hướng dẫn QUALITY_REVIEW','Chỉ tiêu':key,'Giá trị':'Người kiểm tra tự điền',
                     'Đơn vị':'hướng dẫn','Diễn giải':text.replace('quality_review','QUALITY_REVIEW').replace('abbreviation_details chỉ gồm cặp giữ lại;','Cặp có Số lần giữ > 0 được giữ lại;')}
                    for key,text in REVIEW_GUIDE)
    compact = dict(zip(SHEET_ORDER,[overview,filtered,abbreviations,review,sources,old['raw']]))
    assert len(review)==136 and sum(r['Số lần giữ']>0 for r in review)==len(details)==123
    assert sum(r['Số lần giữ'] for r in review)==127 and sum(r['Số lần loại'] for r in review)==15
    for year in stats['by_year']:
        assert sum(r[f'{year} – Raw'] for r in sources)==stats['raw_by_year'][year]
        assert sum(r[f'{year} – Khớp tự động'] for r in sources)==stats['by_year'][year]
    return compact,stats

def write_workbook(path,data):
    if path.exists():
        raise FileExistsError('Never overwrite a previous workbook')
    wb = Workbook()
    wb.remove(wb.active)
    for name,rows in data.items():
        ws = wb.create_sheet(name)
        headers = COLUMNS if name=='RAW' else COMPACT_FILTERED if name=='FILTERED' else list(rows[0])
        ws.append(headers)
        for row in rows:
            ws.append([safe(row.get(header)) for header in headers])
        ws.freeze_panes = 'A2'
        ws.auto_filter.ref = ws.dimensions
        ws.sheet_view.showGridLines = False
        ws.row_dimensions[1].height = 40
        for cell in ws[1]:
            cell.font = Font(name='Calibri',size=11,bold=True,color='FFFFFF')
            cell.fill = PatternFill('solid',fgColor='17365D')
            cell.alignment = Alignment(vertical='center',wrap_text=True)
        widths = {'STT':7,'Từ viết tắt':20,'Nghĩa dự kiến':42,'Bình luận nguyên bản':65,'Ngày đăng':16,
                  'Nguồn video':38,'Trạng thái xác minh':33,'Mức độ tin cậy':30,'Mức độ tin cậy tự động':30,
                  'URL bình luận':38,'Chỉ tiêu':38,'Giá trị':27,'Đơn vị':22,'Diễn giải':80,'Ghi chú người kiểm tra':40,
                  'Nhóm':27,'Mục':32,'Hướng dẫn':100,'Ghi chú ngữ cảnh':38,'Hướng dẫn xác minh':44}
        raw_widths = {'comment_id':34,'video_id':16,'parent_id':34,'text':75,'text_display':75,'author':28,
                      'published_at':25,'updated_at':25,'video_published_at':25,'video_title':55,'channel_title':32,
                      'api_comment_json':85,'api_video_json':85}
        for column in ws.columns:
            header = column[0].value
            width = widths.get(header,30)
            if name=='RAW':
                width = raw_widths.get(header,42 if header.endswith('_url') else 16 if header in {'is_reply','like_count','total_reply_count','can_reply','is_public','viewer_rating','can_rate'} else 32)
            ws.column_dimensions[column[0].column_letter].width = width
            for cell in column[1:]:
                cell.font = Font(name='Calibri',size=11)
                cell.alignment = Alignment(vertical='top',wrap_text=True)
                if header=='Ngày đăng':
                    cell.number_format = 'dd/mm/yyyy'
                if name=='QUALITY_REVIEW' and header in {'Kết luận người kiểm tra','Nghĩa người xác nhận','Người kiểm tra','Ngày xác minh','Ghi chú người kiểm tra'}:
                    cell.fill = PatternFill('solid',fgColor='FFF2CC')
        for row in ws.iter_rows(min_row=2):
            # Size raw for readable content, not the much longer API JSON snapshot.
            visible = [cell for cell in row if name!='RAW' or ws.cell(1,cell.column).value in {'text','text_display','author','video_title','channel_title'}]
            lines = max(sum(max(1,math.ceil(len(part)/(ws.column_dimensions[cell.column_letter].width-3))) for part in str(cell.value or '').split('\n')) for cell in visible)
            ws.row_dimensions[row[0].row].height = min(409,max(32,lines*16+8))
        if name=='OVERVIEW':
            for row in ws.iter_rows(min_row=2):
                if row[1].value=='Tỷ lệ khớp tự động':
                    row[2].number_format = '0.00%'
                if row[0].row==2 or row[0].value!=ws.cell(row[0].row-1,1).value:
                    for cell in row:
                        cell.fill = PatternFill('solid',fgColor='E3EBF5')
                        cell.font = Font(name='Calibri',size=11,bold=True)
        # Deliberately no Tables, hyperlinks, formulas, CF, validation or print names.
    wb.save(path)
    wb.close()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,default=ROOT/'outputs/submission_quality_20261011T140043_726546Z')
    args = parser.parse_args()
    source = args.source.resolve()
    assert source.is_relative_to(ROOT)
    hashes = {p:hashlib.sha256(p.read_bytes()).hexdigest() for folder in [ROOT/'outputs',ROOT/'submission'] for p in folder.rglob('*') if p.is_file() and not p.name.startswith('~$')}
    data,stats = tables(source)
    out = ROOT/'submission'/('management_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S_%fZ'))
    out.mkdir()
    path = out/'NV18_dataset_management.xlsx'
    write_workbook(path,data)
    result = audit(path)
    wb = load_workbook(path)
    assert wb.sheetnames==SHEET_ORDER
    previous = load_workbook(ROOT/'submission/submission_quality_20261011T140043_726546Z/NV18_dataset_fixed.xlsx')
    assert list(wb['RAW'].values)==list(previous['raw'].values)
    previous.close()
    for name,rows in data.items():
        ws = wb[name]
        assert ws.max_row==len(rows)+1 and ws.freeze_panes=='A2' and ws.auto_filter.ref
        headers = [c.value for c in ws[1]]
        for cells,record in zip(ws.iter_rows(min_row=2,values_only=True),rows):
            for value,header in zip(cells,headers):
                expected = safe(record.get(header))
                if isinstance(expected,float): expected = float(format(expected,'.16g'))
                if expected=='': expected = None
                assert value==expected,(name,header)
        for row in ws:
            for cell in row:
                if isinstance(cell.value,datetime): assert cell.number_format=='dd/mm/yyyy'
    assert len({r['comment_id'] for r in data['RAW']})==525 and len(data['FILTERED'])==96
    assert sum(r['Số lần giữ'] for r in data['QUALITY_REVIEW'])==127
    assert sum(r['Số bình luận raw'] for r in data['SOURCES'])==525
    assert sum(r['Số bình luận khớp tự động'] for r in data['SOURCES'])==96
    assert not result['table_parts'] and not result['external_hyperlinks']
    assert all(not ws.conditional_formatting and not ws.data_validations.count for ws in wb)
    wb.close()
    assert all(hashlib.sha256(p.read_bytes()).hexdigest()==h for p,h in hashes.items())
    result.update(status='PASS',raw_unchanged=True,previous_files_unchanged=len(hashes),api_requests=0,microsoft_excel_verified=False)
    (out/'VALIDATION.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    short = {word:{'retained_comments':sum(word in r['Từ viết tắt'].split(', ') for r in data['FILTERED']),
                  'retained_occurrences':stats['abbreviation_frequency'].get(word,0),
                  'review_pairs':sum(r['Từ viết tắt']==word for r in data['QUALITY_REVIEW'])} for word in ['a','e','m','t','k','r']}
    report = f'''# NV18 – Báo cáo nghiệm thu dữ liệu

Workbook mới tạo hoàn toàn offline từ {source.relative_to(ROOT).as_posix()}. Không sửa dataset/checkpoint cũ.
525 bình luận duy nhất; 6 nguồn đã thử, 5 nguồn có dữ liệu. 96 bình luận khớp tự động, 32 token, 127 lần xuất hiện, tỷ lệ 18,29%. Không coi 96 là số trường hợp xác nhận đúng. Con người xác nhận: 0.

Workbook có đúng 6 sheet theo thứ tự: OVERVIEW, FILTERED, ABBREVIATIONS, QUALITY_REVIEW, SOURCES, RAW.
OVERVIEW giữ đủ 24 dòng tổng quan của bản trước, gồm thống kê năm và các nhóm thu thập/nhận diện/chất lượng/hạn chế; thêm 8 hướng dẫn xác minh. FILTERED có 18 cột, mỗi dòng một bình luận; nghĩa dự kiến và ghi chú ngữ cảnh tách riêng. ABBREVIATIONS có 32 token, nghĩa dự kiến, ghi chú, số lần và số bình luận chứa token. RAW giữ nguyên 27 trường, nội dung và metadata; comment_id giúp liên kết các sheet.
QUALITY_REVIEW gộp 136 cặp comment-token gồm 123 cặp giữ lại (127 lần) và 13 cặp chỉ bị loại; tổng số lần bị loại 15. Số lần giữ/Số lần loại/Tổng lần nhận diện phân biệt lần xuất hiện với số dòng. Số lần xuất hiện trong bình luận là số lần giữ, tương ứng bảng details trước. Giữ nội dung, ngày, nguồn, URL, mức tin cậy, lý do loại, trạng thái, cờ token ngắn, thêm video_id và các ô người kiểm tra. Hướng dẫn xác minh nằm trong từng dòng và 8 mục OVERVIEW. Không tạo nhãn người xác nhận.
SOURCES có một dòng mỗi video (6 dòng), giữ thông tin nguồn/tổng/tỷ lệ/trạng thái và các cột Raw/Khớp tự động/Người xác nhận cho từng năm 2021–2026, thay JSON và bảng video-năm riêng. Đối chiếu từng năm với bản trước: tổng raw 525, khớp 96, người xác nhận 0. Metadata API chi tiết ở RAW.

Rà soát token ngắn: {json.dumps(short,ensure_ascii=False)}. Tất cả token một ký tự còn giữ đều yêu cầu xác minh ngữ cảnh, kể cả e dù từ điển dự kiến em. Nghĩa/các nghĩa ứng viên chỉ nằm ở Nghĩa dự kiến, cảnh báo nằm ở Ghi chú ngữ cảnh; QUALITY_REVIEW giữ cờ cần xem xét token một ký tự. m chỉ nằm ở các trường hợp bị loại. Quy tắc nhận diện giữ nguyên; 15 lần khớp bị loại vẫn kiểm tra được trong QUALITY_REVIEW.

Phân bố raw/khớp tự động theo năm: {json.dumps({year:[stats['raw_by_year'][year],count] for year,count in stats['by_year'].items()},ensure_ascii=False)}.
Nhãn độ tin cậy tự động: 36 bình luận độ tin cậy cao, 60 cần ngữ cảnh; 0 người xác nhận. Nguồn/năm chưa cân bằng, 525 chưa đạt mục tiêu dài hạn 5.000; chưa có bộ nhãn chuẩn để đo precision/recall.

Kiểm tra từng giá trị ô, số dòng, tổng thống kê, ngày, ID, XML/ZIP/styles/relationships: PASS. Raw giống bản fixed trước. {len(hashes)} file cũ giữ SHA-256. Không Tables, hyperlinks tự động, công thức, conditional formatting hoặc validation. Giữ autoFilter, freeze A2, font/header/wrap text và dd/mm/yyyy. URL là văn bản.
**Chưa kiểm chứng mở bằng Microsoft Excel thực tế**, không bảo đảm cảnh báo trước đây đã hết. Kết quả unit test được ghi trong TEST_RESULTS.md.
'''
    (out/'REPORT.md').write_text(report,encoding='utf-8')
    (ROOT/'docs/MANAGEMENT_EXCEL_REPORT.md').write_text(report,encoding='utf-8')
    (out/'README.md').write_text('''# Bộ nghiệm thu NV18

Nộp NV18_dataset_management.xlsx, REPORT.md, VALIDATION.json và TEST_RESULTS.md. Có đúng 6 sheet: OVERVIEW, FILTERED, ABBREVIATIONS, QUALITY_REVIEW, SOURCES, RAW. Đọc tổng quan và 8 hướng dẫn xác minh trong OVERVIEW trước; FILTERED là kết quả tự động chưa xác minh. Tra RAW bằng comment_id.
QUALITY_REVIEW mỗi dòng là một cặp comment-token, gồm giữ và loại, không phải một lần xuất hiện; dùng Số lần giữ/Số lần loại để đếm. Điền ô vàng: kết luận Xác nhận viết tắt/Khớp nhầm/Chưa đủ ngữ cảnh, nghĩa khi đủ căn cứ, người kiểm tra, ngày thực tế dd/mm/yyyy và lý do. Token nhiều lần có ngữ cảnh khác nhau cần ghi rõ. SOURCES giữ tổng và các cột số theo từng video/năm.
Không sửa RAW. Điền ô không tự cập nhật thống kê xác nhận; chỉ sau quy trình nhập và kiểm tra nhãn mới tổng hợp xác nhận của con người. Nghĩa dự kiến và ghi chú ngữ cảnh tách biệt, không coi nghĩa ứng viên là nghĩa đã xác nhận.
Không có API key/cache/checkpoint trong bộ nộp. Microsoft Excel thực tế chưa được kiểm chứng.
''',encoding='utf-8')
    (out/'TEST_RESULTS.md').write_text('''# Kiểm tra bản xuất

Kiểm tra dữ liệu và XLSX của lần xuất này: PASS. Xem VALIDATION.json. Chạy unit test riêng bằng:
`.venv\\Scripts\\python.exe -m unittest discover -s tests -v`
Kết quả chạy unit test cần ghi theo lần chạy thực tế, không suy từ việc xuất thành công.
Chưa kiểm chứng mở bằng Microsoft Excel thực tế.
''',encoding='utf-8')
    print(json.dumps({'output':str(out),'xlsx':str(path),'row_counts':{k:len(v) for k,v in data.items()},'short_tokens':short,'validation':result['status']},ensure_ascii=False,indent=2))

if __name__=='__main__':
    import sys
    sys.stdout.reconfigure(encoding='utf-8')
    main()
