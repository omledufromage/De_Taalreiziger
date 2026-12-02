"""Conservative Dutch exercise grading: do not award credit for typos."""
from taalreiziger.content_loader import load_content

CONTENT = load_content(__name__)

import re, unicodedata

def normalize(s):
    t=unicodedata.normalize(CONTENT.text('normalize_t_2'),str(s)).lower().strip()
    t=re.sub(CONTENT.text('normalize_t'),' ',t).strip()
    return t

def strip_article(s):
    return re.sub(CONTENT.text('strip_article_return'), '', normalize(s))

def distance(a,b):
    if abs(len(a)-len(b))>2:return 3
    prev=list(range(len(b)+1))
    for i,c in enumerate(a,1):
        row=[i]
        for j,d in enumerate(b,1):row.append(min(row[j-1]+1,prev[j]+1,prev[j-1]+(c!=d)))
        prev=row
    return prev[-1]

def grade(value,answers,allow_articles=False):
    n=normalize(value);a=[normalize(x) for x in answers if str(x).strip()]
    if not n:return 'empty'
    if n in a:return 'correct'
    if re.match(r'^(de|het) ',n) and any(re.match(r'^(de|het) ',x) and strip_article(n)==strip_article(x) for x in a):return 'wrong_article'
    if allow_articles and not re.match(r'^(de|het|een) ',n) and n in {strip_article(x) for x in a}:return 'correct'
    candidates=a+([strip_article(x) for x in a] if allow_articles and not re.match(r'^(de|het|een) ',n) else [])
    if any(distance(n,x)<=(1 if len(x)<7 else 2) for x in candidates):return 'typo'
    return 'incorrect'
