"""Check that every tab, comp and board type fits 1920x1080 with no page scroll.
usage: py -3 -I measure.py [site dir, default: the folder above tools/]
Prints one line per page that does not fit and per script error or file that failed to load; exit 1 if any.
Uses headless Chrome on index.html?measure (see the ?measure block at the end of index.html).
"""
import functools, http.server, json, os, re, shutil, subprocess, sys, threading

W, H = 1920, 1080
CHROMES = ['google-chrome', 'chromium', 'chrome',
           r'C:\Program Files\Google\Chrome\Application\chrome.exe',
           r'C:\Program Files (x86)\Google\Chrome\Application\chrome.exe']


def chrome():
    for c in [os.environ.get('CHROME')] + CHROMES:
        if c and (shutil.which(c) or os.path.exists(c)):
            return shutil.which(c) or c
    sys.exit('measure: Chrome not found (set CHROME)')


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def run(url, w, h):
    out = subprocess.run([chrome(), '--headless=new', '--disable-gpu', '--no-sandbox', '--hide-scrollbars',
                          f'--window-size={w},{h}', '--virtual-time-budget=15000', '--dump-dom', url],
                         capture_output=True, text=True, encoding='utf-8', timeout=120).stdout
    m = re.search(r'<pre id="measure-result">(.*?)</pre>', out, re.S)
    if not m:
        sys.exit('measure: no result in the page (did index.html fail to load?)')
    return json.loads(m.group(1).replace('&quot;', '"').replace('&amp;', '&'))


def main():
    site = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=site))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        url = f'http://127.0.0.1:{srv.server_address[1]}/index.html?measure'
        res = run(url, W, H)
        if (res['w'], res['h']) != (W, H):  # the window size includes the browser frame: grow it by the difference
            res = run(url, 2 * W - res['w'], 2 * H - res['h'])
    finally:
        srv.shutdown()
    if (res['w'], res['h']) != (W, H):
        sys.exit(f"measure: viewport is {res['w']}x{res['h']}, not {W}x{H}")
    bad = [(name, h) for name, h in res['r'] if h != H]
    for name, h in bad:
        print(f'TOO WIDE {name}: {-h}px' if h < 0 else f'TOO TALL {name}: {h}px')
    for e in res['err']:
        print('PAGE ERROR', e)
    print(f'measured {len(res["r"])} pages, {len(bad)} do not fit, {len(res["err"])} errors')
    sys.exit(1 if bad or res['err'] or not res['r'] else 0)

if __name__ == '__main__':
    main()
