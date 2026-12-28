"""Assemble TFT cheat-sheet data.js from draft data + hand-written notes.
usage: py -3 -I make_data.py <scratchpad> <out data.js> <out icons.txt>
"""
import json, os, sys, re, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # -I drops the script folder from the path
import rules
sys.stdout.reconfigure(encoding='utf-8')
base, out_js, out_icons = sys.argv[1:4]
ja = json.load(open(base + '/mt/set19_ja.json', encoding='utf-8'))
_draft = json.load(open(base + '/data_draft.json', encoding='utf-8'))
draft = {c['id']: c for c in _draft['comps']}
tiers = json.load(open(base + '/mt/aug_tiers.json', encoding='utf-8'))['content']['content']['tierList']
TIER = {x['id']: t['label'] for t in tiers for x in t['content']}
U = {u['apiName']: u for u in ja['units']}
T = {t['apiName']: t for t in ja['traits']}
I = {i['apiName']: i for i in ja['items']}
A = {a['apiName']: a for a in ja['augments']}
icons = set()

def strip(s): return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', s or '')).strip()

# hand-written notes per comp (style, plan, when to quit). Stats come from data; the carry is in comps.json.
META = {
 '432002': dict(title='反逆者 キヤナ', style='reroll6', key=['DA_19_RenegadeCrown', 'DA_Renegade19_HighRolling'],
   plan=[('ステージ2', 'キヤナ・ケネン・エコーに、イブリン・リリア・グラガスを混ぜて耐える。イブリンは「K/DA」か「反逆者」3種類で解放。キヤナに物理アイテム(ナイト エッジ・ハンド オブ ジャスティス)、エコーかグラガスにタンク用を先に作る。'), ('3-1〜', '3-2でLv6にして止め、50ゴールドを超えた分でロール。キヤナを★3にしたあと、イブリン・グラガスも★3に。ステージ3で大負けしているのに利子を守って回さないのはやめる。'), ('4-5〜', 'Lv7、5-6でLv8。オーロラ・グレイブスを足す(カ・サンテはLv6から)。イブリンに魔法アイテム(ナッシャー トゥース・ラバドン・ストライカー)、グラガスにタンク用。')],
   quit='キヤナが★3にならない時は、ロールを止めてLv8に上げ、グレイブスに物理アイテムを移す。'),
 '432006': dict(title='ILLBEATS ドレイヴン', style='reroll7', key=['DA_19_IllBeatsCrown'],
   plan=[('ステージ2', 'ナー・オラフ・ブラウム・ドレイヴンで耐える。剣が多ければドレイヴン(インフィニティ エッジ・ショウジン)、弓が多ければナーに仮置きしてカイ＝サ(グインソー・クラーケン)から作る。アイテムは2人に分けず、先に★2になった方へ。'), ('ステージ3', '3-1でLv5、3-2でLv6、3-6でLv7。イラオイ・スウェインで前を固め、ILLBEATSを3体に。Lv7で止め、50ゴールドを超えた分でロールしてドレイヴン・カイ＝サ・ブラウムを★3に。ブラウムにタンク用(長く耐えるほどカイ＝サが伸びる)。Lv7でヴェインを解放(赤い帯)。'), ('6-1〜', '★3がそろったらLv8にしてツイステッド・フェイトを足し、トリックショットを4体にする。')],
   quit='カイ＝サかドレイヴンを狙う人が多い時は、ロールを止めてLv8に上げ、ジャガーノート ヴェインへ(ナーのグインソーをヴェインに移せる)。'),
 '432009': dict(title='ボディーガード ジャックス', style='reroll6', key=['DA_TradeSector'],
   plan=[('ステージ2', 'ジャックス・ナサス・リリア・セラフィーン(ステージ2のドラフトまでに4回リロールで解放)で耐え、2枚目以降は売らずに残す。ジャックスにブラッドサースター・巨人の誓い・ショウジンを先に作る(回復が無いのでブラッドサースターを早めに)。'), ('3-2〜', '3-2でLv6にして止め、50ゴールドを超えた分でロール。ジャックス・ナサス・リリア・ケネンを★3に。ナサスはボディーガードで硬いので、体力の増えるタンク用(ワーモグ・スピリット ビサージュ・クラウンガード)。ジャックスは最初に狙われない端に置く。'), ('5-1〜', '★3がそろったらLv7でレオナ・カ・サンテ、5-5でLv8にしてヴァイを足す(EDMが2つでジャックスのスキルが強くなる)。セラフィーンに魔法アイテム(モレロ・ショウジン・ヴォイド)。ゴールドが余れば、Lv9で強い5コストを足していく。')],
   quit='ジャックスが★3にならない時は、ロールを止めてLv8に上げ、ガレン・レオナで前を固めて4位を取りにいく。'),
 '432004': dict(title='ビーチポップ アッシュ', style='reroll6', key=['DA_19_OceanSongCrown'],
   plan=[('ステージ2', 'アニー・アッシュ・タリック・ジグス(コブコ)。「ビーチポップ」の駒(序盤はタリック)にアイテム2個でアッシュを解放し、アッシュに物理アイテム(デスブレード・インフィニティ エッジ・ラスト ウィスパー)を先に作る。'), ('3-1〜', '3-1でLv5、3-2でLv6にして止め、50ゴールドを超えた分でロール。アッシュ・アニー・ルルを★3にし、続けてタリック・ジグスも★3に。ルルは「ハイパーポップ」を発動したままスキル10回で解放(出るまでコブコを置く)。タリック★3を待ってLv6に留まらない。アニーが被ったら諦めてよい(アッシュ・ルルはほぼ被らない)。'), ('5-1〜', '★3がそろったらLv7でザック、6-1でLv8にしてヨリックを足す。アニー・タリック・ザックにタンク用、ルルにマナ(ブルーバフ・アークエンジェル・ショウジン)。スレイヤーに後ろから狙われると弱い。')],
   quit='ハイパーポップ ジグスとルル・ジグスを取り合う。同じ駒を狙う人が2人以上いたら、ロールを止めてLv7〜8に上げ、ザック・ヨリックで盤面を固める。'),
 '432012': dict(title='Pentakill ケイル', style='fast8', key=['DA_Pentakill19_GatheringStorm', 'DA_Swiftstriker19_DeathByAThousandCuts'],
   plan=[('ステージ2', 'ナー・カーサス・オラフ(アニーかタリック)で耐える。カーサスにケイル用のアイテム(グインソー・ジュエル・ストライカー)を仮置き。'), ('ステージ3', '3-2でLv6、3-5でLv7。カミール・スウェイン・ガリオを足し、Pentakillか早業の駒を4種類そろえてケイルを解放し、アイテムを移す。負けていれば早めに解放、勝っていればLv8まで貯める。'), ('4-2〜', 'Lv8でロールし、ケイル・メル・ロックを★2に。メルに魔法アイテム、ヨリック・スウェイン・ガリオにタンク用。5-5でLv9にしてスミーチ(特性9つで解放)。')],
   quit='ケイルが解放できない時は、オラフ・ヨリックを残してジャガーノート ヴェインへ。'),
 '432001': dict(title='Pentakill モルデカイザー', style='fast9', key=['DA_19_PentakillCrown', 'DA_Pentakill19_GatheringStorm'],
   plan=[('ステージ2', 'アニー・ナー・カーサス・オラフ、次にヴィエゴ。ナーにグインソー、ヴィエゴにブラッドサースター・ナイト エッジを仮置き。強ければ別の形で勝ってよいが、Pentakillの駒は売らずに残す。'), ('ステージ3', '3-2でLv6、3-5でLv7。Pentakillか早業を4種類でケイルを解放し、グインソーを持たせてステージ3を勝つ。'), ('4-2', 'Lv8でロール。Pentakillの★の合計9(例: ナー・オラフ・カーサス・ヴィエゴ★2とヨリック★1)でモルデカイザーを解放。ヨリック・ガレンにタンク用、メルにモレロ・ヴォイド。その後ナー・ケイルをメル・ガレンに替える(引けなければPentakill 7体のままでよい)。'), ('5-2〜', 'Lv9でモルデカイザー★2が最優先。ニダリー・レルを足す。モルデカイザーは前から3列目(コレオグラファーで、前2列は盾、後ろは火力が増える)。')],
   quit='モルデカイザー1体に頼るので、勝ちながら入りたい。ステージ4で★の合計9が見えない時は、Lv8のままケイルを主力にする(メル・ヨリック・オラフは共通)。'),
 '432003': dict(title='クラシック ジン', style='fast8', key=['DA_Classical19_CombatAugment', 'DA_19_VirtuososCrown'],
   plan=[('ステージ2', '2-1でクラシックが2体以上いる時に向かう。ナサス・カタリナ・レナータで耐え、サミーラを解放(「クラシック」「反逆者」「トリックショット」の駒にアイテム2個)。サミーラにジン用の物理アイテム、レナータにメル用の魔法アイテムを先に持たせる。'), ('ステージ3', '3-2でLv6、3-6でLv7。カ・サンテ・ガリオ・ルシアンを足し、ゴールドは50以上を保つ。'), ('4-2', 'Lv8にしてロールし、ジン★2とメルを探す。見つけたらアイテムを移す。スレッシュ(魅了275秒)は4-2までに解放しないと出ない。ブラッドミアはLv8で前2列に1体だけ置くと解放。Lv8で詰まると勝てない。')],
   quit='ジンを集める人が2人以上いたら(いちばん選ばれる構成の1つ)、メル・ガリオを残してメルを主力にする。'),
 '432020': dict(title='Ionic Spark ジンクス', style='fast9', key=['DA_IonicSpark19_LightUpTheSky', 'DA_IonicSpark19_OurHeartsAligned'],
   plan=[('ステージ2', 'アニー・エリス・ユナラ(セトかジグス)。アニー★2にアイテム1個でティバーズを解放。ユナラにジンクス用のアイテム(グインソー)を仮置き。お金が増えるオーグメントと相性が良い。'), ('ステージ3', '3-2でLv6、3-5でLv7。ブライアー・ラックス・ティバーズを足す。Ionic Sparkかヒットメーカーの駒にアイテム3個でジンクスを解放し、Ionic Sparkを7体に。'), ('4-2', 'Lv8でロールし、ジンクスとシヴァーナの★2を探す。シヴァーナの硬さが要なので、ガーゴイル・クラウンガード・スピリット ビサージュを先に。グウェン(声援250回で解放)が来るまで、魔法アイテムはオーロラへ。'), ('5-2〜', 'Lv9でミス・フォーチュン・レオナを足す。ムンド・ヌヌが育ったら、オーロラ・エリスと替えてIonic Spark 5体に下げてよい(もらったギフトの強化は残る)。')],
   quit='同じ構成が自分のほかに2人いたらやめる。HP40以下で4-2を迎えたら無理にLv8へ急がず、Lv7でロールして今の盤面を固める。'),
 # --- conditional comps: high 1st-place rate, few games or a middling average; 'cond' = what must line up (shown in the flowchart) ---
 '432018': dict(title='グォ・フォン ザヤ', style='fast9', key=['DA_Augment19_Manager_StakeholderMeeting'],
   early_note='序盤は決まった形が無い。ナー・カーサス・オラフ・タリックや、エズリアル・ガリオ・カ・サンテ・ルシアン・セトでHPを残し、ザヤを早めに置く。',
   plan=[('ステージ3', 'ザヤ以外のグォ・フォンは解放で手に入る。3-5ごろまでにザヤを1体引けて状況が良ければ向かう。3-2でLv6、3-5でLv7。ザヤを置いたら物理アイテム(インフィニティ エッジ・ラスト ウィスパー・ショウジン)を持たせる。'), ('4-2', 'Lv8。3-5のLv7からザヤを置いたまま条件を満たし、4-2までにウーコン・リー・シン・ジャンナを解放(上の赤い帯)。ロールは少なくし、ゴールドを貯める。'), ('5-2', 'Lv9にしてロールし、ミス・フォーチュン・アルーン(「Heartsteel」か「プロディジー」4種類で解放)・ムンド・レオナを足す。ムンド・ウーコン・レオナにタンク用、ジャンナに魔法アイテム。'), ('終盤', '6-6でLv10にしてアフェリオスを足す。グォ・フォン4体で選ぶ巻物のうちLv11へ向かう方は、負けが続くと危ない(動画では2連敗で脱落)。Lv9で盤面が強い時だけ選ぶ。')],
   quit='ザヤが4-2までに置けない時は、前衛はそのままでアーリ・メルに魔法アイテムを持たせる。',
   cond='ザヤを早く置けて、Lv9に届く'),
 '432015': dict(title='True Damage セナ', style='reroll7', key=['DA_19_TrueDamageCrown', 'DA_TrueDamage19_PainIntoPassion'],
   plan=[('ステージ2', 'キヤナ・セナ・ケネン(エコー)でTrue Damageを3体。毎回相手を見て、勝てそうならA面、負けそうならB面にする(19.2でB面の負けの罰が軽くなった)。セナにインフィニティ エッジ・ショウジンを先に作る。'), ('ステージ3', '3-2でLv6、3-5でLv7。Lv7で止め、50ゴールドを超えた分でロールしてセナ・アムム・エコーを★3に。アムムにタンク用、隣は空ける(隣に味方がいないと硬い)。アムムが取り合いならエコー★3を前に。換金は100〜200個で早めに取り、駒を増やす。'), ('5-3〜', 'Lv8。Lv7以上でヤスオを解放し、ヨネと足す(ステラック・ハンド オブ ジャスティス)。アクセサリーを320個集めてTrue Damageのアカリを解放し、キヤナと替える(先にK/DAのアカリを解放しない)。ザヤの枠はミス・フォーチュンが出たら優先。')],
   quit='セナ・アムムを狙う人が多く★3が見えない時は、ロールを止めてLv8に上げ、ヤスオ・ヨネを★2にして固める。',
   cond='序盤にセナが来て、True Damageが3体そろう'),
 '432028': dict(title='ハイパーポップ ジグス', style='reroll6', key=['DA_Glitterbomb19_RerollExe'],
   plan=[('ステージ2', '2-1(遅くても2-2)にジグス★2と持たせるアイテム(グインソー)がある時に向かう。コブコ・ルル・セラフィーン・ジグス(トリスターナ)。ステージ2のドラフトまでに4回リロールしてセラフィーンを解放。ジグス★2+アイテム1個でコブコを解放。トリスターナは「ハイパーポップ」発動中に5キルで解放。'), ('3-2〜', 'Lv5で50ゴールドを超えた分のロールを始め、3-5でLv6にしてからが本番(実際の試合ではLv6で一番多く回している)。★3が早いほどハイプが速く貯まるので少し強気に回す(30ゴールドは切らない)。ジグス・コブコ・ルル・トリスターナ・セラフィーンを★3に。ジグスにグインソー・ジュエル・ストライカー、コブコにタンク用、セラフィーンに魔法アイテム。'), ('3-6〜', 'Lv6でスウェイン、4-6でLv7にしてティーモ(ハイプ900で解放。出たらアイテムを移す)、5-3でLv8にしてガレンを足す。')],
   quit='同じ1〜2コストを狙う人が2人以上いたらやめる(ショップの枚数を取り合うため)。',
   cond='序盤にジグス★2とグインソーがそろい、同じ1〜2コストを狙う人が少ない'),
 '432013': dict(title='K/DA アーリ(ユーミ)', style='fast8', key=['DA_FlowingTears', 'DA_WandOverflow'],
   early_note='序盤は決まった形が無い。アニー・ナー・カーサス・オラフや、イラオイ・レネクトン・タリック・ゾーイなどでHPを残す。',
   plan=[('ステージ3', '3-2でLv6、3-6でLv7。ロッドと涙を集め、アーリ・ユーミ用の魔法アイテムを強い駒に仮置き。イラオイ・ルシアン・ガリオ・カ・サンテは最後まで使うので残す。ゴールドは50以上を保つ。'), ('4-2', 'Lv8にしてロールし、アーリ★2とユーミ。前衛はガレン・レオナ・カ・サンテ・ガリオ。アーリにジュエル・ショウジン・ストライカー、ユーミにモレロ・ショウジン・ヴォイド。タンク装備はガレンとレオナのうち★2になった方に集める(ガレンにはステラックが合う)。'), ('終盤', '5-5でLv9。固有を除く特性9つでスミーチを解放。4連勝できる強さならラカンの解放も狙う。')],
   quit='いちばん選ばれる構成で、取り合いになりやすい。アーリを集める人が2人以上いたら、ユーミに魔法アイテムを寄せる。',
   cond='ロッド・涙が多く、アーリが早く★2になる'),
 '432005': dict(title='プロディジー マルザハール', style='reroll7', key=['DA_Cloning', 'DA_DoubleTrouble'],
   plan=[('ステージ2', 'アムム・ラックス・マルザハール・ニーコ、次にエコー。マルザハールにジュエル・ストライカー・ラバドン(マナは特性でもらえるので、マナ装備は要らない)、アムムにガーゴイルを先に作る。'), ('ステージ3', '3-2でLv6、3-6でLv7。Lv7で止め、50ゴールドを超えた分でロールしてマルザハール・アムムを★3に。「Heartsteel」か「プロディジー」4種類でアルーンを解放し、モレロ(回復阻害)を持たせる。プロディジーの紋章はアムムへ(スキルの回転が上がる)。アムムが取り合いならエコーかブラウムの★3を前に。'), ('5-5〜', 'Lv8でレオナを足す。マルザハールが60000ダメージを与えるとバロンナッシャーを解放(ショップの楽器集めは運)。出たら紋章をバロンへ移す。')],
   quit='マルザハールが★3にならない時は、ロールを止めてLv8へ上げ、アルーンとレオナで固める。',
   cond='プロディジーの紋章があるか、マルザハール・アムムが早く重なる'),
}
STYLE = {'reroll5': 'リロール(Lv5)', 'reroll6': 'リロール(Lv6)', 'reroll7': 'リロール(Lv7)', 'fast8': 'Lv8を急ぐ', 'fast9': 'Lv9を急ぐ'}

