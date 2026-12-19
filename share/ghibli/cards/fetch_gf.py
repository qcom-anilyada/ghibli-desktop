#!/usr/bin/env python3
"""Fetch Google Finance news (India or US tab) with headless Chrome over --remote-debugging-pipe.

usage: fetch_gf.py in|us     -> ~/.cache/ghibli-cards/finance-<in|us>.json
Standard library only. Uses its own Chrome profile, never the user's.
"""
import json, os, re, select, shutil, signal, subprocess, sys, time
import urllib.parse
from datetime import datetime, timedelta

CACHE = os.path.expanduser('~/.cache/ghibli-cards')
PROFILE = os.path.join(CACHE, 'chrome-profile')
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'
DEADLINE = time.time() + 110

EXTRACT_JS = r'''(() => {
  const out = [];
  const abs = a => a && a.href && /^https?:/.test(a.href) ? a.href : '';
  document.querySelectorAll('.AEDtGf').forEach(b => {
    const a = b.querySelector('a.tOrIed');
    out.push({title: a ? a.textContent : '', url: abs(a),
              source: (b.querySelector('.SaRbqe') || {}).textContent || '',
              rel: (b.querySelector('.J5218') || {}).textContent || ''});
  });
  document.querySelectorAll('.LIT7If').forEach(b => {
    const a = b.querySelector('a[href]');
    out.push({title: (b.querySelector('.TQWIEd') || a || {}).textContent || '', url: abs(a),
              source: (b.querySelector('.WrUjhf') || {}).textContent || '',
              rel: (b.querySelector('.JQ8Czd') || {}).textContent || ''});
  });
  document.querySelectorAll('.JaNLYd a[href]').forEach(a => {
    const t = a.querySelector('.pGmFU');
    if (t) out.push({title: t.textContent, url: abs(a), source: 'Market summary', rel: ''});
  });
  return JSON.stringify(out);
})()'''

COUNT_JS = "document.querySelectorAll('.AEDtGf, .LIT7If').length"
MORE_JS = r'''(() => { let n = 0;
  document.querySelectorAll('button, [role=button]').forEach(b => {
    if ((b.textContent || '').trim() === 'Show more' && b.offsetParent !== null) { b.click(); n++; } });
  return n; })()'''


class CDP:
    def __init__(self, url_region):
        to_chrome_r, self.w = os.pipe()
        self.r, from_chrome_w = os.pipe()

        def child():  # chrome reads fd 3, writes fd 4; dup via spare fds so dup2 never no-ops
            a, b = os.dup(to_chrome_r), os.dup(from_chrome_w)
            os.dup2(a, 3)
            os.dup2(b, 4)
            os.close(a)
            os.close(b)

        self.proc = subprocess.Popen(
            ['google-chrome', '--headless=new', '--disable-gpu', '--no-first-run',
             '--no-default-browser-check', '--disable-extensions', '--mute-audio',
             '--remote-debugging-pipe', '--user-data-dir=' + PROFILE,
             '--user-agent=' + UA, '--window-size=1280,2400', '--lang=en-US', 'about:blank'],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            preexec_fn=child, close_fds=False, start_new_session=True)
        os.close(to_chrome_r)
        os.close(from_chrome_w)
        self.buf = b''
        self.n = 0
        self.session = None

    def send(self, method, params=None, session=True):
        self.n += 1
        msg = {'id': self.n, 'method': method, 'params': params or {}}
        if session and self.session:
            msg['sessionId'] = self.session
        os.write(self.w, json.dumps(msg).encode() + b'\0')
        while True:
            m = self._read()
            if m.get('id') == self.n:
                if 'error' in m:
                    raise RuntimeError(f"{method}: {m['error']}")
                return m.get('result', {})

    def _read(self):
        while b'\0' not in self.buf:
            left = DEADLINE - time.time()
            if left <= 0:
                raise TimeoutError('chrome timeout')
            if not select.select([self.r], [], [], left)[0]:
                raise TimeoutError('chrome timeout')
            chunk = os.read(self.r, 1 << 20)
            if not chunk:
                raise RuntimeError('chrome exited')
            self.buf += chunk
        raw, self.buf = self.buf.split(b'\0', 1)
        return json.loads(raw)

    def eval(self, expr):
        r = self.send('Runtime.evaluate', {'expression': expr, 'returnByValue': True})
        return r.get('result', {}).get('value')

    def close(self):
        try:
            self.send('Browser.close', session=False)
        except Exception:
            pass
        try:
            self.proc.wait(5)
        except Exception:
            try:
                os.killpg(self.proc.pid, signal.SIGKILL)
            except Exception:
                pass
            self.proc.wait()


MONTHS = {m: i for i, m in enumerate('jan feb mar apr may jun jul aug sep oct nov dec'.split(), 1)}


def to_ts(rel, now):
    """'18 min. ago' / '2 hours ago' / '1 day ago' / 'Dec 17' / 'Yesterday' -> epoch seconds or None"""
    s = rel.strip().lower()
    m = re.match(r'(\d+)\s*(sec|second|min|minute|hr|hour|day|week|wk|month|mo)', s)
    if m:
        n, u = int(m.group(1)), m.group(2)
        sec = {'sec': 1, 'second': 1, 'min': 60, 'minute': 60, 'hr': 3600, 'hour': 3600,
               'day': 86400, 'week': 604800, 'wk': 604800, 'month': 2592000, 'mo': 2592000}[u]
        return (now - timedelta(seconds=n * sec)).timestamp()
    if s.startswith('just now') or s.startswith('now'):
        return now.timestamp()
    if s.startswith('yesterday'):
        return (now - timedelta(days=1)).timestamp()
    m = re.match(r'([a-z]{3})[a-z]*\.?\s+(\d{1,2})(?:,\s*(\d{4}))?', s)
    if m and m.group(1) in MONTHS:
        y = int(m.group(3) or now.year)
        try:
            d = datetime(y, MONTHS[m.group(1)], int(m.group(2)), 12)
        except ValueError:
            return None
        if d > now + timedelta(days=1):
            d = d.replace(year=y - 1)
        return d.timestamp()
    return None


