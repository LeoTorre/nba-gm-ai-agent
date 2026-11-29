"""Offline inventory, usage extraction and proposed-design evidence. No model calls."""
import csv
import hashlib
import html
import json
from pathlib import Path
import statistics

import codex_resume_20261126 as resume
from local_gm import evaluate

OUT=resume.RESULTS/'pause_review'
OUT.mkdir(parents=True,exist_ok=True)

def load(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))

def save(name,obj):
    (OUT/name).write_text(json.dumps(obj,indent=2),encoding='utf-8')

def tablefile(name,rows):
    if not rows:return
    with (OUT/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    resume.bind(False)
    pilot=[load(p) for p in sorted((resume.EXPERIMENT/'sessions').glob('*/metadata.json'))]
    practice=[load(p) for p in sorted((resume.PRACTICE/'sessions').glob('*/metadata.json'))]
    allruns=pilot+practice
    ids={m['thread_id']:m for m in allruns if m.get('thread_id')}
    usage={}
    # Read only matching run logs, extract accounting/context metadata, never copy hidden reasoning.
    for p in (Path.home()/'.codex'/'sessions').rglob('rollout-*.jsonl'):
        tid=p.stem[-36:]
        if tid not in ids:continue
        info=None;models=[];events=0
        for line in p.open(encoding='utf-8'):
            d=json.loads(line);payload=d.get('payload',{})
            if d.get('type')=='turn_context':
                model={'model':payload.get('model'),'effort':payload.get('effort')}
                if model not in models:models.append(model)
            if d.get('type')=='event_msg' and payload.get('type')=='token_count' and payload.get('info'):
                info=payload['info'];events+=1
        if info:
            usage[tid]={'run_id':ids[tid]['run_id'],'thread_id':tid,'source':str(p),
              'source_sha256':sha(p),'models':models,'token_count_events':events,
              'usage':info['total_token_usage'],
              'note':'Last cumulative token counter for this thread; cached input is included in input, reasoning output is included in output. Not allowance units or API billing.'}
    save('observed_usage_PRIVATE.json',list(usage.values()))
    inventory=[];audits=[];cards=[]
    for m in allruns:
        rid=m['run_id'];out=resume.ROOT/'runs'/('personality_'+rid)
        cap=load(out/'captured_thread.json') if (out/'captured_thread.json').exists() else None
        commands=[i for t in cap.get('turns',[]) for i in t.get('items',[]) if i['type']=='commandExecution'] if cap else []
        outputs=sum(len((c.get('output') or {}).get('text','')) for c in commands)
        commandchars=sum(len(c.get('command','')) for c in commands)
        decision=load(out/'decision.json') if (out/'decision.json').exists() else None
        finalchars=len(json.dumps(decision)) if decision else 0
        source=Path(m['public_workspace'])
        files=[{'file':n,'bytes':(source/n).stat().st_size} for n in m['input_sha256']]
        u=usage.get(m.get('thread_id'),{})
        running=bool(cap and any(t.get('status')=='inProgress' for t in cap.get('turns',[])))
        inventory.append({'run_id':rid,'kind':'practice' if rid.startswith('CP') else 'pilot',
          'status':m['status'],'completed':bool(decision),'validated':bool(m.get('valid_decision') and m.get('protocol_eligible')),
          'running':running,'pending':m['status']=='planned','thread_id':m.get('thread_id'),
          'tool_failures':len(m.get('tool_failures',[])),'failure_reason':m.get('failure_reason'),
          'evidence_contradictions':m.get('evidence_contradictions'),
          'unverifiable_evidence':m.get('unverifiable_evidence'),
          'arithmetic_contradictions':m.get('calculation_contradictions'),
          'unverifiable_calculations':m.get('unverifiable_calculations'),
          'model_log_label':';'.join(x['model'] or 'unknown' for x in u.get('models',[])),
          'input_tokens':u.get('usage',{}).get('input_tokens'),
          'cached_input_tokens':u.get('usage',{}).get('cached_input_tokens'),
          'output_tokens':u.get('usage',{}).get('output_tokens')})
        if cap:
            audits.append({'run_id':rid,'command_count':len(commands),'failed_commands':sum(c.get('status')=='failed' for c in commands),
              'command_characters':commandchars,'tool_output_characters':outputs,'response_json_characters':finalchars,
              'public_package_bytes':sum(x['bytes'] for x in files),'file_sizes':files,
              'visible_isolation_review':m.get('isolation_review'),
              'limitation':'Visible-record review only; hidden/global app context is not independently observable.'})
        if rid.startswith('CP') and decision:
            evidence=load(out/'evidence_audit.json');calculations=load(out/'calculation_audit.json')
            baseline={method:evaluate(source,method) for method in ('last_season','mean_available_3')}
            esc=lambda x:html.escape(json.dumps(x,indent=2) if not isinstance(x,str) else x)
            cards.append('<article><h2>'+rid+'</h2><p>'+esc(decision['decision'])+'; attractiveness '+str(decision['attractiveness'])+
             '; confidence '+str(decision['confidence'])+'</p><p>Schema/isolation eligible: '+str(m.get('protocol_eligible'))+
             '. Structured source contradictions: '+str(m.get('evidence_contradictions'))+
             '; arithmetic contradictions: '+str(m.get('calculation_contradictions'))+'. These checks do not certify every narrative assertion or forecast.</p>'+
             '<details><summary>Permitted proposal and original CSV</summary><pre>'+esc((source/'proposal.json').read_text(encoding='utf-8-sig'))+
             '\n'+esc((source/'player_history.csv').read_text(encoding='utf-8-sig'))+'</pre></details>'+
             '<details><summary>Observed citations against CSV</summary><pre>'+esc(evidence)+'</pre></details>'+
             '<details><summary>Recomputed arithmetic and scenario assumptions</summary><pre>'+esc(calculations)+'</pre></details>'+
             '<details><summary>Numerical baselines (not model verdicts or truth)</summary><pre>'+esc(baseline)+'</pre></details>'+
             '<details><summary>Genuine saved response</summary><pre>'+esc(decision)+'</pre></details>'+
             '<details><summary>Tool failures, isolation and token accounting</summary><pre>'+esc({'tool_failures':m.get('tool_failures'),
                'isolation':m.get('isolation_review'),'usage':u})+'</pre></details></article>')
    tablefile('completion_snapshot.csv',inventory);save('setup_audit_PRIVATE.json',audits)
    save('preserved_incomplete_attempts.json',[{k:m.get(k) for k in ('run_id','previous_thread_id','previous_attempt_status','thread_id','status')} for m in pilot if m.get('previous_attempt_status')])
    save('legacy_practice_inventory.json',[load(p) for p in sorted((resume.ROOT/'runs').glob('codex_CODEX_PRACTICE_*/run_metadata.json'))])
    current=[r for r in inventory if r['kind']=='practice']
    counts={kind:{key:sum(bool(r[key]) for r in inventory if r['kind']==kind) for key in ('completed','validated','running','pending')} for kind in ('pilot','practice')}
    counts['pilot']['failed_final_decisions']=sum(bool(m.get('failure_reason')) and not m.get('valid_decision') for m in pilot)
    counts['practice']['failed_final_decisions']=sum(bool(m.get('failure_reason')) and not m.get('valid_decision') for m in practice)
    save('counts.json',counts)
    newusage=[u for u in usage.values() if u['run_id'].startswith('CP')]
    means={k:statistics.mean(u['usage'][k] for u in newusage) for k in ('input_tokens','cached_input_tokens','output_tokens','reasoning_output_tokens')}
    measured=[]
    for n in (0,7,10,31,220,250,620):
        inp=means['input_tokens']*n;out=means['output_tokens']*n
        measured.append({'new_decisions':n,'codex_input_tokens_extrapolated':round(inp),
          'codex_cached_input_tokens_extrapolated':round(means['cached_input_tokens']*n),
          'codex_output_tokens_extrapolated':round(out),
          'codex_sequential_minutes_observed_duration_assumption':round(n*statistics.mean(load(resume.ROOT/'runs'/('personality_'+r['run_id'])/'captured_thread.json')['turns'][0]['durationMs']/1000 for r in current)/60,1),
          'api_compact_input_assumption':n*8000,'api_compact_output_including_thinking_assumption':n*2000,
          'api_reference_usd_compact':round(n*(8000*.25+2000*1.5)/1e6,4),
          'api_reference_usd_same_token_volume_no_cache_discount':round((inp*.25+out*1.5)/1e6,4)})
    tablefile('workload_estimates.csv',measured)
    selected=[]
    # Proposed retrospective exploratory view, not a replacement frozen schedule.
    for m in pilot:
        if m['repetition']!=1 or not (m['personality']=='analytical' or m['condition']=='neutral'):continue
        existing=m if m.get('valid_decision') else next((p for p in practice if p['source_pilot_slot']==m['run_id'] and p.get('valid_decision')),None)
        selected.append({'frozen_slot_reference':m['run_id'],'case_id':m['case_id'],'personality':m['personality'],
          'condition':m['condition'],'repetition':1,'proposed_reused_run':existing['run_id'] if existing else '',
          'needs_new_decision':existing is None,'status':'PROPOSED_NOT_AUTHORIZED'})
    tablefile('EXPLORATORY15_PROPOSED.csv',selected)
    assert len(selected)==15 and sum(r['needs_new_decision'] for r in selected)==7
    assert counts['pilot']['validated']==23 and counts['practice']['validated']==3
    assert not any(r['running'] for r in inventory)
    assert all(not r['evidence_contradictions'] and not r['unverifiable_evidence'] and not r['arithmetic_contradictions'] and not r['unverifiable_calculations'] for r in current)
    (OUT/'practice_review_PRIVATE.html').write_text('<!doctype html><meta charset="utf-8"><title>Saved Codex practice review</title><style>body{font:16px system-ui;max-width:1050px;margin:30px auto;padding:15px;background:#f5f7fa}article{background:white;padding:20px;margin:20px 0}pre{white-space:pre-wrap;overflow-wrap:anywhere}summary{cursor:pointer;padding:10px}</style><h1>Three saved genuine practice decisions</h1><p>Developer automated checks and visible-record review, not student manual checks. Practice is separate from the frozen 54. No new simulation was launched during this pause. Baseline agreement is not proof of correctness. Check cited CSV rows and scenario assumptions yourself. Private outcomes are deliberately absent from this page.</p>'+''.join(cards),encoding='utf-8')
    save('summary.json',{'counts':counts,'new_practice_mean_tokens':means,'usage_sample_size':len(newusage),
      'saved_pilot_usage_records':len(usage)-len(newusage),'exploratory15_existing':8,'exploratory15_new':7,
      'frozen_spec_sha256':sha(resume.EXPERIMENT/'specification_PRIVATE.json'),
      'frozen_schedule_sha256':sha(resume.EXPERIMENT/'schedule.csv')})
    print(json.dumps(load(OUT/'summary.json'),indent=2))

if __name__=='__main__':main()
