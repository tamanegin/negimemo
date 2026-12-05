"""Daily numbers-only update: fetch MetaTFT -> build data.js -> fetch missing icons -> check every page fits 1080.
usage: py -3 -I daily.py <work dir>
The comps themselves (tools/comps.json, META in make_data.py) are not changed: picking comps stays a manual job.
On any failure data.js and icons/ are left as they were. Exit 2 = MetaTFT re-clustered (pick the comps again by hand).
"""
import json, os, subprocess, sys, time, urllib.request

TOOLS = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(TOOLS)
ICON_URL = 'https://cdn.metatft.com/cdn-cgi/image/width=48,height=48,format=png/https://cdn.metatft.com/file/metatft/{}/{}.png'
HEADERS = {'User-Agent': 'negimemo-cheatsheet/1.0 (personal, about 20 requests a day)'}


def py(script, *args):
    return subprocess.run([sys.executable, '-I', os.path.join(TOOLS, script), *args]).returncode


def main():
    work = os.path.abspath(sys.argv[1])
    os.makedirs(work, exist_ok=True)
    ids = json.load(open(os.path.join(TOOLS, 'comps.json'), encoding='utf-8'))['ids']
    data_js = os.path.join(SITE, 'data.js')
    old = open(data_js, 'rb').read()
    new_icons = []

    def fail(msg):
        open(data_js, 'wb').write(old)
        for p in new_icons:
            os.remove(p)
        sys.exit(f'daily: {msg}; data.js and icons/ left unchanged')

    rc = py('fetch.py', work)
    if rc:
        sys.exit(rc)  # 2 = re-clustered; nothing has been touched yet
    if py('build_data.py', work, os.path.join(work, 'data_draft.json'), ','.join(ids)):
        fail('build_data.py failed')
    icons_txt = os.path.join(work, 'icons.txt')
    if py('make_data.py', work, data_js, icons_txt):
        fail('make_data.py failed')

    for line in open(icons_txt, encoding='utf-8').read().split('\n'):
        if not line:
            continue
        kind, name = line.split(' ', 1)
        path = os.path.join(SITE, 'icons', name.lower() + '.png')
        if os.path.exists(path):
            continue
        try:
            req = urllib.request.Request(ICON_URL.format(kind, name.lower()), headers=HEADERS)
            with urllib.request.urlopen(req, timeout=60) as r:
                body = r.read()
            if not body.startswith(b'\x89PNG'):
                raise ValueError('not a PNG')
            open(path, 'wb').write(body)
            new_icons.append(path)
            print('new icon', name)
        except Exception as e:  # the page hides a missing icon, so this is not fatal
            print(f'icon {kind}/{name} not fetched: {e}')
        time.sleep(1)

    if py('measure.py', SITE):
        fail('a page no longer fits 1920x1080')
    print('data.js', 'changed' if open(data_js, 'rb').read() != old else 'unchanged', '/ new icons', len(new_icons))


if __name__ == '__main__':
    main()
