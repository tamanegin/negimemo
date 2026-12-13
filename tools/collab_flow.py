"""Early boards, level timing and Sona's items for the Collab landing comps; write tools/collab_flow.json (read by make_data.py).
usage: py -3 -I tools/collab_flow.py <base dir>      after collab_boards.py (about 30 requests)

Early boards are those of the comp itself, in all games: MetaTFT has no early data limited to games with Collab active.
"""
import datetime, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # -I drops the script folder from the path
import collab_boards, collab_fetch, fetch, rules

TOOLS = collab_boards.TOOLS
MIN_SHARE = 0.02  # of the listed games at that level; fewer is noise


def early_boards(options, units):
    """{level: boards}, the same set of units merged (rows differ only by stars)."""
    out = {}
    for lv in ('4', '5', '6', '7'):
        boards = {}
        for o in options.get(lv) or []:
            # ids that are no unit (an augment's summon) do not take a slot on the board
            us = tuple(sorted({rules.norm_unit(u, units) for u in o['unit_list'].split('&')} & units.keys()))
            if len(us) == int(lv):
                b = boards.setdefault(us, [0, 0.0])
                b[0] += o['count']
                b[1] += (o['win'] or 0) * o['count']
        total = sum(n for n, _ in boards.values())
        out[lv] = [{'units': sorted(us, key=lambda u: (units[u]['cost'], u)), 'n': n, 'win': round(w / n * 100, 1)}
                   for us, (n, w) in sorted(boards.items(), key=lambda x: -x[1][0]) if n >= total * MIN_SHARE]
    return out


def roll_level(rerolls):
    """The level with the most rerolls per game, up to Lv8 (later rolls are the endgame)."""
    rr = {int(k): v for k, v in rerolls.items() if k.isdigit() and int(k) <= 8}
    most = max(v['matches'] for v in rr.values())
    return max((k for k in rr if rr[k]['matches'] >= most * 0.05), key=lambda k: rr[k]['rerolls'] / rr[k]['matches'])


def main():
    base = sys.argv[1]
    L = lambda f: json.load(open(os.path.join(base, 'mt', f), encoding='utf-8'))
    units = {u['apiName']: u for u in L('set19_ja.json')['units']}
    cluster = L('comps_data.json')['results']['data']['cluster_id']
    comps = json.load(open(os.path.join(TOOLS, 'collab_comps.json'), encoding='utf-8'))['groups']
    flow = {}
    for k in sorted({x['id'] for g in comps for x in g}):
        path = os.path.join(base, 'mt', 'det', f'{k}.json')
        d = (json.load(open(path, encoding='utf-8')) if os.path.exists(path) else
             json.loads(fetch.get(f'{fetch.API}/tft-comps-api/comp_details?comp={k}&cluster_id={cluster}')))['results']
        ten = next((x for x in d['final_levels'] if x['level'] == '10'), None)
        flow[k] = {'lv10': {'n': ten['count'], 'avg': round(ten['avg'], 2)} if ten else None,  # every game of the comp that ended at Lv10
                   'levels': [[x['level'], f"{x['stage']}-{x['round']}"] for x in d['levels'] if x['stage']],
                   'roll': roll_level(d['rerolls']), 'early': early_boards(d['early_options'], units)}
        print(k, flow[k]['levels'], flow[k]['roll'], {lv: len(b) for lv, b in flow[k]['early'].items()}, flush=True)
    sona = collab_boards.best_builds(collab_fetch.ask(f'unit_builds/{collab_boards.SONA}', collab_boards.SONA), 5)
    for s in sona:
        print(s)
    json.dump({'date': datetime.date.today().isoformat(), 'sona': sona, 'comps': flow},
              open(os.path.join(TOOLS, 'collab_flow.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
