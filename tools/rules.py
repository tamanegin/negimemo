"""Which MetaTFT comps the sheet adds automatically, on top of the hand-written ones (META in make_data.py).
Rule (user, 2026-12-05; 4.5 / 15% since the second change that day): Emerald+ games >= MIN_N and (average place <= MAX_AVG or 1st-place % >= MIN_WIN).
Picked by >= OFF_MAX_PICK % of boards -> comp list (own page, no hand-written text); below -> off-meta box.
Used by fetch.py (which comp details to download), build_data.py and make_data.py, so the three always agree.
"""
import json, os

MIN_N, MAX_AVG, MIN_WIN, OFF_MAX_PICK = 100, 4.5, 15.0, 1.0


def fstat(r):
    p = r['places'][:8]; n = r['count']
    return {'n': n, 'avg': round(sum((i + 1) * v for i, v in enumerate(p)) / n, 2), 'win': round(p[0] / n * 100, 1),
            'top4': round(sum(p[:4]) / n * 100, 1)}


def norm_unit(a, units):
    """MetaTFT sometimes reports the same unit under another id (DA_18_<Name>, DA_<Name>18, Seraphine's later forms)."""
    if a.startswith('DA_18_Gnar'): return 'DA_Gnar19'  # mega/small Gnar forms
    if a.startswith('DA_18_') and 'DA_' + a[6:] + '19' in units: return 'DA_' + a[6:] + '19'
    if a.endswith('18') and a[:-2] + '19' in units: return a[:-2] + '19'
    if a.startswith('DA_Seraphine'): return 'DA_Seraphine19_Indie'
    return a


def pick(em, cdet, gold, hand_ids):
    """em/gold: cluster -> comps_stats row (Emerald+/Gold+), cdet: comps_data cluster_details.
    Returns (auto comp ids, off-meta ids), each sorted by average place."""
    total = em['']['places'][0]
    auto, off = [], []
    for k, r in em.items():
        c = cdet.get(k)
        # hero-augment comps are shown with the hero augments; gold stats are needed for the "G" number
        if not k or not c or k in hand_ids or 'HeroAugment' in c['name_string'] or k not in gold:
            continue
        st = fstat(r)
        if st['n'] < MIN_N or (st['avg'] > MAX_AVG and st['win'] < MIN_WIN):
            continue
        (auto if r['count'] / total * 100 >= OFF_MAX_PICK else off).append((st['avg'], k))
    return [k for _, k in sorted(auto)], [k for _, k in sorted(off)]


def load_pick(mt_dir, hand_ids):
    L = lambda p: json.load(open(os.path.join(mt_dir, p), encoding='utf-8'))
    em = {r['cluster']: r for r in L('comps_stats_emerald.json')['results']}
    gold = {r['cluster']: r for r in L('comps_stats_gold.json')['results']}
    return pick(em, L('comps_data.json')['results']['data']['cluster_details'], gold, hand_ids)


def retired_names():
    """Comp id -> (main unit, title) it had on the sheet, so a comp that comes back automatically keeps them:
    MetaTFT's own name can show a tank instead (Zeri's comp is "Swiftstriker, Leona")."""
    out = {}
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'retired.json'), encoding='utf-8') as f:
        for r in json.load(f)['comps']:  # newest first
            out.setdefault(r['comp']['id'], (r['comp']['carry']['id'], r['comp']['title']))
    now, names = renumbered(), {}
    for cid, v in out.items(): names.setdefault(now.get(cid, cid), v)
    return out | names


def renumbered():
    """Every earlier comp id -> the id that comp has now, followed over several re-clusterings (tools/comps.json "was": new -> old)."""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'comps.json'), encoding='utf-8') as f:
        after = {old: new for new, old in json.load(f)['was'].items()}
    out = {}
    for old, new in after.items():
        while new in after: new = after[new]
        out[old] = new
    return out


def used_items(det, items, tag, k=5):
    """The k most used items with this tag ('Emblem' / 'Artifact') in a comp's details: the rows a comp page shows."""
    rows = [x for x in det['itemNames'] if tag in (items.get(x['itemNames'], {}).get('tags') or []) and x.get('units')]
    return sorted(rows, key=lambda x: -x['count'])[:k]