def U_(a):
    icons.add(('champions', a)); u = U[a]
    return {'id': a, 'name': u['name'], 'cost': u['cost'], 'unlock': strip((u.get('unlock') or {}).get('manual_conditions', '')),
            'unlockLv': (u.get('unlock') or {}).get('levelRequired')}
def I_(a):
    icons.add(('items', a)); return {'id': a, 'name': I[a]['name']}
def A_(a):
    icons.add(('augments', a)); x = A[a]
    return {'id': a, 'name': x['name'], 'rarity': x['rarity'], 'tier': TIER.get(x['apiName'], '-'), 'desc': strip(x['desc'])[:90]}
def T_(t):
    icons.add(('traits', t['id'])); return t

def emblem_trait(e):  # lower-case trait id; the Prodigy emblem has a placeholder id in MetaTFT's data
    return {'TFT_Emblem_CHANGEME': 'DA_Prodigy19'}.get(e, e.replace('_Emblem', '')).lower()

def emblems_for(cid, board):
    det = json.load(open(f'{base}/mt/det/{cid}.json', encoding='utf-8'))['results']
    # emblem and trait ids differ in case for some traits (DA_IllBeats19_Emblem vs DA_Illbeats19), so compare in lower case
    tr = {t.lower() for u in board for t in (U[u].get('traitApiNames') or [])}
    out = []
    for x in sorted(det['itemNames'], key=lambda x: -x['count']):
        e = x['itemNames']
        if 'Emblem' not in (I.get(e, {}).get('tags') or []) or x['count'] < 300: continue
        if emblem_trait(e) in tr: out.append(I_(e) | {'avg': round(x['avg'], 2), 'n': x['count']})
    return out[:3]

