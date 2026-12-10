import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock
from collector.batch import new_state, add_source, run_queue, save, discover, summary
from collector.core import Matcher, process
from collector.api import YouTubeClient, APIError

def comment(cid, parent=None):
    return {'id':cid,'snippet':{'textOriginal':'ko','publishedAt':'2022-01-01T00:00:00Z',**({'parentId':parent} if parent else {})}}

class BatchTests(unittest.TestCase):
    def test_search_pagination_and_resume_token(self):
        state = new_state('2021-10-11','2026-10-11',['ko'])
        client = Mock()
        client.get.side_effect = [{'items':[{'id':{'videoId':'abcdefghijk'}}], 'nextPageToken':'second'},
                                  {'items':[{'id':{'videoId':'lmnopqrstuv'}}]}]
        with tempfile.TemporaryDirectory(dir='tests') as tmp:
            path = Path(tmp)/'checkpoint.json'
            discover(state,client,['nhạc'],2,1,path)
            resumed = json.loads(path.read_text(encoding='utf-8'))
            discover(resumed,client,['nhạc'],2,1,path)
            self.assertEqual(client.get.call_args.kwargs['pageToken'],'second')
            self.assertEqual(len(resumed['sources']),2)

    def test_checkpoint_resume_cached_rows_no_repeat(self):
        state = new_state('2021-10-11','2026-10-11',['ko'])
        add_source(state,'abcdefghijk',{'method':'manual'})
        add_source(state,'abcdefghijk',{'method':'manual'})
        client = Mock()
        client.get.side_effect = [{'items':[{'snippet':{'title':'fixture'}}]},
                                  {'items':[{'snippet':{'topLevelComment':comment('a'),'totalReplyCount':1}}, {'snippet':{'topLevelComment':comment('b')}}]},
                                  {'items':[comment('a'),comment('r','a')]}]
        with tempfile.TemporaryDirectory(dir='tests') as tmp:
            path = Path(tmp)/'checkpoint.json'
            run_queue(state,client,path,1,100,3)
            self.assertEqual(client.get.call_count,2)
            resumed = json.loads(path.read_text(encoding='utf-8'))
            run_queue(resumed,client,path,10,100,3)
            self.assertEqual(client.get.call_count,3)
            self.assertEqual([r['comment_id'] for r in resumed['rows']],['a','b','r'])
            self.assertEqual(resumed['sources']['abcdefghijk']['status'],'complete')
            raw,filtered,stats = process(resumed['rows'],Matcher(['ko']),resumed['start'],resumed['end'])
            self.assertEqual(stats['in_range_by_year']['2022'],3)
            self.assertEqual(stats['valid_ratio'],1)
            self.assertEqual(summary(resumed,raw,filtered)[0]['raw_comments'],3)

    def test_budget_counts_retries_before_network(self):
        client = YouTubeClient('SECRET',max_quota=100)
        response = Mock(ok=True)
        response.json.return_value = {'items':[]}
        with unittest.mock.patch.object(client.session,'get',return_value=response):
            client.get('search')
            with self.assertRaises(APIError) as ctx:
                client.get('videos')
        self.assertEqual(ctx.exception.reason,'quotaBudgetReached')
        self.assertEqual(client.quota,100)
        self.assertEqual(client.request_counts,{'search':1})

    def test_search_cached_and_missing_year_priority(self):
        state = new_state('2021-10-11','2026-10-11',['ko'])
        state['rows'] = [{'comment_id':'old','video_id':'x','text':'ko','published_at':'2021-11-01T00:00:00Z'}]
        client = Mock()
        client.get.return_value = {'items':[{'id':{'videoId':'abcdefghijk'}}]}
        with tempfile.TemporaryDirectory(dir='tests') as tmp:
            path = Path(tmp)/'checkpoint.json'
            discover(state,client,['nhạc Việt'],1,1,path)
            self.assertEqual(client.get.call_args.kwargs['publishedAfter'],'2022-01-01T00:00:00Z')
            discover(state,client,['nhạc Việt'],1,1,path)
            self.assertEqual(client.get.call_count,1)

    def test_quota_stop_keeps_request_for_resume(self):
        state = new_state('2021-10-11','2026-10-11',['ko'])
        add_source(state,'abcdefghijk',{'method':'manual'})
        client = Mock()
        client.get.side_effect = APIError('quotaBudgetReached')
        with tempfile.TemporaryDirectory(dir='tests') as tmp:
            path = Path(tmp)/'checkpoint.json'
            run_queue(state,client,path,300,100,3)
            self.assertEqual(len(state['tasks']),1)
            self.assertEqual(state['errors'][0]['reason'],'quotaBudgetReached')
            self.assertEqual(json.loads(path.read_text(encoding='utf-8'))['tasks'],state['tasks'])
