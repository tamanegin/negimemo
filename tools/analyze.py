import json, sys, ast
sys.stdout.reconfigure(encoding='utf-8')
base = sys.argv[1]
cd = json.load(open(base + '/mt/comps_data.json', encoding='utf-8'))['results']['data']['cluster_details']
st = json.load(open(base + '/mt/comps_stats.json', encoding='utf-8'))['results']
ja = json.load(open(base + '/mt/set19_ja.json', encoding='utf-8'))
U = {u['apiName']: u for u in ja['units']}
T = {t['apiName']: t for t in ja['traits']}
I = {i['apiName']: i for i in ja['items']}
total = st[0]['places'][0]
S = {r['cluster']: r for r in st if r['cluster']}

def un(a): return U.get(a, {}).get('name', a)
def tn(a):
    base_, _, n = a.rpartition('_')
    return T.get(base_, {}).get('name', base_) + n
def it(a): return I.get(a, {}).get('name', a)

rows = []
for cid, c in cd.items():
    s = S.get(cid)
    if not s: continue
    p = s['places'][:8]; n = s['count']
    avg = sum((i + 1) * v for i, v in enumerate(p)) / n
    rows.append((avg, n, sum(p[:4]) / n, p[0] / n, cid, c))
rows.sort()
print('total boards', total)
for avg, n, t4, w, cid, c in rows:
    if n < 150: continue
    units = [un(x.strip()) for x in c['units_string'].split(',')]
    traits = [tn(x.strip()) for x in c['traits_string'].split(',')]
    builds = c['builds'] if isinstance(c['builds'], list) else ast.literal_eval(c['builds'])
    print(f"\n[{cid}] avg {avg:.2f} n={n} pick {n/total*100:.1f}% top4 {t4*100:.0f}% win {w*100:.1f}% lvl={c.get('levelling')} name={c['name_string']}")
    print('  units:', ' '.join(units))
    print('  traits:', ' '.join(traits))
    for b in builds[:3]:
        print('  build:', un(b['unit']), '/', '・'.join(it(x) for x in b['buildName']), f"avg{b['avg']:.2f} n{b['count']}")