class Blocked(Exception):
    pass


def from_finance(region):
    """Scrape the Google Finance page. Raises Blocked on Google's /sorry CAPTCHA page."""
    os.makedirs(PROFILE, exist_ok=True)
    c = CDP(region)
    try:
        tid = c.send('Target.createTarget', {'url': 'about:blank'})['targetId']
        c.session = c.send('Target.attachToTarget', {'targetId': tid, 'flatten': True}, session=False)['sessionId']
        c.send('Page.navigate', {'url': f'https://www.google.com/finance/?hl=en&gl={region}'})
        t0 = time.time()
        while (c.eval(COUNT_JS) or 0) == 0:          # wait out the "Verifying…" step
            if '/sorry/' in (c.eval('location.href') or ''):
                raise Blocked('google /sorry captcha')
            if time.time() - t0 > 45:
                raise TimeoutError('news never appeared')
            time.sleep(1.5)
        time.sleep(2)
        last, same = c.eval(COUNT_JS), 0
        for _ in range(15):                            # expand every "Show more"
            if not c.eval(MORE_JS):
                break
            time.sleep(2.5)
            n = c.eval(COUNT_JS)
            same = same + 1 if n == last else 0
            if same >= 2:
                break
            last = n
        raw = json.loads(c.eval(EXTRACT_JS) or '[]')
    finally:
        c.close()
    now = datetime.now()
    for it in raw:
        it['ts'] = to_ts(it.get('rel') or '', now) if it.get('rel') else None
    return raw


# Market-specific terms only: a bare "stock market" pulls the same global/Wall Street stories into both
_Q = {
    'in': 'sensex OR nifty OR "dalal street" OR "indian stocks" OR BSE OR NSE when:1d',
    'us': '"wall street" OR "dow jones" OR "s&p 500" OR "nasdaq composite" OR "us stocks" OR "stock futures" when:1d',
}
_LOC = {'in': ('en-IN', 'IN'), 'us': ('en-US', 'US')}
RSS = {r: 'https://news.google.com/rss/search?' + urllib.parse.urlencode(
    {'q': q, 'hl': _LOC[r][0], 'gl': _LOC[r][1], 'ceid': _LOC[r][1] + ':en'}) for r, q in _Q.items()}


def from_news_rss(region):
    """Fallback: Google News market feed for the same region (same publishers, exact publish times)."""
    import urllib.request
    import xml.etree.ElementTree as ET
    from email.utils import parsedate_to_datetime
    req = urllib.request.Request(RSS[region], headers={'User-Agent': UA})
    root = ET.fromstring(urllib.request.urlopen(req, timeout=40).read())
    out = []
    for i in root.iter('item'):
        src = i.findtext('source') or ''
        title = i.findtext('title') or ''
        if src and title.endswith(' - ' + src):
            title = title[:-len(src) - 3]
        try:
            ts = parsedate_to_datetime(i.findtext('pubDate')).timestamp()
        except Exception:
            ts = None
        out.append({'title': title, 'url': i.findtext('link') or '', 'source': src, 'rel': '', 'ts': ts})
    out.sort(key=lambda x: -(x['ts'] or 0))
    return out


BACKOFF = 6 * 3600   # after a CAPTCHA, leave the Finance page alone for 6 h


def main():
    region = (sys.argv[1:] or [''])[0]
    if region not in ('in', 'us'):
        sys.exit('usage: fetch_gf.py in|us')
    os.makedirs(CACHE, exist_ok=True)
    flag = os.path.join(CACHE, 'finance-blocked')
    raw, via = None, 'finance'
    try:
        blocked_recent = time.time() - os.path.getmtime(flag) < BACKOFF
    except OSError:
        blocked_recent = False
    # the Finance page needs headless Chrome; without it go straight to the Google News feed
    if not blocked_recent and shutil.which('google-chrome'):
        try:
            raw = from_finance(region)
        except Blocked as e:
            open(flag, 'w').close()
            print(e, '- using Google News feed', file=sys.stderr)
        except Exception as e:
            print('finance page failed:', e, '- using Google News feed', file=sys.stderr)
    if not raw:
        raw, via = from_news_rss(region), 'news'

    seen, items = set(), []
    for it in raw:
        url = (it.get('url') or '').strip()
        title = ' '.join((it.get('title') or '').split())
        key = re.sub(r'[^a-z0-9]', '', title.lower())     # same story syndicated by several outlets
        if re.search(r'\b(NSE|BSE|NASDAQ|NYSE|AMEX):[A-Z0-9]|^News by .* on TradingView,', title):  # auto-generated ticker data, not news
            continue
        if not url.startswith(('https://', 'http://')) or not title or url in seen or key in seen:
            continue
        seen.update((url, key))
        items.append({'title': title, 'url': url, 'source': ' '.join((it.get('source') or '').split()),
                      'rel': ' '.join((it.get('rel') or '').split()), 'ts': it.get('ts')})
    if not items:
        sys.exit('no news parsed')
    out = os.path.join(CACHE, f'finance-{region}.json')
    with open(out + '.tmp', 'w') as f:
        json.dump({'fetched': time.time(), 'via': via, 'items': items}, f)
    os.replace(out + '.tmp', out)
    print(len(items), 'news items', region, 'via', via)


if __name__ == '__main__':
    main()
