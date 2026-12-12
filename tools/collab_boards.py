"""Build the Collab landing comps (Sona + 2 champions of the game's group) and write tools/collab_comps.json (read by make_data.py).
usage: py -3 -I tools/collab_boards.py <base dir>      after collab_fetch.py (about 200 requests, 6 minutes)

Final boards with Sona are sorted into MetaTFT's comps by the units they share. For each group the comps with the best average place
are kept, and the board shown is a real one: the most typical board of that comp with 2+ champions of the group.
'mid' is what those players had at 8 units while waiting for Sona: 3 champions of the group, Collab active. It comes from games
that ended there, so its results are not shown.
"""
import collections, datetime, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # -I drops the script folder from the path
import collab_fetch, fetch

TOOLS = os.path.dirname(os.path.abspath(__file__))
SONA = 'DA_Sona19'
MATCH = 0.6     # share of a comp's units a board must hold to count as that comp
MIN_N = 50      # games of one comp in one group
PULL = 50       # a comp with few games is pulled toward the average of all Sona boards by this many games
KEEP = 3


def stat(rows):
    p = [sum(x) for x in zip(*rows)]
    n = sum(p)
    return {'n': n, 'avg': round(sum((i + 1) * v for i, v in enumerate(p)) / n, 2), 'win': round(p[0] / n * 100, 1)}


def best_builds(rows, k=1):
    """The most played 3-item builds without a doubtful sample; rows of unit_builds."""
    out = []
    for r in rows:
        items = [x for x in (r['unit_builds'] or '').split('&')[-1].split('|') if x]
        if len(items) == 3 and not any('Emblem' in i or 'Artifact' in i for i in items):
            out.append({'items': items, **stat([r['placement_count']])})
    return sorted(out, key=lambda x: -x['n'])[:k]


def main():
    base = sys.argv[1]
    L = lambda f: json.load(open(os.path.join(base, 'mt', f), encoding='utf-8'))
    T = lambda f: json.load(open(os.path.join(TOOLS, f), encoding='utf-8'))
    raw = json.load(open(os.path.join(base, 'collab_raw.json'), encoding='utf-8'))
    groups, conf, look = T('collab_groups.json')['groups'], T('comps.json'), L('set19_ja.json')
    units = {u['apiName']: u for u in look['units']}
    data = L('comps_data.json')['results']['data']
    comps = {k: {u for u in c['units_string'].split(', ') if u in units} for k, c in data['cluster_details'].items()
             if 'HeroAugment' not in c['name_string']}  # those need their augment

    sets, traits = collections.defaultdict(list), collections.defaultdict(collections.Counter)
    seen = set()
    for rows in raw['sona'].values():
        for key, p in rows:
            if key in seen or not sum(p):
                continue
            seen.add(key)
            us, _, tr = key.partition('|')
            b = frozenset(us.split('&'))
            sets[b].append(p)
            traits[b][tr] += sum(p)
    share = lambda k, b: len(comps[k] & b) / len(comps[k])
    kind = {}
    for b in sets:
        k = max(comps, key=lambda k: (share(k, b), k))
        kind[b] = k if share(k, b) >= MATCH else None
    mean = stat([p for ps in sets.values() for p in ps])['avg']

    details, builds = {}, {}

    def holders(k, board):  # the units that carry 3 items in this comp, main unit first
        if k not in details:
            path = os.path.join(base, 'mt', 'det', f'{k}.json')
            details[k] = (json.load(open(path, encoding='utf-8')) if os.path.exists(path) else
                          json.loads(fetch.get(f"{fetch.API}/tft-comps-api/comp_details?comp={k}&cluster_id={data['cluster_id']}")))['results']
        three = {s['unit']: sum(x['count'] for x in s['num_items'] if x['num_items'] >= 3) for s in details[k]['unit_stats']}
        carry = conf['carry'].get(k)
        order = sorted((u for u in board if three.get(u)), key=lambda u: (u != carry, -three[u]))[:3]
        out = []
        for u in order:
            if (k, u) not in builds:
                near = max((x for x in comps[k] if x != u), key=lambda x: three.get(x, 0))
                builds[k, u] = best_builds(collab_fetch.ask(f'unit_builds/{u}', SONA, u, near))
            if builds[k, u]:
                out.append({'unit': u, **builds[k, u][0]})
        return out

    out = []
    for g in groups:
        gs, by = set(g), collections.defaultdict(list)
        for b in sets:
            if kind[b] and len(b & gs) >= 2:
                by[kind[b]].append(b)
        cand = []
        for k, bs in by.items():
            s = stat([p for b in bs for p in sets[b]])
            if s['n'] >= MIN_N:
                cand.append((round((s['avg'] * s['n'] + mean * PULL) / (s['n'] + PULL), 3), k, s, bs))
        land = []
        for _, k, s, bs in sorted(cand, key=lambda x: x[0])[:KEEP]:
            n = {b: sum(map(sum, sets[b])) for b in bs}
            use = collections.Counter()
            for b in bs:
                for u in b:
                    use[u] += n[b]
            ten = [b for b in bs if len(b) == 10] or bs
            board = max(ten, key=lambda b: (sum(use[u] for u in b) / len(b), n[b], sorted(b)))
            has = [u for u in g if u in board]
            rows = collab_fetch.ask('exact_units_traits2', *dict.fromkeys(has[:2]))
            mids = collections.Counter()
            for r in rows:
                b = frozenset(r['units_traits'].split('|')[0].split('&'))
                if len(b) == 8 and SONA not in b and len(b & gs) >= 3:
                    mids[b] += sum(r['placement_count'])
            # closest to the final board, then the most played
            mid = max(mids, key=lambda b: (len(b & board), mids[b], sorted(b)), default=None)
            land.append({'id': k, **s, 'units': sorted(board, key=lambda u: (units[u]['cost'], u)), 'has': has,
                         'pairs': [[u, round(use[u] / s['n'] * 100)] for u in sorted(g, key=lambda u: -use[u])],
                         'traits': traits[board].most_common(1)[0][0].split('&'), 'holders': holders(k, board),
                         'mid': sorted(mid, key=lambda u: (units[u]['cost'], u)) if mid and len(mid & board) >= 5 else None})
        out.append(land)
        print(len(out), [(x['id'], x['n'], x['avg'], x['win'], [units[u]['name'] for u in x['units']], len(x['holders']), bool(x['mid'])) for x in land], flush=True)
    t = raw['total']
    json.dump({'date': datetime.date.today().isoformat(), 'patch': conf['patch'], 'mean': mean,
               'five': stat(t['five']), 'fiveSona': stat(t['five+sona']), 'groups': out},
              open(os.path.join(TOOLS, 'collab_comps.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
