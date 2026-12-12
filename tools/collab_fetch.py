"""Download the final boards collab_boards.py builds the Collab comps from, into <base>/collab_raw.json.
usage: py -3 -I tools/collab_fetch.py <base dir>      run by hand, once per patch (about 500 requests, 20 minutes)

MetaTFT returns at most 250 boards per question, so it is asked once per pair of champions that share a Collab group:
  sona   boards with Sona and the pair, Collab active (Sona + 2 = the trait's first step)
  five   boards with 5 Collab champions, once per champion
A run that stops can be started again: finished questions are kept in the file.
"""
import itertools, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # -I drops the script folder from the path
import fetch

TOOLS = os.path.dirname(os.path.abspath(__file__))
Q = (f'formatnoarray=true&compact=true&queue=1100&patch=current&days={fetch.DAYS}&rank={fetch.EMBLEM_RANK}'
     '&permit_filter_adjustment=false')


def ask(what, *units, trait='DA_Collab19_1'):
    return json.loads(fetch.get(f'{fetch.API}/tft-explorer-api/{what}?{Q}&trait={trait}' + ''.join(f'&unit_unique={u}-1' for u in units)))['data']


def main():
    path = os.path.join(sys.argv[1], 'collab_raw.json')
    raw = json.load(open(path, encoding='utf-8')) if os.path.exists(path) else {'sona': {}, 'five': {}, 'total': {}}
    groups = json.load(open(os.path.join(TOOLS, 'collab_groups.json'), encoding='utf-8'))['groups']
    pairs = sorted({tuple(sorted(p)) for g in groups for p in itertools.combinations(g, 2)})
    champs = sorted({u for g in groups for u in g})
    jobs = [('sona', '&'.join(p), lambda p=p: ask('exact_units_traits2', 'DA_Sona19', *p)) for p in pairs]
    jobs += [('five', u, lambda u=u: ask('exact_units_traits2', u, trait='DA_Collab19_2')) for u in champs]
    jobs += [('total', k, lambda a=a, t=t: ask('total', *a, trait=t)) for k, a, t in
             (('three', (), 'DA_Collab19_1'), ('three+sona', ('DA_Sona19',), 'DA_Collab19_1'),
              ('five', (), 'DA_Collab19_2'), ('five+sona', ('DA_Sona19',), 'DA_Collab19_2'))]
    save = lambda: json.dump(raw, open(path, 'w', encoding='utf-8'))
    failed = 0
    for i, (kind, key, run) in enumerate(jobs):
        if key in raw[kind]:
            continue
        try:
            rows = run()
        except Exception as e:  # one question missing is fine; a blocked site is not
            print(kind, key, e, flush=True)
            failed += 1
            if failed > 10:
                save()
                sys.exit('collab_fetch: too many errors, stopped')
            continue
        raw[kind][key] = [r['placement_count'] for r in rows] if kind == 'total' else [[r['units_traits'], r['placement_count']] for r in rows]
        if i % 25 == 0:
            save()
            print(i, '/', len(jobs), flush=True)
    save()
    print('done', len(jobs), 'failed', failed)


if __name__ == '__main__':
    main()
