"""TechPulse daily RSS -> original AI news briefs -> articles.json.
Requires OPENAI_API_KEY. Fail closed: no key or bad draft means no publishing.
"""
import datetime as dt
import email.utils
import hashlib
import json
import os
from pathlib import Path
import re
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
ARTICLES = ROOT / 'articles.json'
TODAY = dt.datetime.now(dt.timezone.utc)
FEEDS = [
    ('AI', 'https://techcrunch.com/category/artificial-intelligence/feed/'),
    ('Cybersecurity', 'https://www.bleepingcomputer.com/feed/'),
    ('Gadgets', 'https://www.theverge.com/rss/index.xml'),
    ('Software', 'https://arstechnica.com/feed/'),
    ('Gaming', 'https://www.gamespot.com/feeds/news/'),
    ('Business', 'https://techcrunch.com/feed/'),
]
HEADERS = {'User-Agent': 'TechPulseBot/1.0 (news digest; source links retained)'}

def get(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=18) as r:
        return r.read(1_500_000)

def tag(el):
    return el.tag.rsplit('}', 1)[-1]

def child_text(el, names):
    for node in el:
        if tag(node) in names and node.text:
            return node.text.strip()
    return ''

def entries(data, category):
    root = ET.fromstring(data)
    for item in root.iter():
        if tag(item) not in ('item', 'entry'):
            continue
        title = child_text(item, ('title',))
        link = child_text(item, ('link',))
        if not link:
            link = next((n.attrib.get('href', '') for n in item if tag(n) == 'link' and n.attrib.get('href')), '')
        raw_date = child_text(item, ('pubDate', 'published', 'updated'))
        try:
            published = email.utils.parsedate_to_datetime(raw_date)
        except (TypeError, ValueError):
            try:
                published = dt.datetime.fromisoformat(raw_date.replace('Z', '+00:00'))
            except ValueError:
                continue
        if published.tzinfo is None:
            published = published.replace(tzinfo=dt.timezone.utc)
        age = TODAY - published.astimezone(dt.timezone.utc)
        if not (dt.timedelta(0) <= age <= dt.timedelta(hours=48)):
            continue
        parsed = urllib.parse.urlparse(link)
        if not title or parsed.scheme != 'https' or not parsed.netloc:
            continue
        desc = child_text(item, ('description', 'summary'))
        desc = re.sub(r'<[^>]*>', ' ', desc)
        desc = re.sub(r'\s+', ' ', desc).strip()[:1200]
        if len(desc) < 70:
            continue
        yield {'category': category, 'title': title[:200], 'url': link, 'description': desc,
               'published': published.date().isoformat(), 'publisher': parsed.netloc.removeprefix('www.')}

def draft(item):
    key = os.environ['OPENAI_API_KEY']
    prompt = ('Write a concise, original technology news brief using ONLY the supplied RSS headline and excerpt. '
              'Do not infer facts, dates, figures, quotes, or outcomes beyond the excerpt. '
              'If there is insufficient factual detail, respond with {"skip":true}. '
              'No copied sentences. Avoid claiming independent verification. '
              'Return ONLY JSON: {"title":string,"summary":string,"body":[string,string,string]}. '
              'Each paragraph 35-75 words; include context and what remains unknown, not filler. '
              'No markdown, no invented details. Source: ' + json.dumps(item, ensure_ascii=False))
    payload = json.dumps({'model': os.getenv('OPENAI_MODEL', 'gpt-4.1-mini'),
                          'messages': [{'role': 'user', 'content': prompt}],
                          'response_format': {'type': 'json_object'}, 'temperature': 0.2}).encode()
    req = urllib.request.Request('https://api.openai.com/v1/chat/completions', data=payload,
        headers={'Authorization': 'Bearer ' + key, 'Content-Type': 'application/json'}, method='POST')
    with urllib.request.urlopen(req, timeout=75) as r:
        response = json.load(r)
    return json.loads(response['choices'][0]['message']['content'])

def valid(draft_data):
    if draft_data.get('skip'):
        return False
    return (isinstance(draft_data.get('title'), str) and 15 <= len(draft_data['title']) <= 160
            and isinstance(draft_data.get('summary'), str) and 55 <= len(draft_data['summary']) <= 350
            and isinstance(draft_data.get('body'), list) and len(draft_data['body']) == 3
            and all(isinstance(p, str) and 100 <= len(p) <= 700 for p in draft_data['body']))

def main():
    if not os.getenv('OPENAI_API_KEY'):
        raise SystemExit('OPENAI_API_KEY missing; refusing to publish')
    articles = json.loads(ARTICLES.read_text(encoding='utf-8'))
    known = {a.get('sourceUrl') for a in articles}
    candidates = []
    for category, url in FEEDS:
        try:
            candidates.extend(entries(get(url), category))
        except Exception as exc:
            print(f'Feed failed ({category}): {exc}')
    candidates.sort(key=lambda x: (x['published'], x['title']), reverse=True)
    selected = []
    seen = set()
    for item in candidates:
        normalized = item['url'].split('?')[0].rstrip('/')
        if item['url'] in known or normalized in seen:
            continue
        seen.add(normalized)
        if any(a['category'] == item['category'] for a in selected):
            continue
        selected.append(item)
        if len(selected) == 5:
            break
    created = []
    for item in selected:
        try:
            data = draft(item)
            if not valid(data):
                print('Skipped insufficient draft:', item['title'])
                continue
            slug = re.sub(r'[^a-z0-9]+', '-', data['title'].lower()).strip('-')[:65]
            slug += '-' + hashlib.sha256(item['url'].encode()).hexdigest()[:8]
            created.append({'slug': slug, 'title': data['title'], 'category': item['category'],
                            'date': TODAY.date().isoformat(), 'summary': data['summary'],
                            'body': data['body'], 'sourceName': item['publisher'],
                            'sourceUrl': item['url'], 'aiGenerated': True})
        except Exception as exc:
            print('Article generation failed:', item['title'], exc)
    if created:
        ARTICLES.write_text(json.dumps(created + articles[:495], ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f'Published {len(created)} article(s).')

if __name__ == '__main__':
    main()
