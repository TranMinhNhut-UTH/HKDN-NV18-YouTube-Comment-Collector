import tempfile
import unittest
from pathlib import Path
from openpyxl import load_workbook
from collector.core import Matcher,process
from collector.export import export

class ConsolidationTests(unittest.TestCase):
    def test_review_metadata_preserved_csv_excel(self):
        raw,filtered,stats = process([{'comment_id':'x','text':'m ko','published_at':'2022-01-01T00:00:00Z'}],Matcher(['m','ko']),'2021-10-11','2026-10-11')
        filtered[0].update({'automatic_detection_status':'TOKEN_MATCH_ONLY','human_review_status':'NOT_REVIEWED','assistant_review_notes':'Không chọn nghĩa m'})
        with tempfile.TemporaryDirectory(dir='tests') as tmp:
            out = Path(tmp)/'final'
            export(out,raw,filtered,stats,{'source_summary':[],'abbreviations':['m','ko']})
            wb = load_workbook(out/'comments.xlsx')
            rows = list(wb['filtered'].values)
            record = dict(zip(rows[0],rows[1]))
            self.assertEqual(record['human_review_status'],'NOT_REVIEWED')
            self.assertEqual(record['assistant_review_notes'],'Không chọn nghĩa m')
            self.assertEqual(record['Bình luận chuẩn hóa'],'m không')
            self.assertNotIn('human_review_status',[c.value for c in wb['raw'][1]])
            wb.close()
