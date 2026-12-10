import json
import re
import unicodedata
from pathlib import Path
from collections import Counter
from datetime import datetime
from .core import Matcher, VIETNAM

ROOT = Path(__file__).resolve().parents[1]
REVIEW = 'Cần kiểm tra ngữ cảnh'

def load_meanings():
    return json.loads((ROOT / 'abbreviation_meanings.json').read_text(encoding='utf-8'))

def meaning(word, meanings):
    entry = meanings.get(word)
    if isinstance(entry, str):
        return entry, False
    if isinstance(entry, dict):
        candidates = ' / '.join(entry.get('candidates', []))
        return f'{REVIEW}: {candidates}' if candidates else REVIEW, True
    return f'{REVIEW}: chưa có nghĩa trong từ điển', True

def excel_date(value):
    try:
        dt = datetime.fromisoformat(value.replace('Z', '+00:00'))
        return dt.astimezone(VIETNAM).replace(tzinfo=None) if dt.tzinfo else value
    except (ValueError, TypeError, AttributeError):
        return value

def enrich(filtered, words, meanings):
    matcher = Matcher(words)
    table, details = [], []
    for index, row in enumerate(filtered, 1):
        text = row.get('text') or ''
        counts = Counter(matcher.find(text))
        labels = [f'{word} → {meaning(word, meanings)[0]}' for word in counts]
        unresolved = [word for word in counts if meaning(word, meanings)[1]]
        # Preserve casing of all original text outside replaced tokens.
        original = unicodedata.normalize('NFC', text)
        pattern = re.compile(matcher.pattern.pattern, re.IGNORECASE)
        from .quality import exclusion
        normalized = pattern.sub(lambda match: match.group(0) if exclusion(original.casefold(), match) or meaning(match.group(0).casefold(), meanings)[1] else meanings[match.group(0).casefold()], original)
        table.append({'STT':index, 'Từ viết tắt phát hiện': ', '.join(counts), 'Nghĩa đầy đủ dự kiến': '; '.join(labels),
                      'Nội dung bình luận gốc':text, 'Bình luận chuẩn hóa':normalized,
                      'Số từ viết tắt':sum(counts.values()), 'Ngày đăng':excel_date(row.get('published_at')),
                      'Tên tác giả':row.get('author'), 'Lượt thích':row.get('like_count'), 'URL bình luận':row.get('comment_url'),
                      'Trạng thái chuẩn hóa': 'Một phần; ' + REVIEW + ': ' + ', '.join(unresolved) if unresolved else 'Theo từ điển (nghĩa dự kiến)', **row})
        for word, count in counts.items():
            label, review = meaning(word, meanings)
            details.append({'Từ viết tắt':word, 'Nghĩa dự kiến':label, 'Nội dung bình luận gốc':text,
                            'Ngày đăng':excel_date(row.get('published_at')), 'URL nguồn':row.get('comment_url'),
                            'Số lần xuất hiện':count, 'Cần kiểm tra ngữ cảnh': 'Có' if review else 'Không', 'comment_id':row.get('comment_id')})
    return table, details

FILTERED_COLUMNS = ['STT', 'Từ viết tắt phát hiện', 'Nghĩa đầy đủ dự kiến', 'Nội dung bình luận gốc', 'Bình luận chuẩn hóa', 'Số từ viết tắt', 'Ngày đăng', 'Tên tác giả', 'Lượt thích', 'URL bình luận', 'Trạng thái chuẩn hóa']
DETAIL_COLUMNS = ['Từ viết tắt', 'Nghĩa dự kiến', 'Nội dung bình luận gốc', 'Ngày đăng', 'URL nguồn', 'Số lần xuất hiện', 'Cần kiểm tra ngữ cảnh', 'comment_id']
