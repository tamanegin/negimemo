"""Check data.js and index.html for mistakes that would not make a page too tall (measure.py checks that).
usage: py -3 -I check.py [site dir, default: the folder above tools/]
Prints one line per problem; exit 1 if any, 0 if none. No network.
"""
import json, os, re, sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
STAT_KEYS = {'avg', 'win', 'top4', 'n', 'pick', 'share', 'overallAvg'}  # numbers the page calls toFixed()/toLocaleString() on


def main():
    site = sys.argv[1] if len(sys.argv) > 1 else os.path.join(TOOLS, '..')
    bad = []
    js = open(os.path.join(site, 'data.js'), encoding='utf-8').read().strip()
    if not (js.startswith('window.TFT=') and js.endswith(';')):
        sys.exit('check: data.js is not "window.TFT=...;"')
    d = json.loads(js[len('window.TFT='):-1])
    html = open(os.path.join(site, 'index.html'), encoding='utf-8').read()
    conf = json.load(open(os.path.join(TOOLS, 'comps.json'), encoding='utf-8'))

    # the sheet's comps, in the order of comps.json
    if [c['id'] for c in d['comps']] != conf['ids']:
        bad.append('data.js comps are not the ids of tools/comps.json in the same order')
    if d['meta']['patch'] != conf['patch']:
        bad.append(f"meta.patch {d['meta']['patch']} != comps.json patch {conf['patch']}")

    # hand-written comps (and the ones taken off the sheet, still opened as pages): everything a comp page shows is there
    for c in d['comps'] + d.get('retired', []):
        for k in ('board', 'builds', 'levels', 'earlySteps', 'plan', 'quit'):
            if not c.get(k) and not (k == 'earlySteps' and c.get('earlyNote')):
                bad.append(f"{c['id']}: {k} is empty")
        for f in [c] + c['forms']:
            if not all(isinstance(p, list) and len(p) == 2 and all(isinstance(x, str) and x for x in p) for p in f['plan']):
                bad.append(f"{c['id']}: plan is not a list of [stage, text]")

    # a reroll comp's tag and its gold level must name the same level; only a warning, since the stats move daily
    for c in d['comps']:
        if c['style'].startswith('reroll') and c['style'][-1] != str(c['rollLevel']):
            print(f"::warning::{c['id']}: tag says {c['styleLabel']}, players roll most at Lv{c['rollLevel']}")
    if not any(d['special'].values()):
        print('::warning::no emblem / artifact win rates in data.js (fetch.py special.json)')
    # make_data.py drops Collab comps whose ids MetaTFT renumbered, which leaves the tab without landing comps
    if not any(g['comps'] for g in d['collab']['groups']):
        print('::warning::the Collab tab has no landing comps: rerun tools/collab.py, collab_fetch.py, collab_boards.py and collab_flow.py')

    # stats the page formats must be numbers (a null blanks every tab after it)
    def walk(x, path):
        if isinstance(x, dict):
            for k, v in x.items():
                if k in STAT_KEYS and not (isinstance(v, (int, float)) and not isinstance(v, bool)):
                    bad.append(f'{path}.{k} is {v!r}, not a number')
                walk(v, f'{path}.{k}')
        elif isinstance(x, list):
            for i, v in enumerate(x):
                walk(v, f'{path}[{i}]')
    walk({k: d.get(k, []) for k in ('comps', 'autoComps', 'offmeta', 'retired')}, 'TFT')

    # every icon the page asks for exists (a missing one is hidden, so nobody would notice)
    ids = set(re.findall(r'"id": "((?:DA|TFT)_[A-Za-z0-9_]+)"', js)) | set(d['units']) | set(d['traits'])
    ids |= set(re.findall(r"'((?:DA|TFT)_[A-Za-z0-9_]+)'", html))
    for i in sorted(ids):
        if not os.path.exists(os.path.join(site, 'icons', i.lower() + '.png')):
            bad.append(f'icon missing: icons/{i.lower()}.png')

    # units shown on boards have hover-card data
    for u in set(re.findall(r'"id": "([A-Za-z0-9_]+)", "name": "[^"]*", "cost": [1-9]', js)):
        if u not in d['units']:
            bad.append(f'unit {u} has no hover-card data (TFT.units)')

    # comp ids written by hand in index.html still exist
    known = {c['id'] for c in d['comps']}
    for i in sorted(set(re.findall(r"'(4\d{5})'", html)) - known):
        bad.append(f'index.html names comp {i}, which is not on the sheet')
    # ...and the other way: a comp added in a re-pick must be put in the AD or AP list of the item augments (flow tab)
    lists = dict(re.findall(r"\b(ad|ap):\[([^\]]*)\]", re.search(r"const LEAN=\{.*", html)[0] if 'const LEAN={' in html else ''))
    if set(lists) != {'ad', 'ap'}:
        bad.append('index.html: the AD / AP comp lists of the item augments were not found')
    else:
        listed = re.findall(r"'(4\d{5})'", lists['ad'] + lists['ap'])
        for i in sorted(known - set(listed)):
            bad.append(f'index.html: comp {i} is in neither the AD nor the AP list of the item augments')
        for i in sorted({x for x in listed if listed.count(x) > 1}):
            bad.append(f'index.html: comp {i} is in the AD / AP lists twice')

    for b in bad:
        print('CHECK', b)
    print(f'check: {len(bad)} problems')
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
