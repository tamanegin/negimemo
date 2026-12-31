"""Download the MetaTFT dumps the sheet is built from into <base>/mt.
usage: py -3 -I fetch.py <base dir> [--keep-old]
  --keep-old  move an existing <base>/mt to <base>/mt_<its fetch time> instead of replacing it
Exit code 2 = MetaTFT re-clustered, dropped a comp of the sheet, or moved to a new patch (tools/comps.json): pick the comps again by hand.
"""
import json, os, shutil, sys, time, urllib.request, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # -I drops the script folder from the path
import rules

API = 'https://api-hc.metatft.com'
RANKS = {  # file name -> rank filter of comps_stats
    'comps_stats_emerald.json': 'EMERALD,DIAMOND,MASTER,GRANDMASTER,CHALLENGER',
    'comps_stats_gold.json': 'GOLD,PLATINUM,EMERALD,DIAMOND,MASTER,GRANDMASTER,CHALLENGER',
}
EMBLEM_RANK = 'PLATINUM,EMERALD,DIAMOND,MASTER,GRANDMASTER,CHALLENGER'  # one emblem in one comp is rare, so one rank lower than the stats
DAYS = 3  # same window as STAT_DAYS in make_data.py
HEADERS = {'User-Agent': 'negimemo-cheatsheet/1.0 (personal, about 130 requests a day)'}


def get(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=60) as r:
        body = r.read()
    json.loads(body)  # fail early on an error page
    time.sleep(1)  # be gentle with an unofficial API
    return body


def emblem_boards(carry, emblem):
    """Final boards (Platinum+, all players with this carry and this emblem), games summed per set of units, most played first."""
    d = json.loads(get(f'{API}/tft-explorer-api/exact_units_traits2?formatnoarray=true&compact=true&queue=1100&patch=current&days={DAYS}'
                       f'&rank={EMBLEM_RANK}&permit_filter_adjustment=false&unit_unique={carry}-1&item_unique={emblem}-1'))
    boards = {}
    for r in d['data']:
        units, _, traits = r['units_traits'].partition('|')
        n = sum(r['placement_count'])
        if not n: continue
        b = boards.setdefault('&'.join(sorted(units.split('&'))), {'n': 0, 'sum': 0, 'top': 0, 'traits': ''})
        b['n'] += n
        b['sum'] += sum((i + 1) * v for i, v in enumerate(r['placement_count']))
        if n > b['top']: b['top'], b['traits'] = n, traits  # the trait levels most games of this board had
    rows = [{'units': u.split('&'), 'traits': b['traits'].split('&'), 'n': b['n'], 'avg': round(b['sum'] / b['n'], 2)} for u, b in boards.items()]
    return sorted(rows, key=lambda r: -r['n'])[:60]


def special_items(carry, partner, items):
    """Emblems and artifacts in final boards with both units (Platinum+): item -> games, average place, 1st-place %."""
    d = json.loads(get(f'{API}/tft-explorer-api/items?formatnoarray=true&compact=true&queue=1100&patch=current&days={DAYS}'
                       f'&rank={EMBLEM_RANK}&permit_filter_adjustment=false&unit_unique={carry}-1' + (f'&unit_unique={partner}-1' if partner else '')))
    out = {}
    for r in d['data']:
        n, tags = sum(r['placement_count']), items.get(r['items'], {}).get('tags') or []
        if n and ('Emblem' in tags or 'Artifact' in tags):
            out[r['items']] = {'n': n, 'avg': round(sum((i + 1) * v for i, v in enumerate(r['placement_count'])) / n, 2),
                               'win': round(r['placement_count'][0] / n * 100, 1)}
    return out


def partner_of(carry, board, rivals):
    """The unit that tells this comp from the others with the same main unit. rivals: [(board, games)] of every other comp."""
    same = [(b, n) for b, n in rivals if carry in b]
    rest = [u for u in board if u != carry]
    # shared by the fewest games of those comps; then by the fewest games overall
    return min(rest, key=lambda u: (sum(n for b, n in same if u in b), sum(n for b, n in rivals if u in b)), default=None)


