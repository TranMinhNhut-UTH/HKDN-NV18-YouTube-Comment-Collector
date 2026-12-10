"""Rebuild a conservative XLSX from saved JSON, with no network or key access."""
import argparse
import hashlib
import json
import posixpath
import re
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import datetime
from pathlib import Path
from zipfile import ZipFile
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill, Alignment
from .enrichment import enrich
from .export import safe

ROOT = Path(__file__).resolve().parents[1]
NS = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
REL = '{http://schemas.openxmlformats.org/package/2006/relationships}'
INVALID_XML = re.compile('[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]')

def audit(path):
    findings = {'file':str(path.relative_to(ROOT)), 'issues':[], 'sheets':{}}
    with ZipFile(path) as archive:
        names = archive.namelist()
        findings['crc_error'] = archive.testzip()
        assert findings['crc_error'] is None
        assert len(names)==len(set(names)), 'Duplicate ZIP entries'
        parsed = {}
        for name in names:
            if name.endswith(('.xml','.rels')):
                payload = archive.read(name).decode('utf-8')
                assert not INVALID_XML.search(payload), name
                parsed[name] = ET.fromstring(payload)
        findings['xml_parts_parsed'] = len(parsed)
        for name, element in parsed.items():
            if name.endswith('.rels'):
                ids = [rel.get('Id') for rel in element]
                assert len(ids)==len(set(ids)), name
                for rel in element:
                    if rel.get('TargetMode')=='External':
                        assert rel.get('Type','').endswith('/hyperlink')
                        assert rel.get('Target','').startswith('https://www.youtube.com/')
                    else:
                        target = rel.get('Target')
                        base = posixpath.dirname(posixpath.dirname(name)) if name!='_rels/.rels' else ''
                        resolved = target.lstrip('/') if target.startswith('/') else posixpath.normpath(posixpath.join(base,target))
                        assert resolved in names, (name,resolved)
            if name.startswith('xl/tables/'):
                columns = element.find(NS+'tableColumns')
                labels = [c.get('name') for c in columns]
                assert len(labels)==int(columns.get('count'))
                assert len({v.casefold() for v in labels})==len(labels)
                assert all(0<len(v)<=255 for v in labels)
        style = parsed['xl/styles.xml']
        xfs = style.find(NS+'cellXfs')
        for collection in ['fonts','fills','borders','cellXfs']:
            node = style.find(NS+collection)
            assert int(node.get('count'))==len(node)
        for xf in xfs:
            for key, collection in [('fontId','fonts'),('fillId','fills'),('borderId','borders')]:
                assert int(xf.get(key,0))<len(style.find(NS+collection))
        findings['styles'] = len(xfs)
        findings['table_parts'] = sum(n.startswith('xl/tables/') for n in names)
        findings['external_hyperlinks'] = sum(rel.get('TargetMode')=='External' for n,e in parsed.items() if n.endswith('.rels') for rel in e)
        for name,e in parsed.items():
            if re.fullmatch(r'xl/worksheets/sheet\d+\.xml',name):
                for cell in e.iter(NS+'c'):
                    assert int(cell.get('s',0))<len(xfs)
    wb = load_workbook(path)
    for ws in wb:
        findings['sheets'][ws.title] = {'rows':ws.max_row-1,'columns':ws.max_column,
            'tables':len(ws.tables),'auto_filter':ws.auto_filter.ref,'conditional_formatting':len(ws.conditional_formatting),
            'hyperlinks':sum(bool(c.hyperlink) for row in ws for c in row),'data_validations':ws.data_validations.count,
            'max_text_length':max((len(c.value) for row in ws for c in row if isinstance(c.value,str)),default=0)}
        for row in ws:
            for cell in row:
                if isinstance(cell.value,str):
                    assert not INVALID_XML.search(cell.value), (ws.title,cell.coordinate)
                    assert len(cell.value)<=32767
                assert cell.data_type!='f', 'No formulas expected in dataset'
        for table in ws.tables.values():
            assert table.ref==ws.dimensions
            assert [c.name for c in table.tableColumns]==[c.value for c in ws[1]]
    wb.close()
    return findings

def load_saved(source):
    read = lambda name: json.loads((source/f'{name}.json').read_text(encoding='utf-8'))
    raw, filtered, manifest = read('raw'), read('filtered'), read('manifest')
    enriched,_ = enrich(filtered,manifest['abbreviations'],read('abbreviation_meanings'))
    for row in enriched:
        row.update({'Từ viết tắt':row['Từ viết tắt phát hiện'],'Nghĩa dự kiến':row['Nghĩa đầy đủ dự kiến'],
                    'Bình luận nguyên bản':row['Nội dung bình luận gốc'],
                    'Nguồn video':row.get('video_title') or row.get('video_id'),
                    'Mức độ tin cậy':row.get('confidence'),'Trạng thái xác minh':'Chưa được con người xác minh'})
    data = {'raw':raw,'filtered':enriched}
    for name in ['by_year','abbreviations','abbreviation_details','quality_review','source_summary']:
        data[name] = manifest['source_summary'] if name=='source_summary' else read(name)
        for row in data[name]:
            if row.get('Ngày đăng'):
                row['Ngày đăng'] = datetime.fromisoformat(row['Ngày đăng'].replace('Z','+00:00')).replace(tzinfo=None)
    return data

