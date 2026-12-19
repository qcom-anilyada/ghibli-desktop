#!/usr/bin/env python3
"""Fetch every paper on https://huggingface.co/papers/trending -> ~/.cache/ghibli-cards/papers.json"""
import html, json, os, re, sys, time, urllib.request

URL = 'https://huggingface.co/papers/trending'
OUT = os.path.expanduser('~/.cache/ghibli-cards/papers.json')
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'


def main():
    req = urllib.request.Request(URL, headers={'User-Agent': UA, 'Accept-Language': 'en'})
    page = urllib.request.urlopen(req, timeout=40).read().decode('utf-8', 'replace')
    m = re.search(r'data-target="DailyPapers"\s+data-props="([^"]*)"', page)
    if not m:
        m = re.search(r'data-props="([^"]*)"\s+data-target="DailyPapers"', page)
    if not m:
        sys.exit('DailyPapers block not found')
    props = json.loads(html.unescape(m.group(1)))
    items = []
    for e in props.get('dailyPapers') or []:
        p = e.get('paper') or {}
        pid = str(p.get('id') or '')
        if not re.fullmatch(r'[\w.\-]+', pid):
            continue
        org = (p.get('organization') or {}).get('fullname') or (e.get('organization') or {}).get('fullname') or ''
        items.append({
            'title': ' '.join(str(p.get('title') or e.get('title') or '').split()),
            'url': 'https://huggingface.co/papers/' + pid,
            'upvotes': int(p.get('upvotes') or 0),
            'published': p.get('publishedAt') or e.get('publishedAt') or '',
            'org': org,
            'comments': int(e.get('numComments') or 0),
            'stars': int(p.get('githubStars') or 0),
        })
    if not items:
        sys.exit('no papers parsed')
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    tmp = OUT + '.tmp'
    with open(tmp, 'w') as f:
        json.dump({'fetched': time.time(), 'items': items}, f)
    os.replace(tmp, OUT)
    print(len(items), 'papers')


if __name__ == '__main__':
    main()
