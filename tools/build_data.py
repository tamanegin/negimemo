"""Build cheat-sheet data (data.json) from MetaTFT API dumps.
usage: py -3 -I build_data.py <scratchpad> <out.json> [--verbose]
Comps = the hand-written ones (tools/comps.json) + the automatic ones (tools/rules.py).
"""
from itertools import combinations
import json, os, sys, ast
from collections import Counter
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # -I drops the script folder from the path
import rules
base, out = sys.argv[1], sys.argv[2]
VERBOSE = '--verbose' in sys.argv[3:]
hand = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'comps.json'), encoding='utf-8'))['ids']
ids = hand + rules.load_pick(base + '/mt', hand)[0]
L = lambda p: json.load(open(base + '/mt/' + p, encoding='utf-8'))
cd = L('comps_data.json')['results']['data']['cluster_details']
# main stats band (Emerald+ since 2026-12-05); gold+ is kept for small comps
main_ = {r['cluster']: r for r in L('comps_stats_emerald.json')['results']}
gold = {r['cluster']: r for r in L('comps_stats_gold.json')['results']}
ja = L('set19_ja.json')
U = {u['apiName']: u for u in ja['units']}
T = {t['apiName']: t for t in ja['traits']}
I = {i['apiName']: i for i in ja['items']}

def norm(a):
    # MetaTFT sometimes reports the same unit under another id (DA_18_<Name>, DA_<Name>18, Seraphine forms)
    if a.startswith('DA_18_Gnar'): return 'DA_Gnar19'  # mega/small Gnar forms
    if a.startswith('DA_18_') and 'DA_' + a[6:] + '19' in U: return 'DA_' + a[6:] + '19'
    if a.endswith('18') and a[:-2] + '19' in U: return a[:-2] + '19'
    if a.startswith('DA_Seraphine'): return 'DA_Seraphine19_Indie'
    return a

def merged(options, key):
    # merge options that are the same set of units (they differ only by stars/traits)
    out = {}
    for o in options:
        us = tuple(sorted({norm(u) for u in o[key].split('&')}))
        m = out.setdefault(us, {'units': list(us), 'count': 0, 'w': 0.0, 'ww': 0.0, 'level': o.get('level')})
        m['count'] += o['count']; m['w'] += o['avg'] * o['count']; m['ww'] += (o.get('win') or 0) * o['count']
    for m in out.values(): m['avg'] = m['w'] / m['count']; m['win'] = m['ww'] / m['count']
    return sorted(out.values(), key=lambda m: -m['count'])

STRONG_MIN_SHARE = 0.005  # of the games at that level; fewer is noise
STRONG_TOP = 12

BOARD_MIN_SHARE = 0.0015  # about 200 games on 3 days of data

def strong_boards(u, lv):
    """The boards with unit u that win the most rounds at Lv4 and 5 (2 each). Lv3 has no public data, so it is a guess:
    the 3 units (cost 1-2, what a Lv3 shop gives) whose Lv4 boards win the most."""
    def top(pool, total, k):
        # rank by win rate minus one standard error, so a small sample does not win by luck
        ok = [(w / n, n, b) for b, (n, w) in pool.items() if n >= total * BOARD_MIN_SHARE]
        ok.sort(key=lambda x: -(x[0] - (x[0] * (1 - x[0]) / x[1]) ** 0.5))
        return [{'units': sorted(b, key=lambda a: (U[a]['cost'], a)), 'win': round(p * 100), 'n': n} for p, n, b in ok[:k]]
    out = {}
    for l in ('4', '5'):
        out[l] = top({b: v for b, v in lv[l]['boards'].items() if u in b and len(b) == int(l) and all(x in U for x in b)}, lv[l]['n'], 2)
    trios = {}
    for b, (n, w) in lv['4']['boards'].items():
        if u not in b or len(b) != 4: continue
        for t in combinations([x for x in b if x in U and U[x]['cost'] <= 2], 3):
            if u in t:
                r = trios.setdefault(t, [0, 0.0]); r[0] += n; r[1] += w
    out['3'] = [{'units': r['units']} for r in top(trios, lv['4']['n'], 1)]
    return out

