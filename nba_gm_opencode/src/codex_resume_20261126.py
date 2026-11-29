"""File-only Codex resumption. Chat/model calls occur only through app tools.

Original successful decisions are preserved and reused only after protocol audit.
Three separate new practice decisions gate this version's remaining pilot dispatch.
"""
import argparse
import collections
import importlib
import json
from pathlib import Path
import shutil

import personality_pilot as pilot
from first_version import dump,digest,read_csv
from validate_output import validate

ORIGINAL=pilot.EXPERIMENT
ROOT=pilot.ROOT
VERSION='codex_resume_20261126'
EXPERIMENT=ROOT/'evaluator'/VERSION
PRACTICE=EXPERIMENT/'practice_gate'
RESULTS=pilot.PROJECT/'results'/VERSION
PUBLIC=pilot.PROJECT.parent/'codex_20261126_practice'


def audit_existing(metadata):
    rid=metadata['run_id'];out=ROOT/'runs'/('personality_'+rid)
    result={'run_id':rid,'reuse_eligible':False,'reasons':[]}
    if not metadata.get('valid_decision') or not metadata.get('protocol_eligible'):
        result['reasons'].append('No existing protocol-eligible valid decision');return result
    try:
        captured=json.loads((out/'captured_thread.json').read_text(encoding='utf-8'))
        assert len(captured['turns'])==1 and captured['turns'][0]['status']=='completed'
        assert captured['thread']['id']==metadata['thread_id']
        prompt=(ORIGINAL/'sessions'/rid/'prompt.txt').read_text(encoding='utf-8')
        assert captured['thread']['preview']==prompt,'Actual bootstrap differs'
        actual=Path(metadata['actual_workspace']);source=Path(metadata['public_workspace'])
        for name,sha in metadata['input_sha256'].items():
            assert digest(source/name)==sha and digest(actual/name)==sha,(rid,name,'input changed')
        decision=json.loads((out/'decision.json').read_text(encoding='utf-8'))
        validate(decision,json.loads((source/'output_schema.json').read_text(encoding='utf-8')))
        assert json.loads((actual/'decision.json').read_text(encoding='utf-8-sig'))==decision
        assert metadata.get('isolation_review') and metadata.get('input_bytes_verified')
        result.update(reuse_eligible=True,response_sha256=digest(out/'decision.json'),
          captured_sha256=digest(out/'captured_thread.json'),thread_id=metadata['thread_id'],
          model_label=metadata.get('model_label'),configuration_continuity='Exact backend continuity unknown; retained original execution cohort')
    except Exception as e:result['reasons'].append(str(e))
    return result


def recover_previous():
    pilot.check_freeze();results=[]
    for rid in ('PP019','PP021','PP022','PP023'):
        private=ORIGINAL/'sessions'/rid
        metadata=json.loads((private/'metadata.json').read_text(encoding='utf-8'))
        if metadata.get('valid_decision'):continue
        source=private/'recovery_20261126.json'
        if not source.exists():continue
        captured=private/'captured_thread.json'
        if captured.exists() and not (private/'captured_before_recovery_20261126.json').exists():
            shutil.copy2(captured,private/'captured_before_recovery_20261126.json')
        shutil.copy2(source,captured)
        # The caller reviewed visible command bodies and exact-source copy paths.
        results.append(pilot.import_run(rid,tool_record_reviewed=True))
    return results