def roll_level(cid, style):
    # level with the most rerolls per game; an "Lv8を急ぐ" comp's rolldown is counted up to Lv8 (later Lv9 rolls are the endgame, not its plan)
    det = json.load(open(f'{base}/mt/det/{cid}.json', encoding='utf-8'))['results']
    cap = 8 if style == 'fast8' else 99
    # a level reached in only a handful of games (Lv11 from an augment: 3 games on 12/7) is noise, not the plan
    most = max(v['matches'] for k, v in det['rerolls'].items() if k.isdigit())
    rr = {int(k): v['rerolls'] / max(v['matches'], 1) for k, v in det['rerolls'].items()
          if k.isdigit() and int(k) <= cap and v['matches'] >= most * 0.05}
    return str(max(rr, key=rr.get))

def board_units(us): return [U_(u) for u in us if u in U and U[u]['cost']]

def early_step(lv, e):
    out = {'lv': lv, 'share': e['share'], 'avg': e['avg'], 'win': e['win'], 'n': e['n'], 'units': board_units(e['units'])}
    if e.get('strong'):
        s_ = e['strong']; out['strong'] = {'share': s_['share'], 'avg': s_['avg'], 'win': s_['win'], 'n': s_['n'], 'units': board_units(s_['units'])}
    return out