def early_strong(ids):
    """Units whose boards win the most rounds at Lv4-5 (about stage 2 to 3-2), whether or not they stay to the end.
    'win' in early_options is MetaTFT's round win rate. Each comp gives only its 10 most common boards per level."""
    lv = {}
    for cid in ids:
        for l, boards in L(f'det/{cid}.json')['results']['early_options'].items():
            for b in merged(boards, 'unit_list'):
                a = lv.setdefault(l, {'n': 0, 'w': 0.0, 'units': {}, 'boards': {}})
                a['n'] += b['count']; a['w'] += b['ww']
                t = a['boards'].setdefault(tuple(b['units']), [0, 0.0])
                t[0] += b['count']; t[1] += b['ww']
                for u in b['units']:
                    r = a['units'].setdefault(u, {'n': 0, 'w': 0.0, 'comps': Counter()})
                    r['n'] += b['count']; r['w'] += b['ww']; r['comps'][cid] += b['count']
    mean = {l: a['w'] / a['n'] for l, a in lv.items() if a['n']}
    if not {'4', '5'} <= set(mean): return None
    rows = []
    for u, r4 in lv['4']['units'].items():
        r5 = lv['5']['units'].get(u)
        if u not in U or not r5 or any(r['n'] < lv[l]['n'] * STRONG_MIN_SHARE for l, r in (('4', r4), ('5', r5))): continue
        comps = r4['comps'] + r5['comps']
        if len(comps) < 2: continue  # one comp only: that is the comp's strength, not the unit's
        win = {l: round(r['w'] / r['n'] * 100) for l, r in (('4', r4), ('5', r5))}
        gain = ((r4['w'] / r4['n'] - mean['4']) + (r5['w'] / r5['n'] - mean['5'])) / 2
        rows.append((gain, {'unit': u, 'win': win, 'n': r4['n'] + r5['n'], 'comps': [k for k, _ in comps.most_common()], 'boards': strong_boards(u, lv)}))
    rows.sort(key=lambda x: -x[0])
    return {'mean': {l: round(mean[l] * 100) for l in ('4', '5')}, 'units': [r for g, r in rows if g > 0][:STRONG_TOP]}

def unit(a):
    u = U.get(a)
    if not u: return None
    return {'id': a, 'name': u['name'], 'cost': u['cost'], 'traits': u['traitApiNames'] if 'traitApiNames' in u else []}

def traits_of(units):
    c = Counter(t for u in units for t in (U[u].get('traitApiNames') or []))
    res = []
    for t, n in c.items():
        td = T.get(t)
        if not td: continue
        mins = sorted({e['minUnits'] for e in td['effects'] if e['minUnits'] > 0})
        hit = [m for m in mins if m <= n]
        if t == 'DA_KDA19':  # K/DA counts star levels, not units
            res.append({'id': t, 'name': td['name'], 'n': n, 'bp': None, 'note': '★合計'})
        elif hit:
            res.append({'id': t, 'name': td['name'], 'n': n, 'bp': hit[-1]})
    res.sort(key=lambda x: (-(x['bp'] or 99), -x['n']))
    return res

# comps whose final boards split into clearly different types (3+ units differ, 10%+ of final boards).
# first board = the main type shown by default; labels and hand-written notes are in make_data.py META 'forms'
FORMS = {}  # 430037 Qiyana had a Renegade type until 19.1b; on 19.1c only the K/DA type is left

