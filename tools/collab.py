"""Measure where each Collab group of Set 19 lands best, and write tools/collab.json (read by make_data.py).
usage: py -3 -I tools/collab.py <base dir with mt/>      run by hand, once per patch (about 350 requests, 10 minutes)

Every game one of 40 preset groups of 5-6 champions gets the Collab trait (tools/collab_groups.json, from Mobalytics 2026-12-02;
checked 2026-12-12: 95% of the Collab boards in MetaTFT's data fit one of them).
Landing: a comp whose usual final board already holds 2+ champions of the group. For each, the final boards with the comp's main
unit and those champions are counted with Collab (3) active and in total. Two champions can belong to several groups, three
almost never do, so for a pair the boards are asked once per third champion of the group; that also shows which one to add.
Boards with 5-cost units only exist in games that went long, so compare the two rows ('delta'), not the places themselves.
Early: no public data on early boards with Collab; the page only shows how each champion does at Lv4-5 in general (from mt/det).
"""
import datetime, glob, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # -I drops the script folder from the path
import fetch, rules

TOOLS = os.path.dirname(os.path.abspath(__file__))
MIN_COMP_N, MAX_COMP_AVG = 2500, 4.85  # comps worth landing on (Emerald+, 3 days)
MIN_N = 100     # final boards with Collab active, below this the numbers are noise
MIN_EARLY = 500  # early boards with a unit


def total(units, collab):
    d = json.loads(fetch.get(f'{fetch.API}/tft-explorer-api/total?formatnoarray=true&compact=true&queue=1100&patch=current&days={fetch.DAYS}'
                             f'&rank={fetch.EMBLEM_RANK}&permit_filter_adjustment=false' + ''.join(f'&unit_unique={u}-1' for u in units)
                             + ('&trait=DA_Collab19_1' if collab else '')))
    p = d['data'][0]['placement_count'] if d['data'] else [0] * 8
    return p


def row(p):
    n = sum(p)
    return {'n': n, 'avg': round(sum((i + 1) * v for i, v in enumerate(p)) / n, 2), 'win': round(p[0] / n * 100, 1)}


def main():
    mt = os.path.join(sys.argv[1], 'mt')
    L = lambda f: json.load(open(os.path.join(mt, f), encoding='utf-8'))
    T = lambda f: json.load(open(os.path.join(TOOLS, f), encoding='utf-8'))
    groups, conf = T('collab_groups.json')['groups'], T('comps.json')
    units = {u['apiName'] for u in L('set19_ja.json')['units']}
    details = L('comps_data.json')['results']['data']['cluster_details']
    stats = {r['cluster']: rules.fstat(r) for r in L('comps_stats_emerald.json')['results'] if r['cluster']}
    unknown = {u for g in groups for u in g} - units
    if unknown:
        sys.exit(f'collab: unknown units {unknown}')

    early = {}
    for f in glob.glob(os.path.join(mt, 'det', '*.json')):
        opts = json.load(open(f, encoding='utf-8'))['results']['early_options']
        for o in opts.get('4', []) + opts.get('5', []):
            for u in {rules.norm_unit(u, units) for u in o['unit_list'].split('&')}:
                e = early.setdefault(u, [0, 0.0])
                e[0] += o['count']; e[1] += o['count'] * o['win']

    out = []
    for g in groups:
        land = []
        for k, c in details.items():
            s = stats.get(k)
            if not s or s['n'] < MIN_COMP_N or s['avg'] > MAX_COMP_AVG:
                continue
            board = [u for u in c['units_string'].split(', ') if u in units]
            has = [u for u in board if u in g]
            if len(has) < 2:
                continue
            carry = conf['carry'].get(k) or next((x for x in c['name_string'].split(', ') if x in units), None)
            ask = list(dict.fromkeys(([carry] if carry else []) + has))
            on, add = total(ask, True), []
            if sum(on) < MIN_N:
                continue
            if len(has) == 2:
                thirds = {u: total(ask + [u], True) for u in g if u not in has and u != carry}
                on = [sum(v) for v in zip(*thirds.values())]  # a board with both extra champions counts twice; rare
                add = sorted(({'id': u, **row(v)} for u, v in thirds.items() if sum(v) >= MIN_N), key=lambda x: -x['n'])
                if sum(on) < MIN_N:
                    continue
            so = total(ask + ['DA_Sona19'], True)  # Sona always has Collab: the same comp in games that got as far as unlocking her
            on, al = row(on), row(total(ask, False))
            delta = round(on['avg'] - al['avg'], 2)
            land.append({'id': k, 'carry': carry, 'has': has, 'add': add, 'board': board, 'on': on, 'all': al, 'delta': delta,
                         'est': round(s['avg'] + delta, 2), 'sona': row(so) if sum(so) >= MIN_N else None})  # est: the comp's usual place, moved by what Collab changes
        out.append({'units': g, 'land': sorted(land, key=lambda x: x['est'])})
        print(len(out), [(x['id'], x['on'], x['all'], x['est']) for x in out[-1]['land']], flush=True)
    al, so = total([], True), total(['DA_Sona19'], True)
    overall = {'all': row(al), 'sona': row(so), 'none': row([a - b for a, b in zip(al, so)])}
    json.dump({'date': datetime.date.today().isoformat(), 'patch': conf['patch'], 'overall': overall,
               'early': {u: {'n': n, 'win': round(w / n * 100)} for u, (n, w) in early.items() if n >= MIN_EARLY and u in units}, 'groups': out},
              open(os.path.join(TOOLS, 'collab.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