def role(a): return (U[a].get('role') or '')

def dmg_type(items):
    # Magic / Attack by the carry's items (items tagged with only one of them decide)
    c = {'Magic': 0, 'Attack': 0}
    for it in items:
        tags = I.get(it, {}).get('tags') or []
        m, a = 'Item.Equippable.Category.Magic' in tags, 'Item.Equippable.Category.Attack' in tags
        if m and not a: c['Magic'] += 1
        if a and not m: c['Attack'] += 1
    return 'Magic' if c['Magic'] >= c['Attack'] else 'Attack'

def progress_items(d, builds):
    # heuristic, not stats: put the final holders' items on an early (Lv4-5) unit of the same role
    early = [u for u in ((d['early'].get('5') or d['early'].get('4') or {}).get('units') or []) if u in U and U[u]['cost']]
    out = []
    for b in builds[:3]:
        final, items = b['unit'], b['items']
        tank = 'Tank' in role(final)
        if final in early: holder = final
        else:
            if tank: cand = [u for u in early if 'Tank' in role(u)]
            else:
                t = dmg_type(items)
                cand = [u for u in early if t in role(u) and 'Tank' not in role(u)] or [u for u in early if 'Tank' not in role(u)]
            used = {o['holder']['id'] for o in out}
            cand = [u for u in cand if u not in used] or cand
            holder = max(cand, key=lambda u: U[u]['cost']) if cand else None
        if holder: out.append({'holder': U_(holder), 'final': U_(final), 'items': [I_(i) for i in items]})
    return out

def planner_code(board):
    # in-game Team Planner code: "02" + 10 slots of 3-hex unit codes ("000" = empty) + set name (same format MetaTFT copies)
    codes = [U[u]['code'] for u in board if U[u].get('code')][:10]
    if len(codes) != len(board): print('WARN planner code missing for', [u for u in board if not U[u].get('code')])
    return '02' + ''.join(c.rjust(3, '0') for c in codes) + '000' * (10 - len(codes)) + 'TFTSet19'

def item_use(x):
    return I_(x['item']) | ({'boards': x['boards']} if x.get('boards') else {}) | {'n': x['n'], 'avg': x['avg'], 'holders': [U_(h['unit']) | {'n': h['n'], 'avg': h['avg']} for h in x['holders']]}

def emblem_use(x, base):
    # boards with the emblem: the emblem's trait count reached there, and the units that differ from the comp's final board
    t = emblem_trait(x['item'])
    bps = {k.lower(): sorted({e['minUnits'] for e in v['effects'] if e.get('minUnits')}) for k, v in T.items()}.get(t, [])
    out = []
    for b in x.get('boards', []):
        lv = next((int(k) for a, _, k in (z.rpartition('_') for z in b['traits']) if a.lower() == t), 0)
        out.append({'lv': len(b['units']), 'n': b['n'], 'avg': b['avg'], 'bp': bps[lv - 1] if 0 < lv <= len(bps) else None,
                    'units': [U_(u) | {'new': u not in base} for u in sorted(b['units'], key=lambda u: (u not in base, U[u]['cost'], u))],
                    'drop': [U[u]['name'] for u in base if u not in b['units']]})
    return item_use(x | {'boards': out})

def board_view(d, p, early_note):
    # the parts of a comp page that change with the final board (one per type when a comp has several)
    return {
        'board': [dict(U_(u), star3=u in p['stars3'], items=[I_(i) for i in p['unit_items'].get(u, [])]) for u in p['board']],
        'traits': [T_(t) for t in p['traits'] if (t['bp'] or 0) >= 2 or (t['id'] == 'DA_KDA19' and t['n'] >= 3)],
        'builds': [{'unit': U_(b['unit']), 'items': [I_(i) for i in b['items']], 'avg': b['avg'],
                    'rec': [I_(r['item']) | {k: r[k] for k in ('n', 'avg', 'delta', 'pick')} for r in p['rec_items'].get(b['unit'], [])]} for b in p['builds']],
        'components': [I_(c) | {'n': n} for c, n in p['components']],
        'placement': p['placement'],
        'plannerCode': planner_code(p['board']),
        'progressItems': [] if early_note else progress_items(d, p['builds']),
        'variants': [{'lv': v['lv'], 'units': [U_(u) for u in v['units']], 'add': v['add'], 'drop': v['drop'], 'avg': v['avg'], 'n': v['n']} for v in p['variants']],
    }
# tools/comps.json is what fetch.py downloads and daily.py builds: it must list the same comps in the same order
_conf = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'comps.json'), encoding='utf-8'))
_ids, _carry = _conf['ids'], _conf['carry']
if list(META) != _ids: sys.exit(f'META and tools/comps.json differ: {list(META)} vs {_ids}')
if set(_carry) != set(_ids): sys.exit(f'tools/comps.json: ids and carry differ: {set(_carry) ^ set(_ids)}')
for _i in _ids: META[_i]['carry'] = _carry[_i]

def off_title(name_string):
    # MetaTFT's name = trait and unit ids ("DA_Swiftstriker19, DA_Bard19") -> Japanese names
    return ' '.join(T[x]['name'] if x in T else U[x]['name'] for x in name_string.split(', ') if x in T or x in U)

