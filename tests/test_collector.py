import json
import tempfile
import unittest
import requests
from pathlib import Path
from unittest.mock import patch, Mock
from openpyxl import load_workbook
from collector.core import Matcher, process, video_id
from collector.api import collect, YouTubeClient, APIError
from collector.export import export

class Tests(unittest.TestCase):
    def test_match_boundaries_and_unicode(self):
        matcher = Matcher(['k', 'm', 't', 'ko', 'đc'])
        self.assertEqual(matcher.find('không team mik KO, k! ĐC đc123 _ko'), ['ko', 'k', 'đc'])
        self.assertEqual(matcher.find('ĐC'), ['đc'])

    def test_video_inputs(self):
        for value in ['abcdefghijk', 'https://youtu.be/abcdefghijk?t=1', 'https://www.youtube.com/watch?v=abcdefghijk', 'https://youtube.com/shorts/abcdefghijk']:
            self.assertEqual(video_id(value), 'abcdefghijk')
        with self.assertRaises(ValueError):
            video_id('https://evil.com/watch?v=abcdefghijk')

    def test_dates_dedup_stats(self):
        rows = json.loads(Path('tests/fixtures/sample.json').read_text(encoding='utf-8'))
        raw, filtered, stats = process(rows, Matcher(['mn','ko','ngta','mik','cx','đc']), '2021-10-11', '2026-10-11')
        self.assertEqual(len(raw), 5)
        self.assertEqual(len(filtered), 2)
        self.assertEqual(stats['duplicates_removed'], 1)
        self.assertEqual(stats['invalid_dates'], 1)
        self.assertEqual(stats['abbreviation_frequency']['ko'], 2)
        self.assertEqual(stats['abbreviation_comment_count']['ko'], 1)

    def test_pagination_replies_old_parent(self):
        def comment(cid, parent=None):
            return {'id': cid, 'snippet': {'textOriginal': 'ko', 'publishedAt': '2020-01-01T00:00:00Z', **({'parentId': parent} if parent else {})}}
        client = Mock()
        client.get.side_effect = [
            {'items':[{'snippet': {'title':'Test'}}]},
            {'items':[{'snippet':{'topLevelComment':comment('p'), 'totalReplyCount':2}}], 'nextPageToken':'next'},
            {'items':[comment('r1', 'p')], 'nextPageToken':'replynext'},
            {'items':[comment('r2', 'p')]},
            {'items':[{'snippet':{'topLevelComment':comment('p2'),'totalReplyCount':0}}]}
        ]
        rows, errors = [], []
        collect(client, ['abcdefghijk'], rows, errors)
        self.assertEqual([r['comment_id'] for r in rows], ['p','r1','r2','p2'])
        self.assertFalse(errors)
        self.assertEqual(client.get.call_args_list[3].kwargs['pageToken'], 'replynext')

    def test_limit(self):
        client = Mock()
        client.get.side_effect = [{'items':[{'snippet':{}}]}, {'items':[{'snippet':{'topLevelComment':{'id':'a','snippet':{}}, 'totalReplyCount':5}}]}]
        rows = []
        collect(client, ['abcdefghijk'], rows, [], 1)
        self.assertEqual(len(rows), 1)
        self.assertEqual(client.get.call_count, 2)

    def test_api_quota_and_request_limit(self):
        client = YouTubeClient('SECRET', 1)
        response = Mock(ok=False, status_code=403)
        response.json.return_value = {'error':{'errors':[{'reason':'quotaExceeded'}]}}
        with patch.object(client.session, 'get', return_value=response):
            with self.assertRaises(APIError) as ctx:
                client.get('comments')
            self.assertEqual(ctx.exception.reason, 'quotaExceeded')
        with self.assertRaises(APIError) as ctx:
            client.get('comments')
        self.assertEqual(ctx.exception.reason, 'requestLimitReached')

    def test_network_retries(self):
        client = YouTubeClient('SECRET')
        with patch.object(client.session, 'get', side_effect=requests.ConnectionError('SECRET URL')), patch('collector.api.time.sleep'):
            with self.assertRaises(APIError) as ctx:
                client.get('comments')
        self.assertEqual(ctx.exception.reason, 'networkError')
        self.assertNotIn('SECRET', str(ctx.exception))
        self.assertEqual(client.requests, 4)

    def test_partial_api_error_keeps_rows(self):
        client = Mock()
        client.get.side_effect = [{'items':[{'snippet':{}}]}, {'items':[{'snippet':{'topLevelComment':{'id':'a','snippet':{}}, 'totalReplyCount':1}}]}, APIError('quotaExceeded', 403)]
        rows, errors = [], []
        collect(client, ['abcdefghijk'], rows, errors)
        self.assertEqual(len(rows), 1)
        self.assertEqual(errors[0]['reason'], 'quotaExceeded')

    def test_export_safe_and_empty(self):
        with tempfile.TemporaryDirectory(dir='tests') as tmp:
            out = Path(tmp) / 'export'
            raw, filtered, stats = process([{'comment_id':'x','text':'=ko','published_at':'2024-01-01T00:00:00Z'}], Matcher(['ko']), '2021-10-11','2026-10-11')
            export(out, raw, filtered, stats, {'source':'SAMPLE_NOT_REAL'})
            self.assertTrue((out/'raw.csv').read_bytes().startswith(b'\xef\xbb\xbf'))
            wb = load_workbook(out/'comments.xlsx')
            self.assertEqual(wb['raw']['E2'].value, "'=ko")
            self.assertEqual(wb['raw']['E2'].data_type, 's')
            self.assertEqual(json.loads((out/'raw.json').read_text(encoding='utf-8'))[0]['text'], '=ko')
            wb.close()
            empty = Path(tmp)/'empty'
            raw, filtered, stats = process([], Matcher(['ko']), '2021-10-11','2026-10-11')
            export(empty, raw, filtered, stats, {})
            self.assertTrue((empty/'comments.xlsx').exists())

if __name__ == '__main__':
    unittest.main()
