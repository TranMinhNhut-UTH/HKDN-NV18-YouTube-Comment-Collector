import time
import json
import requests

class APIError(Exception):
    def __init__(self, reason, status=None):
        self.reason, self.status = reason, status
        super().__init__(f'YouTube API: {reason}' + (f' (HTTP {status})' if status else ''))

class YouTubeClient:
    def __init__(self, key, max_requests=None, max_quota=None, before_request=None):
        self.key, self.max_requests = key, max_requests
        self.requests = 0
        self.session = requests.Session()
        self.max_quota, self.before_request = max_quota, before_request
        self.quota = 0
        self.request_counts = {}
        self.quota_by_endpoint = {}

    def get(self, resource, **params):
        for attempt in range(4):
            if self.max_requests is not None and self.requests >= self.max_requests:
                raise APIError('requestLimitReached')
            cost = 100 if resource == 'search' else 1
            if self.max_quota is not None and self.quota + cost > self.max_quota:
                raise APIError('quotaBudgetReached')
            self.requests += 1
            self.quota += cost
            self.request_counts[resource] = self.request_counts.get(resource, 0) + 1
            self.quota_by_endpoint[resource] = self.quota_by_endpoint.get(resource, 0) + cost
            if self.before_request:
                self.before_request(resource, cost)
            try:
                response = self.session.get(f'https://www.googleapis.com/youtube/v3/{resource}', params={**params, 'key': self.key}, timeout=(10, 60))
            except requests.RequestException:
                if attempt == 3:
                    raise APIError('networkError') from None
                time.sleep(2 ** attempt)
                continue
            try:
                payload = response.json()
            except ValueError:
                payload = {}
            if response.ok:
                return payload
            errors = payload.get('error', {}).get('errors', [])
            reason = errors[0].get('reason', 'httpError') if errors else 'httpError'
            if (response.status_code == 429 or response.status_code >= 500) and attempt < 3:
                time.sleep(2 ** attempt)
                continue
            raise APIError(reason, response.status_code)
        raise APIError('retryExhausted')

def normalize(comment, video, thread=None):
    s = comment.get('snippet', {})
    cid = comment.get('id', '')
    vid = video['video_id']
    return {'comment_id': cid, 'video_id': vid, 'parent_id': s.get('parentId'), 'is_reply': bool(s.get('parentId')),
            'text': s.get('textOriginal', s.get('textDisplay', '')), 'text_display': s.get('textDisplay'),
            'author': s.get('authorDisplayName'), 'author_channel_id': s.get('authorChannelId', {}).get('value'),
            'author_channel_url': s.get('authorChannelUrl'), 'author_profile_image_url': s.get('authorProfileImageUrl'),
            'published_at': s.get('publishedAt'), 'updated_at': s.get('updatedAt'), 'like_count': s.get('likeCount'),
            'total_reply_count': thread.get('totalReplyCount') if thread else None,
            'can_reply': thread.get('canReply') if thread else None, 'is_public': thread.get('isPublic') if thread else None,
            'viewer_rating': s.get('viewerRating'), 'can_rate': s.get('canRate'),
            'comment_kind': comment.get('kind'), 'comment_etag': comment.get('etag'),
            'api_comment_json': json.dumps(comment, ensure_ascii=False),
            'comment_url': f'https://www.youtube.com/watch?v={vid}&lc={cid}', **video}

def collect(client, ids, rows, errors, max_comments=None):
    seen = {r['comment_id'] for r in rows}
    def add(comment, video, thread=None):
        if comment.get('id') and comment['id'] not in seen:
            rows.append(normalize(comment, video, thread))
            seen.add(comment['id'])
    def full():
        return max_comments is not None and len(rows) >= max_comments
    for vid in ids:
        if full():
            break
        try:
            items = client.get('videos', part='snippet,contentDetails,statistics,status', id=vid).get('items', [])
            if not items:
                errors.append({'video_id': vid, 'reason': 'videoNotFoundOrUnavailable'})
                continue
            v = items[0]
            sn = v.get('snippet', {})
            video = {'video_id': vid, 'video_title': sn.get('title'), 'channel_id': sn.get('channelId'),
                     'channel_title': sn.get('channelTitle'), 'video_published_at': sn.get('publishedAt'),
                     'api_video_json': json.dumps(v, ensure_ascii=False)}
            token = None
            while True:
                params = dict(part='snippet', videoId=vid, maxResults=100, order='time', textFormat='plainText')
                if token:
                    params['pageToken'] = token
                page = client.get('commentThreads', **params)
                for thread in page.get('items', []):
                    ts = thread.get('snippet', {})
                    top = ts.get('topLevelComment', {})
                    add(top, video, ts)
                    if full():
                        return
                    if ts.get('totalReplyCount', 0) and top.get('id'):
                        reply_token = None
                        while True:
                            rp = dict(part='snippet', parentId=top['id'], maxResults=100, textFormat='plainText')
                            if reply_token:
                                rp['pageToken'] = reply_token
                            reply_page = client.get('comments', **rp)
                            for reply in reply_page.get('items', []):
                                add(reply, video)
                                if full():
                                    return
                            reply_token = reply_page.get('nextPageToken')
                            if not reply_token:
                                break
                token = page.get('nextPageToken')
                if not token:
                    break
        except APIError as exc:
            errors.append({'video_id': vid, 'reason': exc.reason, 'status': exc.status})
            if exc.reason in {'quotaExceeded', 'dailyLimitExceeded', 'keyInvalid', 'accessNotConfigured', 'requestLimitReached', 'networkError'} or exc.status == 401:
                break