def prepare():
    pilot.check_freeze()
    if (EXPERIMENT/'version.json').exists():return {'status':'already_prepared'}
    rows=pilot.sessions();audits=[audit_existing(r) for r in rows]
    EXPERIMENT.mkdir(parents=True,exist_ok=True)
    dump(EXPERIMENT/'prior_run_audit.json',audits)
    for name in ('specification_PRIVATE.json','schedule.csv'):
        shutil.copy2(ORIGINAL/name,EXPERIMENT/name)
    reuse={a['run_id']:a for a in audits if a['reuse_eligible']}
    for m in rows:
        rid=m['run_id'];target=EXPERIMENT/'sessions'/rid;target.mkdir(parents=True)
        shutil.copy2(ORIGINAL/'sessions'/rid/'prompt.txt',target/'prompt.txt')
        metadata=dict(m,experimental_version=VERSION)
        if rid in reuse:
            metadata.update(reused_existing_decision=True,source_metadata=str((ORIGINAL/'sessions'/rid/'metadata.json').resolve()),
              preserved_decision_sha256=reuse[rid]['response_sha256'],
              execution_cohort=m.get('execution_cohort','original_20261124'))
        else:
            metadata.update(status='planned',valid_decision=False,protocol_eligible=False,thread_id=None,
               reused_existing_decision=False,execution_cohort=VERSION,previous_version_status=m.get('status'))
        dump(target/'metadata.json',metadata)
    practice_cases=['CC7FFDB9FD7','C6376A77714','CACDDBCE3C4']
    practice_ids=[]
    for number,case in enumerate(practice_cases,1):
        original=next(m for m in rows if m['case_id']==case and m['personality']=='analytical' and m['condition']=='neutral' and m['repetition']==1)
        rid=f'CP20261126_{number:03d}';practice_ids.append(rid)
        public=PUBLIC/rid;shutil.copytree(Path(original['public_workspace']),public)
        prompt=(ORIGINAL/'sessions'/original['run_id']/'prompt.txt').read_text(encoding='utf-8').replace(original['public_workspace'],str(public.resolve()))
        private=PRACTICE/'sessions'/rid;private.mkdir(parents=True)
        (private/'prompt.txt').write_text(prompt,encoding='utf-8')
        metadata=dict(original,run_id=rid,execution_order=number,public_workspace=str(public.resolve()),
          prompt_sha256=digest(private/'prompt.txt'),status='planned',valid_decision=False,protocol_eligible=False,
          thread_id=None,experimental_version=VERSION,run_kind='separate_practice_gate',execution_cohort=VERSION,
          source_pilot_slot=original['run_id'])
        dump(private/'metadata.json',metadata)
    version={'version':VERSION,'created_utc':pilot.now(),'runtime':'Codex app allowance; no API',
      'planned_pilot':54,'separate_new_practice_runs':practice_ids,'inherited_valid_pilot_decisions':len(reuse),
      'new_pilot_slots':54-len(reuse),'frozen_seed':pilot.SEED,
      'source_spec_sha256':digest(ORIGINAL/'specification_PRIVATE.json'),
      'source_schedule_sha256':digest(ORIGINAL/'schedule.csv'),
      'model_policy':'Configured app default, no override. Record exposed labels; exact model/settings unknown when unavailable. Never infer them from a model self-report.',
      'cohort_policy':'Preserved protocol-matching old runs remain labeled by original/resumed cohort. Newly generated runs labeled20261126. No guaranteed backend equivalence; report cohort sensitivity and cross-cohort matched pairs.',
      'gemini':'Troubleshooting paused at user request; files/failures preserved; no API calls.',
      'main_execution_authorized':False}
    dump(EXPERIMENT/'version.json',version)
    frozen=[EXPERIMENT/'version.json',EXPERIMENT/'specification_PRIVATE.json',EXPERIMENT/'schedule.csv']+list((EXPERIMENT/'sessions').glob('*/prompt.txt'))+list((PRACTICE/'sessions').glob('*/prompt.txt'))+list(PUBLIC.glob('*/*'))
    original_freeze=json.loads((ORIGINAL/'freeze.json').read_text(encoding='utf-8'))['files']
    entries=dict(original_freeze);entries.update({str(p.resolve()):digest(p) for p in frozen})
    value={'frozen_utc':pilot.now(),'files':entries}
    dump(EXPERIMENT/'freeze.json',value);dump(PRACTICE/'freeze.json',value)
    return version


def bind(practice=False):
    pilot.EXPERIMENT=PRACTICE if practice else EXPERIMENT
    pilot.RESULTS=RESULTS/('practice_gate' if practice else 'pilot')
    pilot.check_freeze()


def created(rid,path,practice=False):
    bind(practice);result=pilot.record_created(rid,path)
    result.update(experimental_version=VERSION,execution_cohort=VERSION,
      run_kind='separate_practice_gate' if practice else 'codex_personality_pilot',
      model_label=None,model_label_source='Not exposed in creation result; do not infer',
      configuration_continuity='Configured app default without override; exact backend unknown')
    dump(pilot.EXPERIMENT/'sessions'/rid/'metadata.json',result)
    return {k:result.get(k) for k in ('run_id','thread_id','host_id','status','actual_workspace')}


def imported(rid,practice=False):
    bind(practice);result=pilot.import_run(rid,tool_record_reviewed=True)
    if practice:
        for file in (PRACTICE/'sessions'/rid/'metadata.json',ROOT/'runs'/('personality_'+rid)/'run_metadata.json'):
            m=json.loads(file.read_text(encoding='utf-8'));m['run_kind']='separate_practice_gate';m['experimental_version']=VERSION;dump(file,m)
    return result


def next_runs(practice=False,limit=1):
    control=EXPERIMENT/'execution_control.json'
    if control.exists() and json.loads(control.read_text(encoding='utf-8')).get('paused'):
        return {'status':'paused_by_user','runs':[]}
    bind(practice)
    if not practice:
        gate=[json.loads(p.read_text(encoding='utf-8')) for p in sorted((PRACTICE/'sessions').glob('*/metadata.json'))]
        if len(gate)!=3 or not all(m.get('valid_decision') and m.get('protocol_eligible') for m in gate):
            return {'status':'three_practice_gate_pending','runs':[]}
    rows=[r for r in pilot.sessions() if r['status']=='planned'][:limit]
    return {'runs':[{'run_id':r['run_id'],'prompt':(pilot.EXPERIMENT/'sessions'/r['run_id']/'prompt.txt').read_text(encoding='utf-8')} for r in rows]}


def score():
    bind(False)
    import score_personality_pilot as scoring
    scoring.EXPERIMENT=EXPERIMENT;scoring.RESULTS=RESULTS/'pilot'
    scoring.main()


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=['recover','prepare','next','created','import','score']);p.add_argument('run_id',nargs='?');p.add_argument('file',nargs='?',type=Path);p.add_argument('--practice',action='store_true');p.add_argument('--limit',type=int,default=1);a=p.parse_args()
    if a.action=='recover':r=recover_previous()
    elif a.action=='prepare':r=prepare()
    elif a.action=='next':r=next_runs(a.practice,a.limit)
    elif a.action=='created':r=created(a.run_id,a.file,a.practice)
    elif a.action=='import':r=imported(a.run_id,a.practice)
    else:score();r={'status':'scored'}
    print(json.dumps(r,indent=2))
