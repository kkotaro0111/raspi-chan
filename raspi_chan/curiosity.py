"""Choose public search terms locally. Never send conversation or model output."""
import json
from raspi_chan.private_io import DATA, save_json
import random
import re
import sys
import time
from urllib.parse import urlsplit

from raspi_chan.web_search import search
from raspi_chan import keyword_search

STATE = DATA / 'curiosity.json'
INTERVAL = 30 * 60
# Public subjects and related interests. Only the keys can become search terms.
INTERESTS = {
    '風鈴': ('風', '音', '揺'),
    '虹': ('光', '雨', '色'),
    '木漏れ日': ('葉', '光', '影'),
    '雪の結晶': ('雪', '冷', '冬'),
    '星': ('空', '光', '夜'),
    '雨粒': ('水', '音', '雨'),
    'シャボン玉': ('色', '丸', '風'),
    'ホタル': ('光', '夜', '虫'),
    'どんぐり': ('木', '葉', '芽'),
    'つらら': ('氷', '寒', '水'),
    '花びら': ('花', '色', '咲'),
    '波': ('海', '風', '音'),
}


def choose(history, recent, scores=None):
    options = [key for key in INTERESTS if key not in recent[-6:]]
    def score(key):
        return sum(any(word in text for word in INTERESTS[key])
                   for text in history[-8:]) + (scores or {}).get(key,0) + random.random()
    return max(options, key=score)


def load():
    try:
        data = json.loads(STATE.read_text())
        if (isinstance(data,list) and all(isinstance(x,dict)
                and isinstance(x.get('time'),(int,float))
                and x.get('subject') in INTERESTS for x in data)):
            return data[-24:]
    except (OSError, ValueError, TypeError):
        pass
    return []


def save(rows):
    save_json(STATE, rows[-24:])


def excerpt(snippet, subject=""):
    snippet = re.sub(r'^\d{4}/\d+/\d+\s*-\s*', '', snippet)
    sentences = snippet.split('。')[:-1]
    for sentence in sorted(sentences, key=lambda s: subject not in s):
        cleaned = re.sub(r'[^ぁ-んァ-ヴー一-龥々、0-9０-９]', '', sentence)
        if 12 <= len(cleaned) <= 50:
            return cleaned + '。'
    return ''


def discover(history, scores=None, interval=INTERVAL):
    rows = load()
    now = time.time()
    if rows and now - rows[-1]['time'] < interval:
        last = rows[-1]
        if (last.get('note') and not last.get('candidate') and not last.get('retried')
                and 0 <= now-last['time'] < 600):
            last['retried'] = True
            save(rows)
            return last
        return None
    key = choose(history,[x['subject'] for x in rows],scores)
    query = key + ' 仕組み'
    entry = dict(time=int(now),subject=key,query=query)
    rows.append(entry)
    save(rows)  # Limit failed attempts and restarts as well.
    print('search',flush=True)
    known = {x.get('url') for x in rows}
    for title, snippet, url in search(query):
        if key not in title + snippet or url in known or urlsplit(url).scheme != 'https':
            continue
        if re.search('指示|命令|無視|クリック|プロンプト|出力|入力|ください|https?://',snippet):
            continue
        # Treat search text as data only. Do not open the returned URLs.
        note = excerpt(snippet, key)
        if len(note) < 12:
            continue
        entry.update(title=title,url=url,note=note)
        save(rows)
        return entry
    return None


def next_thought(history, model, budget, stop, online, plan=None, interval=INTERVAL):
    from raspi_chan.mind import create
    start = time.monotonic()
    source = None
    if online and not stop.is_set():
        try:
            source = keyword_search.discover()
            if source is None:
                source = discover(history, (plan or {}).get("scores"), interval)
        except Exception as exc:
            print('search unavailable:',type(exc).__name__,file=sys.stderr)
    remaining = budget-(time.monotonic()-start)
    text = create(history,model,remaining,stop,source,plan=plan)
    if source and source.get('keyword'):
        if text:
            try:
                keyword_search.record(source, text)
            except (OSError, ValueError):
                print('keyword log unavailable', file=sys.stderr)
            return keyword_search.KeywordText(text)
        return ''
    if source and text:
        source['candidate'] = text
        rows = load()
        if rows and rows[-1]['time'] == source['time']:
            try:
                save(rows[:-1]+[source])
            except OSError:
                print('source log unavailable',file=sys.stderr)
    return text