# comps added by tools/rules.py: everything comes from the data, no hand-written text
LEVELLING = {'lvl 5': 'reroll5', 'lvl 6': 'reroll6', 'lvl 7': 'reroll7', 'Fast 8': 'fast8', 'Fast 9': 'fast9', 'Standard': 'fast8'}
prev = json.loads(open(out_js, encoding='utf-8').read().strip()[len('window.TFT='):-1]) if os.path.exists(out_js) else {}
# comps leaving the sheet in this very run are not in retired.json yet, but keep their main unit and title too
WAS = rules.retired_names() | {c['id']: (c['carry']['id'], c['title']) for c in prev.get('comps', []) if c['id'] not in META}
def auto_meta(cid):
    d = draft[cid]
    names = [x for x in d['key'].split(', ') if x in d['board']]
    carry = names[0] if names else max(d['unit_items'], key=lambda u: len(d['unit_items'][u]))
    title = off_title(d['key'])
    if cid in WAS and WAS[cid][0] in d['board']: carry, title = WAS[cid]
    twin = next((k for k, m in META.items() if m['title'] == title), None)
    if twin:  # same name as a hand-written comp: add the most expensive unit only this one has
        only = [u for u in d['board'] if u not in draft[twin]['board']]
        if only: title += ' ' + U[max(only, key=lambda u: (U[u]['cost'], u))]['name']
    style = LEVELLING.get(d['levelling'], 'fast8')
    if style.startswith('reroll') and f'reroll{roll_level(cid, style)}' in STYLE: style = f'reroll{roll_level(cid, style)}'  # the level players do roll at
    return dict(carry=carry, title=title, style=style, key=[], plan=[], quit='', auto=True)

# MetaTFT's suggested augments per comp (fetch.py: comp_augment_tiers). Matched from its guides, not statistics; some comps have none
_ac = base + '/mt/aug_comp.json'
AUG_COMP = json.load(open(_ac, encoding='utf-8')).get('results', {}) if os.path.exists(_ac) else {}
def mt_augs(cid):
    return [A_(a['id']) | {'tier': a['tier']} for a in (AUG_COMP.get(cid) or {}).get('augments', []) if a['id'] in A]

comps, auto_comps = [], []
for cid, m in list(META.items()) + [(k, auto_meta(k)) for k in draft if k not in META]:
    d = draft[cid]
    if any(m['carry'] not in b for b in [d['board']] + [f['board'] for f in d['forms']]):
        sys.exit(f'{cid}: carry {m["carry"]} is not on every final board')
    if bool(m.get('forms')) != bool(d['forms']) or len(m.get('forms', [])) != len(d['forms']):
        sys.exit(f'{cid}: META forms and build_data FORMS do not match')
    early = [u for u in ((d['early'].get('6') or d['early'].get('5') or {}).get('units') or []) if u in U and U[u]['cost']]
    main = board_view(d, d, m.get('early_note'))
    forms = [board_view(d, p, m.get('early_note')) | {'label': f['label'], 'plan': f.get('plan') or m['plan'], 'quit': f.get('quit') or m['quit'],
                                                       'boardStat': p['board_stat']}
             for f, p in zip(m.get('forms', []), d['forms'])]
    (auto_comps if m.get('auto') else comps).append({
        'id': cid, 'auto': bool(m.get('auto')), 'title': m['title'], 'carry': U_(m['carry']), 'style': m['style'], 'styleLabel': STYLE[m['style']],
        'stats': d['stats'], 'pick': d['pick'], 'statsGold': d['stats_gold'],
        **main,
        'early': [U_(u) for u in early], 'earlyNote': m.get('early_note', ''),
        'levels': d['levels'], 'rollLevel': roll_level(cid, m['style']),
        'emblems': emblems_for(cid, d['board']),
        'earlySteps': [early_step(lv, d['early'][lv]) for lv in ('4', '5', '6', '7') if lv in d['early']],
        'finalLv': d['final_lv'], 'finalAvgBoard': d['final_avg_board'], 'overallAvg': d['overall_avg'],
        'emblemUse': [emblem_use(x, d['board']) for x in d['emblem_use']],
        'artifactUse': [item_use(x) for x in d['artifact_use']],
        'augs': [A_(a) for a in m['key']], 'mtAugs': mt_augs(cid),
        'plan': forms[0]['plan'] if forms else m['plan'], 'quit': forms[0]['quit'] if forms else m['quit'], 'cond': m.get('cond', ''),
        'forms': forms, 'fork': m.get('fork'),
    })

def comp_title(cid):
    # the name this comp has on its own page, else the one it last had on the sheet, else MetaTFT's
    own = {c['id']: c['title'] for c in comps + auto_comps}
    if cid in own: return own[cid]
    was = WAS.get(cid, (None, None))[1]
    title = was if was and was not in own.values() else off_title(cdet[cid]['name_string'])
    twin = next((c for c in comps + auto_comps if c['title'] == title), None)
    if twin:  # same name as a comp with a page: add the most expensive unit only this one has (as in auto_meta)
        only = {u for u in cdet[cid]['units_string'].split(', ') if u in U} - {u['id'] for u in twin['board']}
        if only: title += ' ' + U[max(only, key=lambda u: (U[u]['cost'], u))]['name']
    return title

# hero augments: taking one makes that unit a carry and sets the comp. Stats = MetaTFT's own comp for the augment
# (the largest one, gold+; Emerald+ mostly has under 30 games). 'near' = hand-picked comps of this sheet that share its units.
HERO = {'DA_Renekton19_HeroAugment': [], 'DA_Kennen19_HeroAugment': ['432002'], 'DA_Olaf19_HeroAugment': ['432006'],
        'DA_Annie19_HeroAugment': [], 'DA_Elise19_HeroAugment': [], 'DA_Sett19_HeroAugment': [],
        'DA_Lillia19_HeroAugment': []}
cdet = json.load(open(base + '/mt/comps_data.json', encoding='utf-8'))['results']['data']['cluster_details']
gold = {r['cluster']: r for r in json.load(open(base + '/mt/comps_stats_gold.json', encoding='utf-8'))['results']}
heroes = []
for a, near in HERO.items():
    if any(k not in META for k in near): sys.exit(f'HERO {a}: near comp not in META {[k for k in near if k not in META]}')
    cs = [k for k, c in cdet.items() if a in c['name_string'] and k in gold]
    if not cs: sys.exit(f'no MetaTFT comp for {a}')
    k = max(cs, key=lambda k: gold[k]['count'])
    lvl = re.search(r'\d+', cdet[k]['levelling'] or '')
    heroes.append(A_(a) | {'lv': int(lvl.group()) if lvl else None, 'gold': rules.fstat(gold[k]), 'near': near,
                           # units MetaTFT marks as 3-star that are also on the final board = the reroll targets
                           'units': [U_(x) for x in cdet[k]['stars'] if x in U and U[x]['cost'] and x in cdet[k]['units_string'].split(', ')]})

