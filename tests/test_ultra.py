import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
import requests
from collector.api import APIError
from collector.batch import new_state, add_source, run_queue
from collector.ultra import UltraClient, read_videos, bulk_metadata, main
from tests.test_batch import comment

class UltraTests(unittest.TestCase):
    def state(self):
        state = new_state('2021-10-11','2026-10-11',['ko'])
        state.update({'mode':'ultra-low','cache_responses':True,'response_cache':[],'quota_by_endpoint':{}})
        add_source(state,'abcdefghijk',{'method':'csv'})
        return state

    def test_csv_bom_dedup_and_bad_row(self):
        with tempfile.TemporaryDirectory(dir='tests') as tmp:
            path = Path(tmp)/'videos.csv'
            path.write_text('video_url\nhttps://youtu.be/abcdefghijk\nabcdefghijk\n',encoding='utf-8-sig')
            self.assertEqual(read_videos(path),['abcdefghijk'])
            path.write_text('video_id\ninvalid\n',encoding='utf-8')
            with self.assertRaises(ValueError):
                read_videos(path)

    def test_bulk_cache_no_repeat_metadata(self):
        state = self.state()
        add_source(state,'lmnopqrstuv',{'method':'csv'})
        client = Mock()
        client.get.return_value = {'items':[{'id':v,'snippet':{}} for v in state['sources']]}
        with tempfile.TemporaryDirectory(dir='tests') as tmp:
            path = Path(tmp)/'checkpoint.json'
            bulk_metadata(state,client,path,set(state['sources']))
            resumed = json.loads(path.read_text(encoding='utf-8'))
            bulk_metadata(resumed,client,path,set(resumed['sources']))
            self.assertEqual(client.get.call_count,1)
            self.assertEqual(len(resumed['response_cache']),1)
            self.assertTrue(all(t['resource']=='commentThreads' for t in resumed['tasks']))

    def test_no_replies_page_size_resume_cache(self):
        state = self.state()
        client = Mock()
        client.get.side_effect = [{'items':[{'snippet':{}}]},
            {'items':[{'snippet':{'topLevelComment':comment('a'),'totalReplyCount':1}}, {'snippet':{'topLevelComment':comment('b')}}], 'nextPageToken':'next'}]
        with tempfile.TemporaryDirectory(dir='tests') as tmp:
            path = Path(tmp)/'checkpoint.json'
            run_queue(state,client,path,1,200,5,include_replies=False,page_size=100)
            self.assertEqual(client.get.call_args.kwargs['maxResults'],1)
            self.assertEqual(state['sources']['abcdefghijk']['nextPageToken'],'next')
            resumed = json.loads(path.read_text(encoding='utf-8'))
            run_queue(resumed,client,path,2,200,5,include_replies=False,page_size=100)
            self.assertEqual(client.get.call_count,2)
            self.assertEqual(len(resumed['rows']),2)
            self.assertFalse(any(c.args[0]=='comments' for c in client.get.call_args_list))
            self.assertEqual(len(resumed['response_cache']),2)
            # Enabling replies consumes the deferred task rather than reloading parent pages.
            client.get.side_effect = [{'items':[comment('reply','a')]}]
            run_queue(resumed,client,path,3,200,5,include_replies=True,page_size=100)
            self.assertEqual(client.get.call_args.args[0],'comments')
            self.assertEqual(resumed['rows'][-1]['comment_id'],'reply')

    def test_hard_guard_ten_requests_and_search_block(self):
        client = UltraClient('TEST',max_requests=10,max_quota=10)
        response = Mock(ok=True)
        response.json.return_value = {'items':[]}
        with patch.object(client.session,'get',return_value=response) as get:
            for _ in range(10):
                client.get('commentThreads')
            with self.assertRaises(APIError):
                client.get('videos')
            with self.assertRaises(APIError):
                client.get('search')
            self.assertEqual(get.call_count,10)
        self.assertEqual(client.request_counts,{'commentThreads':10})
        self.assertEqual(client.quota_by_endpoint,{'commentThreads':10})

    def test_retry_cannot_exceed_quota(self):
        client = UltraClient('TEST',max_requests=10,max_quota=2)
        with patch.object(client.session,'get',side_effect=requests.ConnectionError('secret URL')) as get, patch('collector.api.time.sleep'):
            with self.assertRaises(APIError) as exc:
                client.get('videos')
            self.assertEqual(exc.exception.reason,'quotaBudgetReached')
            self.assertEqual(get.call_count,2)
        self.assertEqual(client.quota,2)

    def test_dry_run_no_key_network_or_write(self):
        with tempfile.TemporaryDirectory(dir='tests') as tmp:
            path = Path(tmp)/'checkpoint.json'
            output = io.StringIO()
            with patch('collector.ultra.UltraClient',side_effect=AssertionError('network forbidden')), patch('collector.ultra.dotenv_values',side_effect=AssertionError('key forbidden')), patch('collector.ultra.save',side_effect=AssertionError('write forbidden')), contextlib.redirect_stdout(output):
                self.assertEqual(main(['--dry-run','--checkpoint',str(path)]),0)
            report = json.loads(output.getvalue())
            self.assertEqual(report['api_requests'],0)
            self.assertFalse(report['search_allowed'])
            self.assertFalse(path.exists())

    def test_export_only_offline(self):
        with tempfile.TemporaryDirectory(dir='tests') as tmp:
            path = Path(tmp)/'checkpoint.json'
            state = self.state()
            path.write_text(json.dumps(state),encoding='utf-8')
            with patch('collector.ultra.UltraClient',side_effect=AssertionError('network forbidden')), patch('collector.ultra.dotenv_values',side_effect=AssertionError('key forbidden')), contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(main(['--export-only','--checkpoint',str(path)]),0)
            self.assertEqual(len(list(Path(tmp).glob('export_*/comments.xlsx'))),1)

    def test_over_limit_rejected_before_client(self):
        for flag, value in [('--max-requests','11'),('--max-quota','11'),('--max-videos','6'),('--max-comments','201')]:
            with patch('collector.ultra.UltraClient',side_effect=AssertionError('network forbidden')), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(main([flag,value]),1)
