"""Conservative, auditable exclusions; confidence labels are predictions, not gold labels."""
import re

HIGH = 'Khớp có độ tin cậy cao'
CONTEXT = 'Cần xác minh ngữ cảnh'
SUSPECT = 'Có dấu hiệu khớp nhầm'
PENDING = 'Chưa được con người xác minh'

def exclusion(text, match):
    start, end = match.span()
    token = match.group().casefold()
    patterns = [
        ('ARTIST_NAME', r'(?<!\w)m\s*[-–—]\s*tp(?!\w)'),
        ('SPELLED_LETTERS', r'(?<!\w)[a-z](?:\s*\+\s*[a-z]){2,}(?!\w)'),
        ('DOTTED_COMPOUND', r'(?<!\w)(?:m\.(?:ng|n)|a\.c)(?!\w)'),
    ]
    for reason, pattern in patterns:
        for span in re.finditer(pattern, text):
            if span.start() <= start and end <= span.end():
                return reason
    if token == 'v' and re.search(r'[:;]\s*$', text[:start]):
        return 'EMOTICON'
    # Only conventional numeric units. Other digit + token cases remain reviewable.
    if token in {'k', 'm', 'h'} and re.search(r'\d(?:[.,]\d+)*\s*$', text[:start]):
        return 'NUMERIC_UNIT'
    return None

def confidence(token, entry):
    # Single characters, ambiguous/unknown mappings and English loans need context.
    if len(token) == 1 or not isinstance(entry, str) or token in {'ok', 'ad', 'ib'}:
        return CONTEXT
    return HIGH

def assess(matcher, text, meanings):
    return [{'token':m.group(), 'start':m.start(), 'end':m.end(),
             'excluded_reason':exclusion(normalized, m),
             'confidence':SUSPECT if exclusion(normalized, m) else confidence(m.group(), meanings.get(m.group()))}
            for normalized in [matcher.normalize(text)] for m in matcher.pattern.finditer(normalized)]