# off-meta candidates: rarely picked comps with a good Emerald+ average or a high 1st-place rate (no hand-written notes; few games, so shown as hints only).
# hero-augment comps (shown under heroes) and the comps of this sheet are left out.
# off-meta box: comps picked by under 1% that pass tools/rules.py (sorted by average place)
em = {r['cluster']: r for r in json.load(open(base + '/mt/comps_stats_emerald.json', encoding='utf-8'))['results']}
early_strong = _draft['early_strong'] and _draft['early_strong'] | {'units': [{**U_(x['unit']), 'win': x['win'], 'n': x['n'], 'comps': x['comps'], 'boards': {l: [b | {'units': [U_(u) for u in b['units']]} for b in bs] for l, bs in x['boards'].items()}} for x in _draft['early_strong']['units']]}

offmeta = []
for k in rules.pick(em, cdet, gold, list(META))[1]:
    c = cdet[k]
    units = [x for x in c['units_string'].split(', ') if x in U and U[x]['cost']]
    carry = next((x for x in c['name_string'].split(', ') if x in units), units[0])
    offmeta.append({'id': k, 'title': off_title(c['name_string']), 'carry': U_(carry), 'stats': rules.fstat(em[k]), 'statsGold': rules.fstat(gold[k]),
                    'board': [U_(x) | {'star3': x in c['stars']} for x in units]})

# item recipe grid
COMP = ['DA_Component_BFSword', 'DA_Component_RecurveBow', 'DA_Component_NeedlesslyLargeRod', 'DA_Component_TearOfTheGoddess',
        'DA_Component_ChainVest', 'DA_Component_NegatronCloak', 'DA_Component_GiantsBelt', 'DA_Component_SparringGloves',
        'DA_Component_Spatula', 'DA_Component_FryingPan']
recipes = {}
for i in ja['items']:
    c = i.get('composition') or []
    if len(c) == 2 and 'Item.Equippable.Item.Craftable' in (i.get('tags') or []):
        recipes['|'.join(sorted(c))] = I_(i['apiName'])
use = {}
for c in comps:
    for b in c['builds']:
        for it in b['items']: use.setdefault(it['id'], []).append(c['title'])
components = [I_(c) for c in COMP]

# general augments for the flowchart (direction-setting only)
FLOW_AUG = {
 'reroll': ['DA_PandorasBench', 'DA_RollingForDays', 'DA_PatienceIsAVirtue', 'DA_WorththeWaitII', 'DA_CaretakersAlly', 'DA_CalculatedLoss'],
 'fast': ['DA_EpicRolldown', 'DA_KnowledgeDownload', 'DA_ExplosiveGrowth', 'DA_PatientStudy', 'DA_TimeSkip', 'DA_SlamminPlus'],
 'emblem': ['DA_SpreadingRoots', 'DA_TheTraitTree', 'DA_BranchingOut', 'DA_BranchingOutPlus'],
 'ad': ['DA_SwordSmith1', 'DA_Swordsmith', 'DA_CarveAPath'],
 'ap': ['DA_StaffSmith1', 'DA_Staffsmith', 'DA_CasterApprentice', 'DA_FlowingTears'],
}
flowAug = {k: [A_(a) for a in v if a in A] for k, v in FLOW_AUG.items()}
expert = {t['label']: [A_(x['id']) for x in t['content'] if x['id'] in A][:40] for t in tiers if t['label'] in ('S',)}

# unit details for hover cards, and trait breakpoints for early boards
def num(v, fmt):
    if fmt in ('p', 'percent', 'P'): v = v * 100
    r = round(v, 1); r = int(r) if r == int(r) else r
    return f'{r}%' if fmt in ('p', 'percent', 'P') else str(r)
def by_star(vals, fmt):
    vs = [num(v, fmt) for v in vals[:3]]
    return vs[0] if len(set(vs)) == 1 else '/'.join(vs)
def ability_text(u):
    ab = u.get('ability') or {}
    attr = ab.get('attributeValues') or u.get('attributeValues') or {}
    curve = u.get('curveValues') or {}
    def attr_sub(m):
        k = re.search(r'attributeI[dD]="([^"]+)"', m.group(0))
        v = attr.get(k.group(1)) if k else None
        fmt = re.search(r'format="([^"]+)"', m.group(0))
        return by_star(v, fmt.group(1) if fmt else '') if v else '—'
    def curve_sub(m):
        row = re.search(r'row="([^"]+)"', m.group(0)); fmt = re.search(r'format="([^"]+)"', m.group(0))
        v = curve.get(row.group(1)) if row else None
        if not v: return '—'
        step = lambda star: [y for x, y in v if x <= star][-1]  # step table keyed by star level
        return by_star([step(1), step(2), step(3)], fmt.group(1) if fmt else '')
    s = ab.get('desc') or ''
    s = re.sub(r'<TFTAttribute[^>]*/>', attr_sub, s)
    s = re.sub(r'<TFTCurveTable[^>]*/>', curve_sub, s)
    s = re.sub(r'<br\s*/?>', '\n', s)
    s = re.sub(r'<[^>]+>', '', s)
    s = re.sub(r'[ \t]+', ' ', s)
    s = re.sub(r'\s*[(（][^()（）]*—[^()（）]*[)）]|\s*現在のボーナス: 魔力—', '', s)  # in-game counters ("current stacks: ...") have no value here
    s = s.replace('ミサイルを—発', 'ミサイルを複数発').replace('剣を—本', '剣を複数本').replace('耐久力—の', '').replace('に—の魔法ダメージ', 'に魔法ダメージ').replace('—マナ', 'マナ')
    return re.sub(r'\n\s*\n+', '\n', s.replace('\r', '')).strip()
# hand-written comps taken off the sheet stay readable: tools/retired.json keeps each as it was on its last day.
# Added automatically, newest first: a comp whose id left comps.json since the last data.js, and a final-board type
# (META 'forms') that a comp still on the sheet no longer has. A comp taken off twice is recorded twice; the page shows the newest.
RETIRED = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'retired.json')
ret = json.load(open(RETIRED, encoding='utf-8')) if os.path.exists(RETIRED) else {'comps': []}
# old id -> new id of the comps still on the sheet after MetaTFT renumbered them
now_id = rules.renumbered()
moved = {old: new for old, new in now_id.items() if new in META}
now_boards = {c['id']: [{u['id'] for u in f['board']} for f in c['forms'] or [c]] for c in comps}

def on_sheet(base_id, board):  # 3+ different units = another type, as for FORMS in build_data.py
    return any(len({u['id'] for u in board} - b) < 3 for b in now_boards.get(base_id, []))

def type_entry(c, f):  # a dropped type as a page of its own; its stats are those of the whole comp
    return {**c, **f, 'id': f"{c['id']}-{f['label']}", 'typeOf': c['id'], 'title': f"{c['title']}({f['label']})", 'forms': [], 'fork': None}