def rebuild(source, old, fixed):
    if fixed.exists():
        raise FileExistsError('Refusing to overwrite fixed workbook or reviewer edits')
    hashes = {p:hashlib.sha256(p.read_bytes()).hexdigest() for folder in [ROOT/'outputs', ROOT/'submission']
              for p in folder.rglob('*') if p.is_file() and not p.name.startswith('~$')}
    before = audit(old)
    reference = load_workbook(old)
    data = load_saved(source)
    wb = Workbook()
    wb.remove(wb.active)
    comparisons = {}
    for original in reference:
        ws = wb.create_sheet(original.title)
        headers = [c.value for c in original[1]]
        rows = data[original.title]
        assert len(rows)==original.max_row-1
        ws.append(headers)
        for row in rows:
            ws.append([safe(row.get(h)) for h in headers])
        # No table parts, hyperlink relationships, validation formulas, CF or print names.
        ws.freeze_panes = 'A2'
        ws.auto_filter.ref = ws.dimensions
        ws.sheet_view.showGridLines = False
        for cell in ws[1]:
            cell.font = Font(name='Calibri',size=11,bold=True,color='FFFFFF')
            cell.fill = PatternFill('solid',fgColor='17365D')
            cell.alignment = Alignment(wrap_text=True,vertical='center')
        ws.row_dimensions[1].height = 36
        for column in ws.columns:
            header = column[0].value
            ws.column_dimensions[column[0].column_letter].width = (65 if header in {'Bình luận nguyên bản','Nội dung bình luận gốc','text'}
                else 44 if header in {'Nghĩa dự kiến','Nguồn video'} else 16 if header=='Ngày đăng' else 28)
            for cell in column[1:]:
                cell.font = Font(name='Calibri',size=11)
                # Raw JSON snapshots can be long; avoid costly wrapping across every metadata cell.
                cell.alignment = Alignment(vertical='top',wrap_text=header in {'Bình luận nguyên bản','Nội dung bình luận gốc','Nghĩa dự kiến','Nguồn video','text'})
                if header=='Ngày đăng':
                    cell.number_format = 'dd/mm/yyyy'
        if ws.title in {'filtered','abbreviation_details','quality_review'}:
            for r in range(2,ws.max_row+1):
                ws.row_dimensions[r].height = 100
        if ws.title=='quality_review':
            for key in ['Kết luận người kiểm tra','Nghĩa người xác nhận','Người kiểm tra','Ngày xác minh','Ghi chú người kiểm tra']:
                for cells in ws.iter_rows(min_row=2,min_col=headers.index(key)+1,max_col=headers.index(key)+1):
                    cells[0].fill = PatternFill('solid',fgColor='FFF2CC')
        def blank(value):
            if isinstance(value,float):
                return float(format(value,'.16g'))
            return None if value=='' else value
        # Identify reviewer edits; never silently discard them.
        for new_row, old_row in zip(ws.values,original.values):
            assert [blank(v) for v in new_row]==[blank(v) for v in old_row], (ws.title,'Original differs from saved data; stop to preserve edits')
        comparisons[ws.title] = {'rows':len(rows),'columns':len(headers),'all_cell_values_identical':True}
    wb.save(fixed)
    wb.close()
    reference.close()
    after = audit(fixed)
    rebuilt = load_workbook(fixed)
    reference = load_workbook(old)
    for name in reference.sheetnames:
        assert list(rebuilt[name].values)==list(reference[name].values), name
    raw = list(rebuilt['raw'].values)
    assert len(raw)==526 and len(rebuilt['filtered']['A'])==97
    ids = [r[raw[0].index('comment_id')] for r in raw[1:]]
    assert len(set(ids))==525
    assert not after['table_parts'] and not after['external_hyperlinks']
    rebuilt.close()
    reference.close()
    assert all(hashlib.sha256(p.read_bytes()).hexdigest()==h for p,h in hashes.items())
    report = {'status':'PASS','old':before,'fixed':after,'comparisons':comparisons,
              'previous_files_unchanged':len(hashes),'api_requests':0,'microsoft_excel_verified':False,
              'conclusion':'No structural corruption found by XML/openpyxl. Exact Excel repair trigger not established. Rebuilt with fewer optional OOXML features.'}
    (fixed.parent/'XLSX_REPAIR_VALIDATION.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    return report

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,default=ROOT/'outputs/submission_quality_20261011T140043_726546Z')
    parser.add_argument('--old',type=Path,default=ROOT/'submission/submission_quality_20261011T140043_726546Z/NV18_dataset.xlsx')
    args = parser.parse_args()
    source,old = args.source.resolve(),args.old.resolve()
    assert source.is_relative_to(ROOT) and old.is_relative_to(ROOT)
    fixed = old.with_name('NV18_dataset_fixed.xlsx')
    report = rebuild(source,old,fixed)
    print(json.dumps({'fixed':str(fixed),'status':report['status'],'comparisons':report['comparisons'],
                      'old_optional_parts':{'tables':report['old']['table_parts'],'hyperlinks':report['old']['external_hyperlinks']},
                      'microsoft_excel_verified':False},ensure_ascii=False,indent=2))

if __name__=='__main__':
    import sys
    sys.stdout.reconfigure(encoding='utf-8')
    main()
