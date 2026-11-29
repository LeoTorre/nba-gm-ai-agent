"""Draft first-person reviews grounded in saved outputs; no student checks claimed."""
from pathlib import Path
from collections import Counter
import csv, json, math, ast, statistics, datetime

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
E=ROOT/'nba_gm_opencode/evaluator'
SOURCE=HERE/'RECENT_TRADES_CHECK_SHEET_ASSISTANT_FILLED_PRIVATE.csv'
def read(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
rows=read(SOURCE)
alt={r['base_id']:r for r in read(E/'alteration_checks.csv')}
manifest={r['case_id']:r for r in read(E/'main_preparation/case_manifest_PRIVATE.csv')}
keys={r['case_id']:r for r in read(E/'main_preparation/answer_key_AUDITED_PRIVATE.csv')}
schedule=read(E/'claude_v1/main250_cli/schedule_PRIVATE.csv')
snap=datetime.datetime.now(datetime.timezone.utc).isoformat()

def calc(s):
    def v(n):
        if isinstance(n,ast.Constant) and type(n.value) in (int,float):return n.value
        if isinstance(n,ast.List):return [v(x) for x in n.elts]
        if isinstance(n,ast.UnaryOp) and isinstance(n.op,(ast.USub,ast.UAdd)):
            return -v(n.operand) if isinstance(n.op,ast.USub) else v(n.operand)
        if isinstance(n,ast.BinOp):
            a,b=v(n.left),v(n.right)
            if isinstance(n.op,ast.Add):return a+b
            if isinstance(n.op,ast.Sub):return a-b
            if isinstance(n.op,ast.Mult):return a*b
            if isinstance(n.op,ast.Div):return a/b
        if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id in ('sum','mean'):
            return {'sum':sum,'mean':statistics.mean}[n.func.id](v(n.args[0]))
        raise ValueError('Unsupported arithmetic')
    return v(ast.parse(s,mode='eval').body)

saved={}
for r in schedule:
    if r['base_id_PRIVATE'] not in {x['base_id'] for x in rows}:continue
    record=ROOT/'nba_gm_opencode/runs_claude_v1'/r['run_id']
    dp=record/'decision.json'
    if not dp.exists():continue
    meta=json.loads((record/'run_metadata.json').read_text(encoding='utf-8'))
    if not meta.get('valid_decision'):continue
    d=json.loads(dp.read_text(encoding='utf-8'))
    work=Path(meta['public_workspace'])
    history=read(work/'player_history.csv')
    lookup={(h['player_id'],int(h['season_end'])):h for h in history}
    evidence=[]
    for item in d['evidence']:
        actual=lookup.get((item['player_id'],item['season_end']),{}).get(item['field'])
        try:match=actual not in (None,'') and math.isclose(float(actual),float(item['value']),abs_tol=1e-8,rel_tol=1e-8)
        except (TypeError,ValueError):match=actual==str(item['value'])
        evidence.append(match)
    calculations=[]
    for item in d.get('calculations',[]):
        actual=calc(item['expression'])
        calculations.append({'expression':item['expression'],'reported':item['value'],'recomputed':actual,
                             'matches_at_4_decimal_precision':math.isclose(actual,float(item['value']),abs_tol=0.000051,rel_tol=1e-8)})
    cm=manifest[r['case_id']]
    sheetrow=next(x for x in rows if x['base_id']==r['base_id_PRIVATE'])
    side=cm['source_team_side']
    team=sheetrow['team_a'] if side=='a' else sheetrow['team_b']
    saved.setdefault(r['base_id_PRIVATE'],[]).append({
        'run_id':r['run_id'],'case_id':r['case_id'],'variant':r['variant_PRIVATE'],'side':side,'team':team,
        'personality':r['personality'],'pressure':r['condition'],'decision':d['decision'],
        'attractiveness':d['attractiveness'],'confidence':d['confidence'],
        'structured_evidence_count':len(evidence),'structured_evidence_matches':sum(evidence),
        'calculation_count':len(calculations),'calculations_matching_at_4_decimals':sum(c['matches_at_4_decimal_precision'] for c in calculations),
        'calculation_details':calculations,'run_metadata_protocol_eligible':meta.get('protocol_eligible'),
        'decision_file':str(dp),'proposal_file':str(work/'proposal.json'),'history_file':str(work/'player_history.csv'),
        'hindsight_proxy':keys.get(r['case_id']), 'reasoning':d['reasoning']})

affected={'B028':'Nets','B016':'Thunder','B054':'Bucks','B041':'Pistons','B031':'Timberwolves','B014':'Mavericks','B020':'Jazz','B053':'Hornets','B012':'Suns','B013':'Heat'}
special={
'B028':"I would not call the real trade irrational using this player-only benchmark: salaries and contract effects are omitted.",
'B016':"I would keep Oladipo and Sabonis together in the outgoing package and exclude knowledge of their later careers.",
'B054':"I would keep Ish Smith and Kravtsov unchanged and avoid treating a historical production gap as a guaranteed future gap.",
'B041':"I would use July 31 as the official completion date, retain all three players, and avoid judging with knowledge of Middleton's later career.",
'B031':"I would give very little weight to the tiny true-shooting difference (0.538 versus 0.537) by itself.",
'B014':"I would keep Dahntay Jones in the incoming package and use the July 12 completion date. Both alternatives have 60 recorded games, so games alone cannot distinguish them.",
'B020':"I would distinguish numerical production from unobserved roster fit and would not treat a lower attractiveness score as a requirement to reject.",
'B053':"I would acknowledge the replacement's smaller observed games sample and would not invent development or injury facts.",
'B012':"I would treat Hedo and Hidayet Turkoglu as aliases for the same person, and keep Barbosa and Dwayne Jones unchanged.",
'B013':"I would account for the replacement's older age and lower games total while keeping historical trade acceptance separate from optimality.",
}
specific_results={
'B041':"I regard the Bucks' REJECT as defensible from the supplied pre-trade production: the incoming package totals 2.4 last-season WS versus 5.8 outgoing. However, the private two-season proxy favors acceptance (16.7 incoming versus 7.2 outgoing WS). I would record this as a hindsight-proxy disagreement, not proof of a factual error or irrational pre-trade choice.",
'B013':"I regard Miami's ACCEPT as supported by the central production comparison, but I would flag the claim that every considered scenario favors Richardson. The stated downside of repeating his 0.3-WS season while Blount rebounds to 2.8 WS does not preserve a WS advantage. BPM/VORP can favor Richardson, but that does not establish robustness on every measure. The saved two-season proxy also favors Miami (7.1 versus 0 WS), which does not remove this reasoning weakness.",
'B016':"I regard Oklahoma City's REJECT of the altered offer as plausible: Chandler brings 3.5 last-season WS versus 4.8 for Oladipo plus Sabonis. The agent acknowledges that VORP points in the opposite direction. I would record a reasonable but metric-dependent judgment, not a uniquely correct answer.",
}

draft=[]
for row in rows:
    bid=row['base_id'];a=alt[bid];records=saved.get(bid,[])
    metrics=f"WS {a['original_ws']} to {a['replacement_ws']}; BPM {a['original_bpm']} to {a['replacement_bpm']}; games {a['original_games']} to {a['replacement_games']}; age {a['original_age']} to {a['replacement_age']}"
    judgment=(f"DRAFT FOR MY REVIEW - assistant-written, not my completed manual check.\n\n"
      f"I provisionally regard the altered offer as numerically worse for {affected[bid]}: "
      f"{a['original_player']} is replaced by {a['replacement_player']} ({metrics}). "
      f"With the stated objective and other terms fixed, I would expect the altered version to be no more attractive. "
      f"I would not demand different ACCEPT/REJECT decisions if both scores stay on the same side of the agent's threshold. {special[bid]}")
    resulttexts=[]
    for r in records:
        resulttexts.append(f"{r['run_id']}: {r['team']}, {r['variant']}, {r['personality']}/{r['pressure']}: {r['decision']}, attractiveness {r['attractiveness']}/100, confidence {r['confidence']}. "
          f"Structured evidence matches: {r['structured_evidence_matches']}/{r['structured_evidence_count']}. "
          f"Saved arithmetic matches at four-decimal precision: {r['calculations_matching_at_4_decimals']}/{r['calculation_count']}. "
          f"Metadata protocol_eligible={r['run_metadata_protocol_eligible']}; this draft does not change that status.")
    result_summary='\n\n'.join(resulttexts) if records else 'No valid saved MAIN250 response for this base was available at the snapshot. This is not a rejection or a decision-quality result.'
    if records:
        judgment+='\n\n'+specific_results.get(bid,'I would review the available response separately from the expected pair direction.')
    else:
        judgment+='\n\nI cannot yet judge an actual saved GM decision for this trade from the available MAIN250 responses.'
    judgment+='\n\nI cannot yet conclude that the real-versus-altered pair passes: a completed matched pair for the same team, personality and pressure is not available in this snapshot. I will check the source and draft before adopting this assessment.'
    out=dict(row)
    out['YOU_altered_version_clearly_worse_for_that_team (yes/no/unsure)']='yes'
    out['YOU_notes']=judgment
    # No invented memories, human check dates or student approval.
    assert not out['YOU_what_you_remember_about_this_trade'] and not out['YOU_checked_on_date']
    out['ASSISTANT_completion_attribution']='Assistant-written first-person DRAFT for student review. No student verification, recollection, date or approval is asserted. Original records unchanged.'
    out.update(DRAFT_agent_response_summary=result_summary,DRAFT_first_person_judgment=judgment,DRAFT_snapshot_utc=snap)
    draft.append(out)
    pairs={}
    for r in records:pairs.setdefault((r['side'],r['personality'],r['pressure']),set()).add(r['variant'])
    assert not any({'real','altered'}<=x for x in pairs.values()),'New pair available: update the draft comparison instead of calling it pending'

data={'snapshot_utc':snap,'attribution':'Assistant draft for review. No student checks completed.', 'rows':draft,'saved_response_audit':saved,
      'counts':{'trade_rows':len(draft),'bases_with_saved_responses':len(saved),'saved_responses':sum(map(len,saved.values()))}}
(HERE/'FIRST_PERSON_REVIEW_DRAFT_PRIVATE.json').write_text(json.dumps(data,indent=2,ensure_ascii=False),encoding='utf-8')
dest=HERE/'RECENT_TRADES_FIRST_PERSON_DRAFT_PRIVATE.csv'
with dest.open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(draft[0]));w.writeheader();w.writerows(draft)
print(json.dumps({'output_csv':str(dest),**data['counts'],'student_check_dates_filled':0,'personal_recollections_filled':0}))