if prev:
    gone = [c for c in prev.get('comps', []) if c['id'] not in now_boards and c['id'] not in moved]
    gone += [type_entry(c, f) for c in prev.get('comps', []) if c['id'] in now_boards for f in c['forms'] if not on_sheet(c['id'], f['board'])]
    kept = {(r['comp']['id'], r['asOf']) for r in ret['comps']}  # a rerun after a failed update must not add it again
    gone = [c for c in gone if (c['id'], prev['meta']['days']) not in kept]
    for c in reversed(gone):
        ret['comps'].insert(0, {'retired': datetime.date.today().isoformat(), 'asOf': prev['meta']['days'], 'comp': c})
        print('retired', c['id'], c['title'])
    if gone:
        json.dump(ret, open(RETIRED, 'w', encoding='utf-8', newline=''), ensure_ascii=False, indent=1)

def old_plan(c):  # before 2026-12-07 a plan was one string; the page now wants [[stage, text]]
    return [['動き方', c['plan']]] if isinstance(c.get('plan'), str) else c.get('plan', [])
retired = []
for r in ret['comps']:
    c = r['comp']
    if c['id'] in now_boards or c['id'] in moved or on_sheet(c.get('typeOf'), c['board']):  # picked again: it is on the sheet, not in the archive
        continue
    # taken off more than once, also under the id from before a renumbering: the newest record is shown
    if any(x['now'] == now_id.get(c['id'], c['id']) for x in retired):
        continue
    retired.append({**c, 'plan': old_plan(c), 'forms': [{**f, **({'plan': old_plan(f)} if 'plan' in f else {})} for f in c.get('forms', [])],
                    'retired': r['retired'], 'asOf': r['asOf'], 'now': now_id.get(c['id'], c['id'])})

def add_units(x):  # units on an archived page still get hover cards (TFT.units is built from the champion icons)
    if isinstance(x, dict):
        if x.get('id') in U and 'cost' in x: icons.add(('champions', x['id']))
        for v in x.values(): add_units(v)
    elif isinstance(x, list):
        for v in x: add_units(v)
add_units(retired)

# emblems and artifacts with a high 1st-place rate in each comp, also the comps off the sheet (fetch.py special_items)
SPECIAL_MIN_N, SPECIAL_MIN_WIN = 200, 15
special, special_items = {}, {}
try:
    sp = json.load(open(base + '/mt/special.json', encoding='utf-8'))
except FileNotFoundError:  # optional in fetch.py: the flow tab then works from the usage lists alone
    sp = {}
for cid, x in sp.items():
    rows = [[k, v['n'], v['win']] for k, v in x['items'].items() if k in I and v['n'] >= SPECIAL_MIN_N and v['win'] >= SPECIAL_MIN_WIN]
    special[cid] = sorted(rows, key=lambda r: -r[2])
    for k, *_ in rows: special_items[k] = I_(k)

def collab_file(name):
    # written by hand-run tools once per patch: comp ids from before a renumbering become today's
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), name), encoding='utf-8') as f:
        return json.loads(re.sub(r'"(4\d{5})"', lambda m: f'"{now_id.get(m[1], m[1])}"', f.read()))

# Collab groups and where they land (tools/collab.py, run by hand once per patch)
col = collab_file('collab.json')
collab = {'date': col['date'], 'patch': col['patch'], 'overall': col['overall'],
          'units': {u: U_(u) | {'early': col['early'].get(u)} for g in col['groups'] for u in g['units']},
          'groups': [{'units': g['units'], 'land': [x | {'title': comp_title(x['id']),
                                                        'board': [U_(u) for u in x['board']]} for x in g['land'] if x['id'] in cdet and 'HeroAugment' not in cdet[x['id']]['name_string']]} for g in col['groups']]}

# Collab landing comps: Sona + 2 champions of the group (tools/collab_boards.py)
cc = collab_file('collab_comps.json')
SONA_ORIGINS = {'DA_Heartsteel19', 'DA_IonicSpark19', 'DA_KDA19', 'DA_Pentakill19', 'DA_TrueDamage19'}  # she takes one of these

def collab_traits(x):
    have = {}
    for u in x['units']:
        for t in U[u].get('traitApiNames') or []: have[t] = have.get(t, 0) + (u != 'DA_Sona19')
    out, emblems = [], []
    for k in x['traits']:
        t, _, lv = k.rpartition('_')
        mins = sorted({e['minUnits'] for e in T[t]['effects'] if e.get('minUnits')}) if t in T else []
        if not mins or t == 'DA_Collab19' or int(lv) > len(mins) or mins[int(lv) - 1] < 2: continue
        need = mins[int(lv) - 1]
        out.append(T_({'id': t, 'name': T[t]['name'], 'bp': need}))
        # K/DA counts star levels, not units; one unit short of Sona's origins is Sona herself
        if t != 'DA_KDA19' and need - have.get(t, 0) > (t in SONA_ORIGINS): emblems.append(T[t]['name'])
    return {'traits': sorted(out, key=lambda t: -t['bp']), 'emblems': emblems}

# how to get there, per landing comp and group (tools/collab_flow.py)
flow = collab_file('collab_flow.json')
MEMBER_BONUS = 4   # win-rate points one more Collab champion is worth when picking an early board (a judgement, not a statistic)
EARLY_COST = {'4': 2, '5': 3, '6': 3, '7': 4}  # the dearest champion a shop at that level gives often enough to plan on

def sona_band(x):
    """The band that completes a breakpoint of the board. bp = units with Sona; sure = the boards show that breakpoint active.
    When no other band is proven and K/DA is active, K/DA is the likely one (it counts star levels, so units do not tell)."""
    have = {}
    for u in x['units']:
        for t in U[u].get('traitApiNames') or []:
            if u != 'DA_Sona19': have[t] = have.get(t, 0) + 1
    active = {k.rpartition('_')[0]: int(k.rpartition('_')[2]) for k in x['traits']}
    best = []
    for t in SONA_ORIGINS - {'DA_KDA19'}:
        mins = sorted({e['minUnits'] for e in T[t]['effects'] if e.get('minUnits')})
        n = have.get(t, 0)
        if n + 1 in mins: best.append((active.get(t, 0) > mins.index(n + 1), n + 1, t))
    sure, n, t = max(best, default=(False, 0, None))
    if not sure and 'DA_KDA19' in active: return {**T_({'id': 'DA_KDA19', 'name': T['DA_KDA19']['name']}), 'bp': None, 'sure': False}
    if not t: return None
    return {**T_({'id': t, 'name': T[t]['name']}), 'bp': n, 'sure': sure}

