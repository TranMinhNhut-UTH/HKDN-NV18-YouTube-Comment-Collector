import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from openpyxl import load_workbook
from collector.management_excel import tables, write_workbook, COMPACT_FILTERED, SHEET_ORDER, detailed_tables
from collector.repair_submission import ROOT, audit

class ManagementExcelTests(unittest.TestCase):
    def test_real_saved_data_and_no_network(self):
        source = ROOT/'outputs/submission_quality_20261011T140043_726546Z'
        with patch('requests.sessions.Session.request',side_effect=AssertionError('Offline only')):
            data,stats = tables(source)
        self.assertEqual(list(data),SHEET_ORDER)
        self.assertEqual(len(data['RAW']),525)
        self.assertEqual(len(data['FILTERED']),96)
        self.assertEqual(len(data['ABBREVIATIONS']),32)
        self.assertEqual(len(data['QUALITY_REVIEW']),136)
        self.assertEqual(sum(r['Số lần giữ'] for r in data['QUALITY_REVIEW']),127)
        self.assertEqual(sum(r['Số lần loại'] for r in data['QUALITY_REVIEW']),15)
        self.assertEqual(sum(r['Số lần giữ']>0 for r in data['QUALITY_REVIEW']),123)
        overview = {r['Chỉ tiêu']:r['Giá trị'] for r in data['OVERVIEW']}
        self.assertEqual(overview['Con người xác nhận đúng'],0)
        self.assertEqual(overview['Bình luận khớp chưa xác minh'],96)
        self.assertAlmostEqual(overview['Tỷ lệ khớp tự động'],96/525)
        self.assertEqual(len(data['OVERVIEW']),32)
        self.assertEqual(len(data['SOURCES']),6)
        self.assertEqual(sum(r['Số bình luận raw'] for r in data['SOURCES']),525)
        self.assertTrue(all(not r['Kết luận người kiểm tra'] for r in data['QUALITY_REVIEW']))

    def test_merges_preserve_counts_ids_and_source_years(self):
        source = ROOT/'outputs/submission_quality_20261011T140043_726546Z'
        before,stats = detailed_tables(source)
        after,_ = tables(source)
        self.assertEqual(before['raw'],after['RAW'])
        self.assertEqual([(r['comment_id'],r['Bình luận nguyên bản']) for r in before['filtered']],
                         [(r['comment_id'],r['Bình luận nguyên bản']) for r in after['FILTERED']])
        merged = {(r['comment_id'],r['Từ viết tắt']):r for r in after['QUALITY_REVIEW']}
        self.assertEqual(len(merged),136)
        for detail in before['abbreviation_details']:
            row = merged[(detail['comment_id'],detail['Từ viết tắt'])]
            self.assertEqual(row['Số lần giữ'],detail['Số lần xuất hiện trong bình luận'])
            for key in ['Bình luận nguyên bản','Ngày đăng','Nguồn video','URL bình luận']:
                self.assertEqual(row[key],detail[key])
        for year in stats['by_year']:
            self.assertEqual(sum(r[f'{year} – Raw'] for r in after['SOURCES']),stats['raw_by_year'][year])
            self.assertEqual(sum(r[f'{year} – Khớp tự động'] for r in after['SOURCES']),stats['by_year'][year])
        for row in after['ABBREVIATIONS']:
            if len(row['Từ viết tắt'])==1:
                self.assertIn('Token một ký tự',row['Ghi chú ngữ cảnh'])
                self.assertNotIn('Cần xem xét',row['Nghĩa dự kiến'])

    def test_plain_export_layout_and_xml(self):
        data,_ = tables(ROOT/'outputs/submission_quality_20261011T140043_726546Z')
        with tempfile.TemporaryDirectory(dir=ROOT/'tests') as tmp:
            path = Path(tmp)/'management.xlsx'
            write_workbook(path,data)
            check = audit(path)
            self.assertEqual(check['table_parts'],0)
            self.assertEqual(check['external_hyperlinks'],0)
            wb = load_workbook(path)
            self.assertEqual(wb.sheetnames,SHEET_ORDER)
            self.assertEqual([c.value for c in wb['FILTERED'][1]],COMPACT_FILTERED)
            headers = [c.value for c in wb['FILTERED'][1]]
            self.assertEqual(wb['FILTERED'].cell(2,headers.index('Ngày đăng')+1).number_format,'dd/mm/yyyy')
            self.assertEqual(wb['FILTERED'].freeze_panes,'A2')
            self.assertTrue(wb['FILTERED'].auto_filter.ref)
            self.assertEqual(wb['RAW'].max_row,526)
            self.assertEqual(wb['RAW'].max_column,27)
            self.assertTrue(wb['RAW']['F2'].alignment.wrap_text)
            self.assertEqual(wb['QUALITY_REVIEW'].max_row,137)
            wb.close()
            with self.assertRaises(FileExistsError):
                write_workbook(path,data)