def board_part(d, board, final_lv, others):
    """Everything that depends on the final board. others = boards of the comp's other types (kept out of variants)."""
    stars3 = []
    for us in d['unit_stats']:
        if us['unit'] in board:
            t3 = sum(t['pcnt'] for t in us['tiers'] if t['tier'] >= 3)
            if t3 >= 0.35: stars3.append(us['unit'])
    # best 3-item build per unit, most played
    per = {}
    for b in d['builds']:
        if b['num_items'] != 3 or b['unit'] not in board: continue
        if b['unit'] not in per or b['count'] > per[b['unit']]['count']:
            per[b['unit']] = b
    holders = sorted(per.values(), key=lambda b: -b.get('unit_numitems_count', b['count']))[:4]
    builds = [{'unit': b['unit'], 'items': b['buildName'], 'avg': round(b['avg'], 2)} for b in holders]
    comps_need = Counter()
    for b in holders[:2]:
        for it in b['buildName']:
            for comp in (I.get(it, {}).get('composition') or []):
                comps_need[comp] += 1
    # alternative final boards at the same level (all ranks; survivors look better at higher levels)
    variants, seen_new = [], set()
    main = set(board)
    skip = {frozenset(o) for o in others}
    cands = [(final_lv, o) for o in merged(d['options'].get(str(final_lv)) or [], 'units_list')]
    cands += [(final_lv + 1, o) for o in merged(d['options'].get(str(final_lv + 1)) or [], 'units_list')]
    for lv_, o in sorted(cands, key=lambda x: (x[0], -x[1]['count'])):
        us = [u for u in o['units'] if u in U and U[u]['cost']]
        new = frozenset(u for u in us if u not in main)
        if not new or new in seen_new or o['count'] < 150 or frozenset(us) in skip: continue
        seen_new.add(new)
        variants.append({'lv': lv_, 'units': us, 'add': sorted(new), 'drop': sorted(main - set(us)),
                         'avg': round(o['avg'], 2), 'n': o['count']})
        if len(variants) == 3: break
    # most played 3-item build of every final-board unit (shown under the board icons)
    unit_items = {u: b['buildName'] for u, b in per.items()}
    # recommended completed items per item holder: items this unit holds in this comp, most used first
    rec = {}
    for b in holders:
        u = b['unit']; rows = []
        for x in d['itemNames']:
            it = I.get(x['itemNames'])
            if not it or 'Item.Equippable.Item.Craftable' not in (it.get('tags') or []): continue
            for h in x.get('units') or []:
                if h['units'] == u and h['count'] >= 100:
                    rows.append({'item': x['itemNames'], 'n': h['count'], 'avg': round(h['avg'], 2),
                                 'delta': round(h.get('place_change') or 0, 2), 'pick': round((h.get('item_pick') or 0) * 100)})
        rec[u] = sorted(rows, key=lambda r: -r['n'])[:8]
    # placement: each final-board unit gets its most used free cell (cell_1..28, 4 rows x 7; cell_1-7 = back row)
    pos_units = d.get('positioning', {}).get('units', {})
    wants = sorted(((p_['count'], u, p_['cell']) for u in board for p_ in pos_units.get(u, {}).get('positions', [])), reverse=True)
    placement, taken = {}, set()
    for cnt, u, cell in wants:
        if u in placement or cell in taken: continue
        placement[u] = int(cell.split('_')[1]); taken.add(cell)
    # this exact board at the final level (all ranks)
    same = [o for o in merged(d['options'].get(str(final_lv)) or [], 'units_list') if set(o['units']) == main]
    return {'board': board, 'stars3': stars3, 'traits': traits_of(board), 'builds': builds,
            'components': comps_need.most_common(), 'placement': placement, 'unit_items': unit_items, 'rec_items': rec,
            'variants': variants, 'board_stat': {'n': same[0]['count'], 'avg': round(same[0]['avg'], 2)} if same else None}

EMB = L('emblems.json') if os.path.exists(base + '/mt/emblems.json') else {}  # optional (fetch.py)
EMB_MIN_N = 30

def emblem_boards(rows, base, others, lv):
    """What the comp looks like with an emblem: the most played board at its final level, then the most played ones that
    differ from the sheet's board: one more at that level and one a level higher. Boards sharing under half the units, or closer to
    another comp on the sheet (Ahri has two), are left out."""
    def mine(units):
        same = len(set(units) & set(base))
        return same * 2 >= len(base) and all(len(set(units) & set(o)) <= same for o in others)
    ok = [r for r in rows if r['n'] >= EMB_MIN_N and all(u in U for u in r['units']) and mine(r['units'])]
    here, up = ([r for r in ok if len(r['units']) == x] for x in (lv, lv + 1))
    out = here[:1]
    out += [r for r in here[1:] if set(r['units']) != set(base)][:1]
    return out + up[:1]

