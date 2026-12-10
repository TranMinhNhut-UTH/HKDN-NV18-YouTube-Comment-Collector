import json
import re
import math
from datetime import datetime
from pathlib import Path
import pandas as pd
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.worksheet.table import Table, TableStyleInfo
from .enrichment import enrich, load_meanings, FILTERED_COLUMNS, DETAIL_COLUMNS

COLUMNS = ['comment_id', 'video_id', 'parent_id', 'is_reply', 'text', 'text_display', 'author', 'author_channel_id', 'author_channel_url', 'author_profile_image_url', 'published_at', 'updated_at', 'like_count', 'total_reply_count', 'can_reply', 'is_public', 'viewer_rating', 'can_rate', 'comment_url', 'video_title', 'channel_id', 'channel_title', 'video_published_at']
COLUMNS += ['comment_kind', 'comment_etag', 'api_comment_json', 'api_video_json']

def safe(value):
    if not isinstance(value, str):
        return value
    value = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]', '', value)
    return "'" + value if value.lstrip().startswith(('=', '+', '-', '@')) else value

def export(out, raw, filtered, stats, manifest):
    out.mkdir(parents=True, exist_ok=False)
    for name, data in [('raw', raw), ('filtered', filtered), ('statistics', stats), ('manifest', manifest)]:
        (out / f'{name}.json').write_text(json.dumps(data, ensure_ascii=False, indent=2, default=lambda value: value.isoformat() if isinstance(value, datetime) else str(value)), encoding='utf-8')
    frames = {}
    for name, rows in [('raw', raw), ('filtered', filtered)]:
        extra = list(dict.fromkeys(k for row in rows for k in row if k not in COLUMNS))
        columns = COLUMNS + (['matched_abbreviations', 'abbreviation_occurrences'] + [k for k in extra if k not in {'matched_abbreviations','abbreviation_occurrences'}] if name == 'filtered' else extra)
        frames[name] = pd.DataFrame(rows, columns=columns).map(safe)
        frames[name].to_csv(out / f'{name}.csv', index=False, encoding='utf-8-sig')
    frames['by_year'] = pd.DataFrame([{'year':y, 'valid_comments':n, 'raw_comments':stats.get('raw_by_year',{}).get(y,0),
                                     'comments_in_date_range':stats.get('in_range_by_year',{}).get(y,0)} for y,n in stats['by_year'].items()])
    frames['abbreviations'] = pd.DataFrame([{'abbreviation': k, 'occurrences': v, 'comments': stats['abbreviation_comment_count'][k]} for k, v in stats['abbreviation_frequency'].items()], columns=['abbreviation', 'occurrences', 'comments'])
    meanings = load_meanings()
    words = manifest.get('abbreviations') or json.loads((Path(__file__).resolve().parents[1] / 'abbreviations.json').read_text(encoding='utf-8'))
    enriched, details = enrich(filtered, words, meanings)
    # Keep original CSV/JSON schema; enrich only the workbook presentation.
    extras = list(dict.fromkeys(k for row in filtered for k in row if k not in COLUMNS and k not in {'matched_abbreviations','abbreviation_occurrences'}))
    frames['filtered'] = pd.DataFrame(enriched, columns=FILTERED_COLUMNS + COLUMNS + ['matched_abbreviations', 'abbreviation_occurrences'] + extras).map(safe)
    frames['abbreviation_details'] = pd.DataFrame(details, columns=DETAIL_COLUMNS).map(safe)
    if manifest.get('quality_presentation'):
        from .quality import PENDING
        for row in enriched:
            row.update({'Từ viết tắt':row['Từ viết tắt phát hiện'], 'Nghĩa dự kiến':row['Nghĩa đầy đủ dự kiến'],
                        'Bình luận nguyên bản':row['Nội dung bình luận gốc'],
                        'Nguồn video':row.get('video_title') or row.get('video_id'),
                        'Mức độ tin cậy':row.get('confidence'), 'Trạng thái xác minh':PENDING})
        priority = ['STT','Từ viết tắt','Nghĩa dự kiến','Bình luận nguyên bản','Ngày đăng','Nguồn video','URL bình luận','Mức độ tin cậy','Trạng thái xác minh']
        remaining = list(dict.fromkeys(k for row in enriched for k in row if k not in priority))
        frames['filtered'] = pd.DataFrame(enriched, columns=priority + remaining).map(safe)
        frames['quality_review'] = pd.DataFrame(manifest['quality_review']).map(safe)
    if 'source_summary' in manifest:
        frames['source_summary'] = pd.DataFrame(manifest['source_summary']).map(safe)
        if frames['source_summary'].empty:
            frames['source_summary'] = pd.DataFrame(columns=['video_id','video_url','status','raw_comments','valid_comments'])
    for name in ['by_year', 'abbreviations', 'abbreviation_details', 'source_summary', 'quality_review']:
        if name in frames:
            frames[name].to_csv(out / f'{name}.csv', index=False, encoding='utf-8-sig')
            (out / f'{name}.json').write_text(frames[name].to_json(orient='records',force_ascii=False,date_format='iso'),encoding='utf-8')
    (out / 'abbreviation_meanings.json').write_text(json.dumps(meanings, ensure_ascii=False, indent=2), encoding='utf-8')
    with pd.ExcelWriter(out / 'comments.xlsx', engine='openpyxl') as writer:
        for name, frame in frames.items():
            # Split automatically before Excel's row limit (header consumes one row).
            for i in range(max(1, (len(frame) + 1048574) // 1048575)):
                sheet = name if i == 0 else f'{name}_{i + 1}'
                frame.iloc[i * 1048575:(i + 1) * 1048575].to_excel(writer, sheet_name=sheet, index=False)
                ws = writer.sheets[sheet]
                ws.freeze_panes = 'A2'
                ws.auto_filter.ref = ws.dimensions
                ws.sheet_view.showGridLines = False
                ws.row_dimensions[1].height = 32
                for cell in ws[1]:
                    cell.font = Font(bold=True, color='FFFFFF')
                    cell.fill = PatternFill('solid', fgColor='17365D')
                    cell.alignment = Alignment(wrap_text=True, vertical='center')
                for column in ws.columns:
                    header = column[0].value
                    widths = {'STT':7, 'Từ viết tắt phát hiện':24, 'Nghĩa đầy đủ dự kiến':48, 'Nghĩa dự kiến':44,
                              'Nội dung bình luận gốc':65, 'Bình luận chuẩn hóa':65, 'Số từ viết tắt':14,
                              'Ngày đăng':16, 'Tên tác giả':24, 'Lượt thích':12, 'URL bình luận':38, 'URL nguồn':38,
                              'Trạng thái chuẩn hóa':42}
                    widths.update({'Từ viết tắt':24,'Bình luận nguyên bản':65,'Nguồn video':38,'Mức độ tin cậy':30,'Trạng thái xác minh':34,'Ghi chú người kiểm tra':44,'Lý do loại trừ':28})
                    ws.column_dimensions[column[0].column_letter].width = widths.get(header, min(40, max(14, len(str(header)) + 2)))
                    for cell in column[1:]:
                        cell.alignment = Alignment(wrap_text=True, vertical='top')
                        if header == 'Ngày đăng':
                            cell.number_format = 'dd/mm/yyyy'
                        if header in {'URL bình luận', 'URL nguồn'} and isinstance(cell.value, str) and cell.value.startswith('https://www.youtube.com/'):
                            cell.hyperlink = cell.value
                            cell.font = Font(color='0563C1', underline='single')
                if len(frame.iloc[i * 1048575:(i + 1) * 1048575]):
                    table = Table(displayName=f'Table_{sheet}', ref=ws.dimensions)
                    table.tableStyleInfo = TableStyleInfo(name='TableStyleMedium2', showRowStripes=True)
                    ws.add_table(table)
                if name in {'filtered', 'abbreviation_details', 'quality_review'}:
                    for row_index in range(2, ws.max_row + 1):
                        ws.row_dimensions[row_index].height = 90
                        if manifest.get('quality_presentation'):
                            readable = {'Bình luận nguyên bản','Nghĩa dự kiến','Nguồn video','Mức độ tin cậy','Trạng thái xác minh'}
                            line_counts = [sum(max(1, math.ceil(len(line)/max(8,ws.column_dimensions[cell.column_letter].width-3)))
                                               for line in str(cell.value or '').split('\n'))
                                           for cell in ws[row_index] if ws.cell(1,cell.column).value in readable]
                            ws.row_dimensions[row_index].height = min(409, max(90, max(line_counts,default=1)*16+8))
