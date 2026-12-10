import unittest
import tempfile
from pathlib import Path
from openpyxl import load_workbook
from unittest.mock import patch
from collector.core import Matcher
from collector.enrichment import enrich, load_meanings
from collector.quality import assess, HIGH, CONTEXT
from collector.submission import prepare
from collector.export import export

class QualityTests(unittest.TestCase):
    def setUp(self):
        self.words = ['m','a','k','v','h','t','ko','r','bt']
        self.matcher = Matcher(self.words)

    def test_exclusions_and_mixed_comment(self):
        self.assertEqual(self.matcher.find('M-TP ko 61 k :v M+a+n+g+a+a m.n a.c'), ['ko'])
        self.assertEqual(self.matcher.find('m ơi k biết r'), ['m','k','r'])
        self.assertEqual(self.matcher.find('2 h 3 m'), [])

    def test_case_boundaries_and_units(self):
        self.assertEqual(self.matcher.find('m-tp KO 61k không'), ['ko'])
        self.assertEqual(self.matcher.find('k quen nha'), ['k'])
        self.assertEqual(self.matcher.find('trong koala'), [])

    def test_normalization_does_not_replace_excluded(self):
        enriched,_ = enrich([{'text':'M-TP ko :v','comment_id':'x'}], self.words,load_meanings())
        self.assertEqual(enriched[0]['Bình luận chuẩn hóa'],'M-TP không :v')
        self.assertEqual(enriched[0]['Số từ viết tắt'],1)

    def test_confidence_and_no_human_claim(self):
        rows = [{'comment_id':'x','text':'ko','published_at':'2022-01-01T00:00:00Z'},
                {'comment_id':'y','text':'m ko','published_at':'2023-01-01T00:00:00Z'},
                {'comment_id':'z','text':'M-TP','published_at':'2024-01-01T00:00:00Z'}]
        with patch('requests.sessions.Session.request',side_effect=AssertionError('Network forbidden')):
            raw,filtered,stats,review,excluded = prepare(rows,self.words,load_meanings())
        self.assertEqual(raw,rows)
        self.assertEqual([r['confidence'] for r in filtered],[HIGH,CONTEXT])
        self.assertEqual(stats['abbreviation_occurrences'],3)
        self.assertEqual(len(excluded),1)
        self.assertTrue(all(r['human_review_status']=='NOT_REVIEWED' for r in filtered))

    def test_submission_layout_counts_and_review(self):
        rows = [{'comment_id':'x','video_id':'abcdefghijk','text':'M-TP ko',
                 'published_at':'2022-01-01T00:00:00Z','comment_url':'https://www.youtube.com/watch?v=abcdefghijk&lc=x'}]
        raw,filtered,stats,review,_ = prepare(rows,self.words,load_meanings())
        with tempfile.TemporaryDirectory(dir='tests') as tmp:
            out = Path(tmp)/'export'
            export(out,raw,filtered,stats,{'abbreviations':self.words,'quality_presentation':True,'quality_review':review,'source_summary':[]})
            wb = load_workbook(out/'comments.xlsx')
            self.assertEqual([c.value for c in wb['filtered'][1]][:9],
                             ['STT','Từ viết tắt','Nghĩa dự kiến','Bình luận nguyên bản','Ngày đăng','Nguồn video','URL bình luận','Mức độ tin cậy','Trạng thái xác minh'])
            self.assertEqual(wb['quality_review'].max_row,3)
            self.assertEqual(wb['abbreviation_details'].max_row,2)
            self.assertEqual(wb['filtered']['D2'].value,'M-TP ko')
            self.assertEqual(wb['filtered']['E2'].number_format,'dd/mm/yyyy')
            wb.close()
