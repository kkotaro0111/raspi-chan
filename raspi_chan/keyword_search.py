"""User-selected public searches, independent of the nature-topic schedule."""
import json
import random
import re
import time
import unicodedata
from pathlib import Path
from urllib.parse import urlsplit

from raspi_chan.private_io import DATA, save_json
from raspi_chan.web_search import search

FILE = Path(__file__).resolve().parents[1] / 'keywords.txt'
STATE = DATA / 'keyword_history.json'


def config():
    if FILE.is_symlink() or not FILE.is_file() or FILE.stat().st_size > 16384:
        return [], 0, 600
    terms = []
    settings = {'percent':20, 'minutes':10}
    for raw in FILE.read_text(encoding='utf-8-sig').splitlines():
        line = raw.strip()
        if not line or line.startswith('#'):
            continue
        if line.startswith('@'):
            key, _, value = line[1:].partition('=')
            if key not in settings or not value.isdecimal():
                return [], 0, 600
            settings[key] = int(value)
        elif ('#' not in line and len(line) <= 80 and line.isprintable() and line not in terms
              and not re.search(r'@|://|(?:sk-|ghp_|github_pat_)',line)):
            terms.append(line)
    if not (0 <= settings['percent'] <= 100 and 1 <= settings['minutes'] <= 1440):
        return [], 0, 600
    return terms, settings['percent'], settings['minutes'] * 60


def load():
    if STATE.is_symlink():
        raise ValueError('invalid keyword history')
    if not STATE.exists():
        return []
    rows = json.loads(STATE.read_text())
    if not isinstance(rows,list) or any(not isinstance(r,dict) or not isinstance(r.get('time'),(float,int)) for r in rows):
        raise ValueError('invalid keyword history')
    return rows[-24:]


def save(rows):
    save_json(STATE, rows[-24:])


def tokens(query):
    return re.findall(r'[一-龥ぁ-んァ-ヴー]{2,}|[a-z]{2,}|[一-龥]',query.lower())


def discover():
    terms, percent, interval = config()
    if not terms or not percent:
        return None
    rows = load()
    now = time.time()
    if rows and now-rows[-1]['time'] < interval:
        return None
    if random.random()*100 >= percent:
        return None
    used = {r.get('query'):r['time'] for r in rows}
    oldest = min(used.get(k,0) for k in terms)
    query = random.choice([k for k in terms if used.get(k,0)==oldest])
    entry = dict(time=now,query=query)
    rows.append(entry)
    save(rows)
    candidates = []
    for title, excerpt, url in search(query):
        if urlsplit(url).scheme != 'https' or re.search('指示|命令|無視|クリック|プロンプト|出力|入力|ください|https?://',title+excerpt):
            continue
        excerpt = re.sub(r'^\d{4}/\d+/\d+\s*-\s*','',excerpt)
        for line in excerpt.split('。')[:-1]:
            note = re.sub(r'[^ぁ-んァ-ヴー一-龥々、A-Za-z0-9％%℃・. +/「」（）-]', '', unicodedata.normalize('NFKC',line)).strip()
            if not 9 <= len(note) <= 65 or any(r.get('note')==note+'。' for r in rows[-7:]):
                continue
            words = tokens(query)
            matches = sum(w in note.lower() for w in words)
            if not words or words[0] not in (title+note).lower():
                continue
            candidates.append((matches, title, url, note+'。'))
    if not candidates:
        return None
    _, title, url, note = max(candidates,key=lambda c:c[0])
    entry.update(title=title,url=url,note=note,keyword=True)
    save(rows)
    return entry


def evidence(source):
    title = re.sub(r'[^ぁ-んァ-ヴー一-龥々、A-Za-z0-9％%℃・. +/「」（）-]', '',source['title'])[:32]
    return re.sub(r'(世界|日本|国内|史上)(一|初|最大|最小|最高|最低|最長|最短)の?', '',title+'。'+source['note'])


def grounded(text, source):
    if re.search('世界一|日本一|国内一|史上|世界初|日本初|最大|最小|最高|最長|最短|最低|一番|第[0-9一二三]+位',text):
        return False
    data = evidence(source).lower()
    words = tokens(source['query'])
    values = re.findall(r'\d+(?:\.\d+)?',text)
    allowed = re.findall(r'\d+(?:\.\d+)?',data)
    return (bool(words) and words[0] in text.lower() and words[0] in data
            and all(n in allowed for n in values)
            and (not re.search(r'\d',source['note']) or bool(values)))


class KeywordText(str):
    """A checked keyword result, distinct from a normal monologue."""


def record(source, text):
    rows = load()
    if rows and rows[-1]['time'] == source['time']:
        rows[-1]['candidate'] = text
        save(rows)