def main():
    base = sys.argv[1]
    keep_old = '--keep-old' in sys.argv[2:]
    conf = json.load(open(os.path.join(os.path.dirname(__file__), 'comps.json'), encoding='utf-8'))
    new = os.path.join(base, 'mt_new')
    shutil.rmtree(new, ignore_errors=True)
    os.makedirs(os.path.join(new, 'det'))

    def save(name, url):
        open(os.path.join(new, name), 'wb').write(get(url))

    save('comps_data.json', f'{API}/tft-comps-api/comps_data?queue=1100')
    for name, rank in RANKS.items():
        save(name, f'{API}/tft-comps-api/comps_stats?queue=1100&patch=current&days={DAYS}&rank={rank}&permit_filter_adjustment=false')
    shutil.copy(os.path.join(new, 'comps_stats_emerald.json'), os.path.join(new, 'comps_stats.json'))  # for analyze.py
    save('set19_ja.json', 'https://data.metatft.com/lookups/TFTSet19_latest_ja_jp.json')
    save('aug_tiers.json', f'{API}/tft-stat-api/augments_tiers')

    # stop before the per-comp downloads if MetaTFT renumbered its comps
    cd = json.load(open(os.path.join(new, 'comps_data.json'), encoding='utf-8'))['results']['data']
    em_dump = json.load(open(os.path.join(new, 'comps_stats_emerald.json'), encoding='utf-8'))
    em = {r['cluster'] for r in em_dump['results']}
    gold = {r['cluster'] for r in json.load(open(os.path.join(new, 'comps_stats_gold.json'), encoding='utf-8'))['results']}
    rp = em_dump.get('resolved_patch') or {}
    patch = f"{rp.get('patch', '?')}{rp.get('b_patch_version') or ''}"
    cluster = str(cd['cluster_id'])
    missing = [i for i in conf['ids'] if i not in cd['cluster_details'] or i not in em or i not in gold]
    if cluster != conf['cluster'] or missing or patch != conf['patch']:
        print(f'STOP: MetaTFT cluster {cluster} patch {patch} (sheet: {conf["cluster"]} {conf["patch"]}), comps missing: {missing}. Pick the comps again.')
        sys.exit(2)
    # MetaTFT's suggested augments per comp (matched from its guides, not statistics); optional, so a failure only drops them
    try:
        save('aug_comp.json', f'{API}/tft-comps-api/comp_augment_tiers?cluster_id={cluster}')
    except Exception as e:
        print('::warning::comp augment table not fetched:', e)
    auto = rules.load_pick(new, conf['ids'])[0]  # comps added automatically (tools/rules.py)
    for i in conf['ids'] + auto:
        save(f'det/{i}.json', f'{API}/tft-comps-api/comp_details?comp={i}&cluster_id={cluster}')
    was = rules.retired_names()
    carry_of = lambda i: conf['carry'].get(i) or (was[i][0] if i in was else None) or next((x for x in cd['cluster_details'][i]['name_string'].split(', ') if x in units), None)
    # boards of each comp when it has an emblem (the emblem rows' hover card); optional too
    try:
        lookup = json.load(open(os.path.join(new, 'set19_ja.json'), encoding='utf-8'))
        units, items = {u['apiName'] for u in lookup['units']}, {i['apiName']: i for i in lookup['items']}
        emblems = {}
        for i in conf['ids'] + auto:
            carry = carry_of(i)
            if not carry: continue
            det = json.load(open(os.path.join(new, 'det', f'{i}.json'), encoding='utf-8'))['results']
            emblems[i] = {x['itemNames']: emblem_boards(carry, x['itemNames']) for x in rules.used_items(det, items, 'Emblem')}
        json.dump(emblems, open(os.path.join(new, 'emblems.json'), 'w', encoding='utf-8'))
    except Exception as e:
        print('::warning::emblem boards not fetched:', e)

    # emblems and artifacts per comp with their 1st-place rate, also for the comps taken off the sheet (tools/retired.json); optional too
    try:
        games = {r['cluster']: r.get('count', 0) for r in em_dump['results']}
        boards = {i: {u for u in c['units_string'].split(', ') if u in units} for i, c in cd['cluster_details'].items()}
        pool = {i: (carry_of(i), boards[i]) for i in conf['ids'] + auto}
        for r in json.load(open(os.path.join(os.path.dirname(__file__), 'retired.json'), encoding='utf-8'))['comps']:
            c = r['comp']
            pool.setdefault(c['id'], (c['carry']['id'], {u['id'] for u in c['board']}))
        special = {}
        for i, (carry, board) in pool.items():
            if not carry: continue
            partner = partner_of(carry, board, [(b, games.get(k, 0)) for k, b in boards.items() if k != i.split('-')[0]] +
                                 ([(boards[i.split('-')[0]], games.get(i.split('-')[0], 0))] if '-' in i and i.split('-')[0] in boards else []))
            special[i] = {'units': [carry, partner], 'items': special_items(carry, partner, items)}
        json.dump(special, open(os.path.join(new, 'special.json'), 'w', encoding='utf-8'))
    except Exception as e:
        print('::warning::emblem / artifact win rates not fetched:', e)

    old = os.path.join(base, 'mt')
    if os.path.exists(old):
        if keep_old:
            ts = json.load(open(os.path.join(old, 'comps_stats_emerald.json'), encoding='utf-8'))['updated'] / 1000
            kept = name = os.path.join(base, 'mt_' + datetime.datetime.fromtimestamp(ts).strftime('%Y%m%d-%H%M'))
            n = 2
            while os.path.exists(kept):  # fetched again before MetaTFT updated: the same time, so the same name
                kept, n = f'{name}-{n}', n + 1
            os.rename(old, kept)
        else:
            shutil.rmtree(old)
    os.rename(new, old)
    print('fetched', len(conf['ids']), '+', len(auto), 'auto comps into', old)


if __name__ == '__main__':
    main()
