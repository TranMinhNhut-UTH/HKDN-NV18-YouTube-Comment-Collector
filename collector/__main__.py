import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from dotenv import load_dotenv
from .api import YouTubeClient, collect
from .core import Matcher, process, video_id
from .export import export

ROOT = Path(__file__).resolve().parents[1]

def inside(value):
    path = (ROOT / value).resolve()
    if not path.is_relative_to(ROOT):
        raise ValueError('Tất cả đường dẫn phải nằm trong thư mục dự án')
    return path

def main():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'):
            stream.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(description='NV18: thu thập bình luận công khai YouTube')
    parser.add_argument('videos', nargs='*', help='URL hoặc ID video')
    parser.add_argument('--videos-file', help='File UTF-8, một URL/ID mỗi dòng')
    parser.add_argument('--start', default='2021-10-11')
    parser.add_argument('--end', default='2026-10-11')
    parser.add_argument('--abbreviations', default='abbreviations.json')
    parser.add_argument('--max-comments', type=int)
    parser.add_argument('--max-requests', type=int)
    parser.add_argument('--sample', help='Fixture JSON; không gọi API')
    parser.add_argument('--output', help='Thư mục kết quả mới trong dự án')
    args = parser.parse_args()
    try:
        for n in [args.max_comments, args.max_requests]:
            if n is not None and n <= 0:
                raise ValueError('Giới hạn phải > 0')
        matcher = Matcher(json.loads(inside(args.abbreviations).read_text(encoding='utf-8-sig')))
        process([], matcher, args.start, args.end)
        values = args.videos[:]
        if args.videos_file:
            values += [line.strip() for line in inside(args.videos_file).read_text(encoding='utf-8-sig').splitlines() if line.strip() and not line.startswith('#')]
        ids = list(dict.fromkeys(video_id(v) for v in values))
        rows, errors = [], []
        client = None
        if args.sample:
            rows = json.loads(inside(args.sample).read_text(encoding='utf-8-sig'))
            if args.max_comments:
                rows = rows[:args.max_comments]
        else:
            if not ids:
                raise ValueError('Cần ít nhất một video hoặc --sample')
            load_dotenv(ROOT / '.env')
            key = os.getenv('YOUTUBE_API_KEY', '').strip()
            if not key:
                raise ValueError('Chưa có YOUTUBE_API_KEY trong .env; dùng --sample để kiểm thử')
            client = YouTubeClient(key, args.max_requests)
            collect(client, ids, rows, errors, args.max_comments)
        raw, filtered, stats = process(rows, matcher, args.start, args.end)
        out = inside(args.output) if args.output else ROOT / 'outputs' / (('sample_' if args.sample else 'live_') + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S_%fZ'))
        manifest = {'source': 'SAMPLE_NOT_REAL' if args.sample else 'YOUTUBE_DATA_API_V3', 'collected_at': datetime.now(timezone.utc).isoformat(),
                    'start': args.start, 'end': args.end, 'date_timezone': 'Asia/Ho_Chi_Minh (UTC+07)', 'video_ids': ids,
                    'api_requests': client.requests if client else 0, 'max_comments': args.max_comments, 'max_requests': args.max_requests,
                    'errors': errors, 'limited': bool(args.max_comments and len(raw) >= args.max_comments), 'abbreviations': matcher.words}
        export(out, raw, filtered, stats, manifest)
        print(f"Nguồn: {manifest['source']} | Tổng: {len(raw)} | Hợp lệ: {len(filtered)} | Kết quả: {out}")
        for error in errors:
            print(f"Lỗi: {error['video_id']}: {error['reason']}", file=sys.stderr)
        return 2 if errors else 0
    except (ValueError, OSError, TypeError, KeyError) as exc:
        print(f'Lỗi: {exc}', file=sys.stderr)
        return 1

if __name__ == '__main__':
    sys.exit(main())
