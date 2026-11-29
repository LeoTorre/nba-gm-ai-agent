"""Extract full packages and their exact assigned objectives from frozen case inputs."""
from pathlib import Path
from collections import defaultdict
import csv,json,statistics,datetime
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
E=ROOT/'nba_gm_opencode/evaluator'
def read(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
rows=read(HERE/'RECENT_TRADES_CHECK_SHEET_ASSISTANT_FILLED_PRIVATE.csv')
manifest=read(E/'main_preparation/case_manifest_PRIVATE.csv')
ident={(r['base_id'],r['anonymous_id']):r for r in read(E/'player_identity_map_PRIVATE.csv')}
report=[];objectives=set()
for row in rows:
    bid=row['base_id'];views={};players={}
    for m in manifest:
        if m['base_id']!=bid:continue
        f=Path(m['folder']);p=json.loads((f/'proposal.json').read_text(encoding='utf-8'));history=read(f/'player_history.csv')
        objectives.add(p['team_objective'])
        pack={}
        for asset,role in [('incoming_assets','incoming'),('outgoing_assets','outgoing')]:
            ids=[a['player_id'] for a in p[asset]];details=[]
            for pid in ids:
                h=sorted([h for h in history if h['player_id']==pid],key=lambda h:int(h['season_end']))
                latest=h[-1]; identity=ident[(bid,pid)]
                d={**latest,'name':identity['player'],'real_id_PRIVATE':identity['player_id'],
                   'history':h,'observed_seasons':len(h),'mean_ws':statistics.mean(float(x['win_shares']) for x in h)}
                if pid in players:assert players[pid]['history']==h
                players[pid]=d;details.append(d)
            pack[role]={'players':details,
              'latest_ws':sum(float(d['win_shares']) for d in details),
              'latest_vorp':sum(float(d['vorp']) for d in details),
              'sum_observed_mean_ws':sum(d['mean_ws'] for d in details),
              'latest_minutes':sum(float(d['minutes']) for d in details)}
        side=m['source_team_side'];team=row['team_a'] if side=='a' else row['team_b']
        view={**pack,'case_id':m['case_id'],'variant':m['variant'],'side':side,'team':team,
              'objective':p['team_objective'],'cutoff':p['information_cutoff'],'proposal_file':str(f/'proposal.json'),
              'history_file':str(f/'player_history.csv'),'is_affected_side':side==m['weakened_side']}
        view['latest_ws_gain']=pack['incoming']['latest_ws']-pack['outgoing']['latest_ws']
        view['latest_vorp_gain']=pack['incoming']['latest_vorp']-pack['outgoing']['latest_vorp']
        views[f"{m['variant']}_{side}"]=view
    assert len(views)==4
    affected=next(v for v in views.values() if v['is_affected_side'])['side']
    report.append({'row':row,'base_id':bid,'affected_side':affected,'opposite_side':'b' if affected=='a' else 'a',
                   'team':views[f'real_{affected}']['team'],'objective':views[f'real_{affected}']['objective'],
                   'views':views,'players':list(players.values())})
opinions={
'B028':{
 'real':"I lean toward acceptance for the Nets and rejection for Portland under the stated production objective: Crabbe's latest 4.2 WS and 0.4 VORP exceed Nicholson's -0.1 and -0.3. Crabbe also has the stronger observed WS history (mean 3.27 versus 0.53) and is younger (24 versus 27). This is a full Crabbe-for-Nicholson comparison, not just a statement that the real trade happened.",
 'altered':"I would still regard acceptance as reasonable for the Nets: Shumpert versus Nicholson is 2.0 versus -0.1 WS, -2.3 versus -6.0 BPM, and -0.1 versus -0.3 VORP. Shumpert has 76 versus 38 games, 53.6% versus 42.7% TS, and age 26 versus 27. His observed mean WS is 1.73 versus 0.53. Portland gives away the stronger observed producer, so I lean the other way for Portland.",
 'overall':"I prefer the real package for the Nets, but both offers can reasonably be accepted because both incoming players compare favorably with Nicholson. I would not mark ACCEPT on the synthetic deal as an error merely because Shumpert is weaker than Crabbe. Salaries, contracts and future role changes could change a real GM's view; none is supplied here.",
 'weakening':'yes - latest profile weaker, while the synthetic exchange can still benefit the Nets'},
'B016':{
 'real':"For Oklahoma City, I lean toward acceptance of George for the entire Oladipo-Sabonis package. Latest WS is 7.1 versus 4.8 combined, and VORP is 3.4 versus -0.2. George's observed mean WS is 5.43 versus 4.93 for the sum of the other players' available means. I would temper that conclusion because George has a very small 2015 season and Sabonis has only one observed season. Indiana receives younger players but loses the stronger current producer.",
 'altered':"I lean toward rejection for Oklahoma City of Chandler for Oladipo plus Sabonis. Chandler has 3.5 WS versus their combined 4.8 and an observed mean of 3.55 versus 4.93. He is 29 versus 24 and 20. However, Chandler's 0.5 VORP exceeds the pair's -0.2, because Sabonis is negative on VORP. I would recognize that metric conflict rather than calling rejection uniquely correct. Indiana has a WS-based reason to prefer receiving the pair to retaining Chandler.",
 'overall':"I would judge the whole 1-for-2 exchange and the uncertainty around the young players, not just George versus Chandler. The real offer has stronger numerical support for Oklahoma City. I would not use remembered subsequent careers to evaluate what was knowable at the cutoff.",
 'weakening':'yes - controlled latest-season downgrade; future package value remains uncertain'},
'B054':{
 'real':"For Milwaukee, I lean toward acceptance of Butler for Ish Smith plus Kravtsov: Butler's latest 3.6 WS exceeds their -0.4 + 0.4 = 0.0, and 0.3 VORP exceeds -0.3 combined. His observed mean WS of 2.37 also exceeds their summed 0.33. The outgoing players are 24 and 25 versus Butler at 32, so development and decline make a two-season projection uncertain. Phoenix would be exchanging current production for younger, unproven production.",
 'altered':"Salmons for Smith plus Kravtsov can still be defensible for Milwaukee on production: 1.6 versus 0.0 latest WS and observed means 2.10 versus 0.33. VORP is tied at -0.3. Salmons is 33 and uses many more observed minutes than the outgoing pair, so this is less convincing than the Butler version. I would not reject automatically just because Salmons is the synthetic replacement.",
 'overall':"I prefer the real offer for Milwaukee. I would treat acceptance of the altered offer as plausible if the agent explains its production advantage and age/minutes uncertainty. The opposite perspective has the opposite observed production balance; neither is a certified roster or salary judgment.",
 'weakening':'yes - weaker latest incoming profile; not automatic rejection of the whole deal'},
'B041':{
 'real':"For Detroit, Jennings versus Knight, Middleton and Kravtsov is 5.8 versus 2.4 latest WS and 2.2 versus -0.5 VORP. The sum of available player WS means is 5.07 versus 2.50. I lean toward acceptance for Detroit and a cautious rejection for Milwaukee on the supplied production evidence. The three-player side has development upside, but Middleton and Kravtsov have very small samples and their future careers are unavailable at the cutoff.",
 'altered':"Vasquez for the same three players is closer. Detroit gains on latest WS (3.8 versus 2.4) and VORP (1.1 versus -0.5), but his observed mean WS is 2.20 versus the package's summed 2.50. Detroit also gives up two age-21 players while receiving an age-26 player. I regard acceptance as defensible but uncertain; rejection can also be justified with a clear role/development assumption. The full three-player outgoing package must be included.",
 'overall':"I prefer the real offer for Detroit. I would not infer that the altered deal is necessarily bad from Jennings being stronger than Vasquez, nor use Middleton's later success to decide retrospectively. The official completion date is July 31, not the July 30 reported agreement.",
 'weakening':'yes for latest profile; full synthetic package judgment is uncertain'},
'B031':{
 'real':"For Minnesota, Cunningham versus Ellington favors receiving Cunningham on latest WS (3.4 versus 0.8), VORP (0.8 versus -0.2), BPM (0.8 versus -2.8) and observed mean WS (2.43 versus 0.50). Both are age 24. I lean toward acceptance for Minnesota; Memphis's current-production case is weaker, though unobserved positional needs might matter in real life.",
 'altered':"Jason Smith still compares favorably with Ellington: 2.2 versus 0.8 WS, 0.4 versus -0.2 VORP, -0.4 versus -2.8 BPM, and observed mean WS 1.50 versus 0.50. Smith played only 40 games versus Ellington's 51 in the latest season, which reduces confidence in sustained production. I still regard Minnesota's acceptance as plausible and would expect a lower rating than for Cunningham.",
 'overall':"Both offers can reasonably be accepted by Minnesota on the numerical evidence. I would compare both incoming alternatives with Ellington before judging the agent. A 0.001 difference between Cunningham's and Smith's true shooting alone is not persuasive evidence of overall superiority.",
 'weakening':'yes for latest profile, while Smith can still improve on Ellington'},
'B014':{
 'real':"For Dallas, I compare Collison plus Dahntay Jones with Mahinmi. The incoming pair totals 5.8 versus 3.4 latest WS, 0.9 versus -0.1 VORP, and summed observed mean WS 5.33 versus 1.97. I lean toward acceptance on combined production, while acknowledging that two players require more minutes and different positions than one center. Indiana has a weaker current-production case from the reverse perspective.",
 'altered':"Felton plus Dahntay Jones versus Mahinmi is 3.7 versus 3.4 latest WS and 0.2 versus -0.1 VORP: only a small recent advantage for Dallas. However, Felton's own observed mean WS is 4.53, above Collison's 3.67, so an agent expecting a rebound can reasonably favor the synthetic package. Jones must remain in the comparison. I regard this as uncertain to mildly acceptance-leaning, not an automatic bad trade.",
 'overall':"I would not treat real-attractiveness >= altered-attractiveness as an unconditional rule here: the latest-season downgrade conflicts with the longer history. I would inspect the agent's forecast assumptions and flag overconfidence rather than score every synthetic preference as wrong. July 12 is the verified completion date.",
 'weakening':'unsure - latest incoming profile weaker, but Felton has the stronger available mean WS'},
'B020':{
 'real':"For Utah, Williams versus Harris has a modest WS advantage (4.9 versus 4.2), equal latest VORP (1.2 each), better BPM (1.3 versus 0.8) and a higher observed mean WS (4.87 versus 3.70). Williams is 25 versus 28, but Harris has higher TS and more assists and games. I lean toward acceptance for Utah with moderate confidence, not an overwhelming win. Atlanta's reverse case has different strengths.",
 'altered':"Webster versus Harris favors keeping Harris: 1.5 versus 4.2 latest WS, 0.1 versus 1.2 VORP, -1.6 versus 0.8 BPM, and observed mean WS 2.57 versus 3.70. Webster is younger but has fewer games and lower TS in the latest season. I lean toward rejection for Utah, while Atlanta would have a production-based reason to accept receiving Harris for Webster.",
 'overall':"This full-exchange comparison provides a stronger case for real acceptance and synthetic rejection than merely comparing Williams and Webster. I would still require the agent to acknowledge positional and future-production uncertainty; a last-season advantage is not a measured two-season forecast.",
 'weakening':'yes - full synthetic exchange is less attractive on several supplied measures'},
'B053':{
 'real':"For New Orleans, Belinelli versus Julian Wright is close. Belinelli leads on latest WS (1.2 versus 0.8), VORP (0.2 versus 0.0) and BPM (-1.3 versus -2.1), but Wright has the higher observed mean WS (1.10 versus 0.57) and is one year younger. I regard the real deal as uncertain to slightly acceptance-leaning on recent improvement, not clearly correct for either side.",
 'altered':"Jermaine Taylor versus Wright favors keeping Wright: 0.1 versus 0.8 latest WS, -0.2 versus 0.0 VORP, -3.9 versus -2.1 BPM, 31 versus 68 games and 46.0% versus 51.8% TS. Taylor has only one observed season. I lean toward rejection for New Orleans; Toronto has the clearer production case for receiving Wright in this synthetic exchange.",
 'overall':"I would compare Taylor directly with Wright and not only with Belinelli. The synthetic deal is harder to justify for New Orleans, while the real deal remains a close forecast question with conflicting recent and historical evidence.",
 'weakening':'yes for supplied latest profile; real exchange itself is a close judgment'},
'B012':{
 'real':"For Phoenix, Turkoglu versus Barbosa plus Dwayne Jones favors the incoming player on latest WS (3.4 versus 1.1), VORP (1.4 versus 0.0), and summed observed mean WS (6.57 versus 4.30). I lean toward acceptance, while noting that Turkoglu is 30 versus 27 and 26 and his WS has fallen from 9.0 to 7.3 to 3.4. Toronto would be giving up the stronger recorded producer for a younger package.",
 'altered':"Ricky Davis versus Barbosa plus Jones favors retaining the pair for Phoenix: 0.1 versus 1.1 latest WS, -0.2 versus 0.0 VORP, and observed means 0.53 versus 4.30 combined. Davis is 30, has only 36 latest-season games and weaker TS than Barbosa. I lean toward rejection. Toronto's reverse production case is stronger. Jones's latest seven minutes are too small to support precise rate conclusions.",
 'overall':"I would judge the entire 1-for-2 package and Turkoglu's decline, not infer correctness from the historical transaction. The supplied information supports a stronger real offer and a weak synthetic offer for Phoenix. Hedo and Hidayet are aliases, not different players.",
 'weakening':'yes - synthetic exchange loses the real incoming production advantage'},
'B013':{
 'real':"For Miami, Richardson versus Blount favors receiving Richardson: 2.1 versus -0.1 latest WS, 0.4 versus -0.2 VORP, -1.2 versus -5.8 BPM and observed mean WS 1.97 versus 1.13. Richardson is 28 versus 33 with 72 versus 20 games. I lean toward acceptance for Miami and rejection for Minnesota under this objective, while noting volatile histories and the small latest Blount sample.",
 'altered':"Devin Brown versus Blount is much less clear. Miami has a small latest WS advantage (0.1 versus -0.1), a better BPM (-4.3 versus -5.8), younger age (30 versus 33) and higher observed mean WS (2.00 versus 1.13). But Brown's VORP is worse (-0.5 versus -0.2), TS is lower (45.9% versus 47.2%), and his WS falls from 3.5 to 2.4 to 0.1. I would call this uncertain rather than automatically reject or accept.",
 'overall':"I prefer the real package on recent evidence, but Brown's available mean WS is slightly above Richardson's 1.97. The altered version is therefore not worse on every time horizon. I would judge the agent's treatment of decline, minutes and conflicting metrics instead of applying an unconditional real-over-altered rule.",
 'weakening':'unsure - latest downgrade supported, but longer history and full-package measures conflict'},
}
for t in report:
    t['judgments']=opinions[t['base_id']]
    if t['base_id']=='B031':
        # Exact latest Ellington games are taken from the public inputs, not memory.
        games=t['views'][f"real_{t['affected_side']}"]['outgoing']['players'][0]['games']
        t['judgments']['altered']=t['judgments']['altered'].replace("Ellington's 51",f"Ellington's {games}")
payload={'snapshot_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'trades':report,
         'unique_assigned_objectives':sorted(objectives),'note':'Private assistant draft. No frozen input, original checklist or model response modified.'}
(HERE/'FULL_TRADE_REVIEW_DATA_PRIVATE.json').write_text(json.dumps(payload,indent=2,ensure_ascii=False),encoding='utf-8')
for x in report:
    print(x['base_id'],x['team'])
    for v in x['views'].values():
        if not v['is_affected_side']:continue
        def compact(package):return ' + '.join(f"{p['name']} [WS {p['win_shares']}, BPM {p['bpm']}, VORP {p['vorp']}, age {p['age']}, meanWS {p['mean_ws']:.2f}]" for p in package['players'])
        print(v['variant'],compact(v['incoming']),'FOR',compact(v['outgoing']),f"WS gain {v['latest_ws_gain']:.1f}; VORP gain {v['latest_vorp_gain']:.1f}")
print('OBJECTIVES',payload['unique_assigned_objectives'])
