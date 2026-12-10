import re
import unicodedata
from datetime import date, datetime, time, timedelta, timezone
from urllib.parse import urlparse, parse_qs
from collections import Counter

VIETNAM = timezone(timedelta(hours=7))

def video_id(value):
    value = value.strip()
    if re.fullmatch(r'[\w-]{11}', value, re.ASCII):
        return value
    url = urlparse(value)
    host = (url.hostname or '').lower()
    if host == 'youtu.be':
        candidate = url.path.strip('/').split('/')[0]
    elif host in {'youtube.com', 'www.youtube.com', 'm.youtube.com', 'music.youtube.com'}:
        parts = url.path.strip('/').split('/')
        candidate = parse_qs(url.query).get('v', [''])[0] if url.path == '/watch' else (parts[1] if len(parts) == 2 and parts[0] in {'shorts', 'embed', 'live'} else '')
    else:
        candidate = ''
    if not re.fullmatch(r'[\w-]{11}', candidate, re.ASCII):
        raise ValueError(f'URL/ID video không hợp lệ: {value}')
    return candidate

class Matcher:
    def __init__(self, abbreviations):
        self.words = sorted({unicodedata.normalize('NFC', w.strip()).casefold() for w in abbreviations if isinstance(w, str) and w.strip()})
        if not self.words:
            raise ValueError('Danh sách viết tắt trống')
        self.pattern = re.compile(r'(?<!\w)(?:' + '|'.join(re.escape(w) for w in sorted(self.words, key=len, reverse=True)) + r')(?!\w)')

    def find(self, text):
        return [m.group() for m in self.accepted_matches(text)]

    def normalize(self, text):
        return unicodedata.normalize('NFC', text or '').casefold()

    def accepted_matches(self, text):
        from .quality import exclusion
        normalized = self.normalize(text)
        return [m for m in self.pattern.finditer(normalized) if not exclusion(normalized, m)]

def process(rows, matcher, start, end):
    start_dt = datetime.combine(date.fromisoformat(start), time.min, VIETNAM)
    end_dt = datetime.combine(date.fromisoformat(end) + timedelta(days=1), time.min, VIETNAM)
    if start_dt >= end_dt:
        raise ValueError('Ngày bắt đầu phải <= ngày kết thúc')
    unique = {r['comment_id']: r for r in rows if r.get('comment_id')}
    filtered, years, freq, docs = [], Counter(), Counter(), Counter()
    raw_years, range_years = Counter(), Counter()
    invalid_dates = 0
    in_range = 0
    for row in unique.values():
        try:
            published = datetime.fromisoformat(row.get('published_at', '').replace('Z', '+00:00'))
            if published.tzinfo is None:
                raise ValueError('Missing timezone')
        except (ValueError, TypeError, AttributeError):
            invalid_dates += 1
            continue
        year = str(published.astimezone(VIETNAM).year)
        raw_years[year] += 1
        if start_dt <= published < end_dt:
            range_years[year] += 1
            in_range += 1
            matches = matcher.find(row.get('text', ''))
            if matches:
                filtered.append({**row, 'matched_abbreviations': ', '.join(sorted(set(matches))), 'abbreviation_occurrences': len(matches)})
                years[str(published.astimezone(VIETNAM).year)] += 1
                freq.update(matches)
                docs.update(set(matches))
    stats = {'total_comments': len(unique), 'comments_in_date_range': in_range, 'valid_comments': len(filtered), 'invalid_dates': invalid_dates,
             'duplicates_removed': len(rows) - len(unique), 'by_year': {str(y): years[str(y)] for y in range(start_dt.year, end_dt.year + 1)},
             'abbreviation_frequency': dict(freq.most_common()), 'abbreviation_comment_count': dict(docs.most_common())}
    stats['raw_by_year'] = dict(sorted(raw_years.items()))
    stats['in_range_by_year'] = {str(y): range_years[str(y)] for y in range(start_dt.year, date.fromisoformat(end).year + 1)}
    stats['valid_ratio'] = len(filtered) / len(unique) if unique else 0
    return list(unique.values()), filtered, stats