def collab_flow(x, g):
    f, gs = flow['comps'][x['id']], set(g['units'])
    at = {str(lv): when for lv, when in f['levels']}
    strength = lambda u: -((col['early'].get(u) or {}).get('win') or 0)
    steps = []
    for lv, boards in f['early'].items():
        if not boards: continue
        err = lambda b: (b['win'] * (100 - b['win']) / b['n']) ** 0.5
        b = max(boards, key=lambda b: b['win'] - err(b) + MEMBER_BONUS * min(3, len(gs & set(b['units']))))
        inn = gs & set(b['units'])
        add = sorted((u for u in gs - inn if U[u]['cost'] <= EARLY_COST[lv]), key=lambda u: (strength(u), U[u]['cost'], u))[:max(0, 3 - len(inn))]
        steps.append({'lv': lv, 'units': [U_(u) for u in b['units']], 'win': round(b['win']), 'n': b['n'], 'in': len(inn), 'add': [U_(u) for u in add]})
    early = {s['lv']: {'units': [u['id'] for u in s['units']]} for s in steps}
    builds = [h for h in x['holders'] if h['unit'] != 'DA_Sona19']
    return {'at': at, 'roll': f['roll'], 'steps': steps, 'band': sona_band(x), 'pairs': x['pairs'],
            'early': progress_items({'early': early}, builds) if early else []}

# is a board with Sona better than the same comp's other games that got to Lv10? [comps where it is not, comps compared]
sona_row = {}
for land in cc['groups']:
    for x in land:
        if flow['comps'][x['id']]['lv10']:
            r = sona_row.setdefault(x['id'], [0, 0]); r[0] += x['n']; r[1] += x['n'] * x['avg']
collab['sonaCheck'] = [sum(s / n >= flow['comps'][k]['lv10']['avg'] for k, (n, s) in sona_row.items()), len(sona_row)]
collab |= {'sona': [{'items': [I_(i) for i in s['items']], 'n': s['n'], 'avg': s['avg'], 'win': s['win']} for s in flow['sona']]}
collab |= {'five': cc['five'], 'fiveSona': cc['fiveSona'], 'compDate': cc['date']}
for g, land in zip(collab['groups'], cc['groups']):
    g['comps'] = [{'id': x['id'], 'title': comp_title(x['id']) + ' + ソナ',
                   'n': x['n'], 'avg': x['avg'], 'win': x['win'], 'base': rules.fstat(em[x['id']]), 'lv10': flow['comps'][x['id']]['lv10'],
                   'units': [U_(u) for u in x['units']], 'has': x['has'],
                   'holders': [{'unit': U_(h['unit']), 'items': [I_(i) for i in h['items']]} for h in x['holders'] if h['n'] >= 10] or
                              [{'unit': U_(h['unit']), 'items': [I_(i) for i in h['items']]} for h in x['holders'][:1]],
                   'mid': [U_(u) for u in x['mid'] or []], 'code': planner_code(x['units']), **collab_traits(x), 'flow': collab_flow(x, g)}
                  # in the order of the comp's usual place: the places with Sona come only from games that lasted to Lv10
                  for x in sorted(land, key=lambda x: rules.fstat(em[x['id']])['avg'] if x['id'] in em else 9) if x['id'] in cdet and x['id'] in em]

units_info, traits_info = {}, {}
for kind, a in sorted(icons):
    if kind != 'champions' or a not in U: continue
    u = U[a]; st = u.get('stats') or {}
    tl = [t for t in (u.get('traitApiNames') or []) if t in T]
    for t in tl:
        tt = T[t]
        # unique (one-unit) traits and traits without a unit-count breakpoint are active with 1 unit
        bps = [1] if tt.get('type') == 'unique' else sorted({e['minUnits'] for e in tt['effects'] if e.get('minUnits')}) or [1]
        star = any('icon.Star' in (e.get('desc') or '') for e in tt['effects'])
        traits_info[t] = {'name': tt['name'], 'bps': bps, 'star': star}
    units_info[a] = {'name': u['name'], 'cost': u['cost'], 'unlock': U_(a)['unlock'], 'traits': [{'id': t, 'name': T[t]['name']} for t in tl],
                     'role': ja['roles'].get(u.get('role'), ''),
                     'hp': st.get('hp'), 'ad': st.get('damage'), 'as': st.get('attackSpeed'), 'range': st.get('range'),
                     'mana': f"{st.get('initialMana', 0)}/{st.get('mana', 0)}",
                     'ab': (u.get('ability') or {}).get('name', ''), 'desc': ability_text(u)}
for t in list(traits_info): icons.add(('traits', t))

main_stats = json.load(open(base + '/mt/comps_stats_emerald.json', encoding='utf-8'))
main_total = {r['cluster']: r for r in main_stats['results']}['']['places'][0]  # the '' row is all boards
# fetched date and the 3-day window come from the dump itself (MetaTFT 'updated' = ms since epoch)
STAT_DAYS = 3  # same as days= in the comps_stats URL (README)
fetched = datetime.datetime.fromtimestamp(main_stats['updated'] / 1000)
from_ = fetched - datetime.timedelta(days=STAT_DAYS)
days_label = f'{from_.month}/{from_.day}〜{fetched.month}/{fetched.day}(約{STAT_DAYS}日)'
data = {'meta': {'patch': json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'comps.json'), encoding='utf-8'))['patch'], 'set': 'Set 19「Prismatic Tour」', 'fetched': fetched.strftime('%Y-%m-%d'),
                 'rank': 'エメラルド以上', 'boards': main_total, 'boardsGold': gold['']['places'][0], 'days': days_label,
                 'rule': {'n': rules.MIN_N, 'avg': rules.MAX_AVG, 'win': rules.MIN_WIN, 'pick': rules.OFF_MAX_PICK}},
        'comps': comps, 'autoComps': auto_comps, 'components': components, 'recipes': recipes, 'use': use,
        'flowAug': flowAug, 'earlyStrong': early_strong, 'heroes': heroes, 'renumbered': now_id, 'offmeta': offmeta, 'retired': retired, 'special': special, 'specialItems': special_items, 'collab': collab, 'expertS': expert.get('S', []), 'units': units_info, 'traits': traits_info}
open(out_js, 'w', encoding='utf-8').write('window.TFT=' + json.dumps(data, ensure_ascii=False) + ';\n')
open(out_icons, 'w', encoding='utf-8').write('\n'.join(f'{k} {v}' for k, v in sorted(icons)))
print('comps', len(comps), '+ auto', len(auto_comps), 'icons', len(icons), 'recipes', len(recipes))
for o in offmeta: print('offmeta', o['title'], o['stats'], 'gold', o['statsGold']['avg'])
for c in comps:
    print(c['title'], c['stats'], [u['name'] + ('*' if u['unlock'] else '') for u in c['board']])
