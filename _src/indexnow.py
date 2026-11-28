#!/usr/bin/env python3
"""Ping IndexNow (Bing, Yandex, Naver, Seznam...) with changed pages.

Usage:
  python3 _src/indexnow.py --changed BASE_SHA HEAD_SHA   # pages changed between two commits
  python3 _src/indexnow.py --all                         # every URL in sitemap.xml
"""
import json, re, subprocess, sys, time, urllib.request, urllib.error

HOST = 'www.legalmarketingfirm.net'
SITE = 'https://' + HOST
KEY = '7e488071d8193e8d07e4f3c4f3430444'

def all_urls():
    return re.findall(r'<loc>([^<]+)</loc>', open('sitemap.xml').read())

def changed_urls(base, head):
    out = subprocess.run(['git', 'diff', '--name-only', base, head], capture_output=True, text=True, check=True).stdout.split()
    if any(f.startswith('assets/') for f in out):
        pass  # CSS/JS changes don't need re-crawling on their own
    urls = []
    for f in out:
        if f == 'index.html': urls.append(SITE + '/')
        elif f.endswith('/index.html') and not f.startswith(('_src/', '.github/')): urls.append(SITE + '/' + f[:-len('index.html')])
    live = set(all_urls())
    return [u for u in urls if u in live]   # skip redirects/removed pages

def main():
    if sys.argv[1:2] == ['--all']: urls = all_urls()
    elif sys.argv[1:2] == ['--changed'] and len(sys.argv) == 4: urls = changed_urls(sys.argv[2], sys.argv[3])
    else: sys.exit(__doc__)
    if not urls:
        print('No page URLs changed; nothing to submit.'); return
    for i in range(0, len(urls), 10000):
        body = json.dumps({'host': HOST, 'key': KEY, 'keyLocation': f'{SITE}/{KEY}.txt', 'urlList': urls[i:i + 10000]}).encode()
        req = urllib.request.Request('https://api.indexnow.org/indexnow', data=body, headers={'Content-Type': 'application/json; charset=utf-8'})
        for attempt in range(6):
            try:
                with urllib.request.urlopen(req, timeout=30) as r:
                    print('IndexNow', r.status, f'{len(urls[i:i+10000])} URLs'); break
            except urllib.error.HTTPError as e:
                msg = e.read().decode()[:300]
                # First use: IndexNow verifies the key file asynchronously. Wait and retry.
                if e.code == 403 and 'SiteVerificationNotCompleted' in msg and attempt < 5:
                    print('Key verification pending; retrying in 60s…'); time.sleep(60); continue
                print('IndexNow error', e.code, msg); sys.exit(1)
    for u in urls[:20]: print(' ', u)

if __name__ == '__main__':
    main()