data = {'comps': []}
for cid in ids:
    c = cd[cid]
    d = L(f'det/{cid}.json')['results']
    s_p, s_g = rules.fstat(main_[cid]), rules.fstat(gold[cid])
    lvl = c.get('levelling')
    final_lv = 9 if '9' in (lvl or '') else 8
    opts = d['options'].get(str(final_lv)) or d['options']['8']
    best = max(opts, key=lambda o: o['score'])
    boards = FORMS.get(cid) or [best['units_list'].split('&')]
    for b in boards:
        bad = [u for u in b if u not in U]
        if bad: sys.exit(f'{cid}: unknown units in FORMS {bad}')
    parts = [board_part(d, b, final_lv, [o for o in boards if o is not b]) for b in boards]
    early = {}
    for lv in ('4', '5', '6', '7'):
        eo = merged(d['early_options'].get(lv) or [], 'unit_list')
        if eo and len(eo[0]['units']) >= int(lv) - 1:
            total = sum(o['count'] for o in eo)
            pack = lambda o: {'units': o['units'], 'share': round(o['count'] / total * 100), 'avg': round(o['avg'], 2),
                              'win': round(o['win'] * 100), 'n': o['count']}
            early[lv] = pack(eo[0])
            # strongest board at this level among boards with enough games (final placement average)
            ok = [o for o in eo if o['count'] >= max(150, total * 0.05) and len(o['units']) >= int(lv) - 1]
            best_o = min(ok, key=lambda o: o['avg']) if ok else None
            if best_o and best_o is not eo[0]: early[lv]['strong'] = pack(best_o)
    levels = [(l['level'], f"{l['stage']}-{l['round']}") for l in d['levels'] if l['stage']]
    # how emblems / artifacts are actually used in this comp (all ranks)
    def item_use(tag):
        return [{'item': x['itemNames'], 'n': x['count'], 'avg': round(x['avg'], 2),
                 'holders': [{'unit': h['units'], 'n': h['count'], 'avg': round(h['avg'], 2)} for h in x['units'][:2] if h['units'] in U]}
                for x in rules.used_items(d, I, tag)]
    mp = parts[0]
    data['comps'].append({
        'id': cid, 'key': c['name_string'], 'levelling': lvl, 'stats': s_p, 'stats_gold': s_g,
        'pick': round(main_[cid]['count'] / main_['']['places'][0] * 100, 1),
        **{k: v for k, v in mp.items() if k != 'board_stat'},
        'early': early, 'levels': levels,
        'final_avg_board': round(best['avg'], 2) if cid not in FORMS else mp['board_stat']['avg'], 'final_lv': final_lv,
        'overall_avg': round(d['overall']['avg'], 2),
        'emblem_use': item_use('Emblem'),
        'artifact_use': item_use('Artifact'),
        'forms': parts if cid in FORMS else [],
    })
    # review output: one line per comp; --verbose adds board, items and early boards
    nm = lambda a: U.get(a, {}).get('name', I.get(a, {}).get('name', a))
    print(f"{cid} {c['name_string']} {lvl} main n{s_p['n']} avg {s_p['avg']} win {s_p['win']}% | gold avg {s_g['avg']}")
    if not VERBOSE: continue
    for p_ in parts:
        print(' board:', ' '.join(nm(u) + ('★3' if u in p_['stars3'] else '') for u in p_['board']), p_['board_stat'])
        print(' traits:', ' '.join(f"{t['name']}{t['bp'] or t['n']}" for t in p_['traits']))
        for b in p_['builds']: print(' build:', nm(b['unit']), '・'.join(nm(i) for i in b['items']), b['avg'])
    print(' comps:', [(nm(k), v) for k, v in mp['components']])
    print(' early:', {k: ' '.join(nm(u) for u in v['units']) + f" {v['share']}%" for k, v in early.items()})
    print(' levels:', levels)
# emblem boards need every comp's final boards, so they come after the loop
for c in data['comps']:
    others = [b for o in data['comps'] if o['id'] != c['id'] for b in [o['board']] + [f['board'] for f in o['forms']]]
    for e in c['emblem_use']:
        e['boards'] = emblem_boards(EMB.get(c['id'], {}).get(e['item'], []), c['board'], others, c['final_lv'])
data['early_strong'] = early_strong(ids)
json.dump(data, open(out, 'w', encoding='utf-8'), ensure_ascii=False)
