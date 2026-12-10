import unittest
import tempfile
from pathlib import Path
from datetime import datetime
from openpyxl import load_workbook
from collector.enrichment import enrich, load_meanings, FILTERED_COLUMNS
from collector.core import Matcher, process
from collector.export import export, COLUMNS

class EnrichmentTests(unittest.TestCase):
    def test_multiple_repeated_ambiguous_unknown(self):
        rows = [{'comment_id':'x', 'text':'KO ko với m VS lạxyz', 'published_at':'2024-01-01T18:00:00Z'}]
        enriched, details = enrich(rows, ['ko','m','vs','lạxyz'], load_meanings())
        self.assertEqual(enriched[0]['Số từ viết tắt'], 5)
        self.assertEqual(enriched[0]['Bình luận chuẩn hóa'], 'không không với m VS lạxyz')
        self.assertIn('Cần kiểm tra ngữ cảnh', enriched[0]['Nghĩa đầy đủ dự kiến'])
        self.assertEqual(len(details), 4)
        self.assertEqual(details[0]['Số lần xuất hiện'], 2)
        self.assertEqual(enriched[0]['Ngày đăng'].day, 2)
        self.assertEqual(rows[0]['text'], 'KO ko với m VS lạxyz')

    def test_layout_and_raw_preservation(self):
        rows = [{'comment_id':'x','text':'KO m','published_at':'2024-01-01T00:00:00Z','comment_url':'https://www.youtube.com/watch?v=abcdefghijk&lc=x'}]
        raw, filtered, stats = process(rows, Matcher(['ko','m']), '2021-10-11','2026-10-11')
        with tempfile.TemporaryDirectory(dir='tests') as tmp:
            out = Path(tmp)/'export'
            export(out, raw, filtered, stats, {'abbreviations':['ko','m']})
            wb = load_workbook(out/'comments.xlsx')
            ws = wb['filtered']
            self.assertEqual([c.value for c in ws[1]][:11], FILTERED_COLUMNS)
            self.assertEqual([c.value for c in wb['raw'][1]], COLUMNS)
            self.assertEqual(wb['raw']['E2'].value, 'KO m')
            self.assertEqual(ws['D2'].value, 'KO m')
            self.assertEqual(ws['E2'].value, 'không m')
            self.assertIsInstance(ws['G2'].value, datetime)
            self.assertEqual(ws['G2'].number_format, 'dd/mm/yyyy')
            self.assertEqual(ws.freeze_panes, 'A2')
            self.assertTrue(ws['D2'].alignment.wrap_text)
            self.assertTrue(ws.auto_filter.ref)
            self.assertTrue(ws.tables)
            self.assertEqual(wb['abbreviation_details'].max_row, 3)
            self.assertTrue(ws['J2'].hyperlink)
            wb.close()
