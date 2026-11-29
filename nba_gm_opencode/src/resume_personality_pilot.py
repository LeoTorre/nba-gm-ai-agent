"""Resume orchestration metadata only. Does not call a model or alter frozen inputs."""
import argparse
import json
from pathlib import Path
import shutil

from personality_pilot import EXPERIMENT, RESULTS, ROOT, sessions, check_freeze, now, record_created
from first_version import dump, digest

COHORT = 'resume_20261124_01'


def initialize():
    check_freeze()
    marker=EXPERIMENT/'resume_audit.json'
    if marker.exists():
        return json.loads(marker.read_text(encoding='utf-8'))
    before=sessions()
    preserved={r['run_id']:digest(ROOT/'runs'/('personality_'+r['run_id'])/'decision.json') for r in before if r.get('valid_decision')}
    failures=[]
    for rid in ('PP007','PP008'):
        folder=EXPERIMENT/'sessions'/rid
        metadata=json.loads((folder/'metadata.json').read_text(encoding='utf-8'))
        if metadata.get('valid_decision'):
            continue
        captured=json.loads((folder/'recovery_original_thread.json').read_text(encoding='utf-8'))
        if captured['turns'][0]['status']!='failed':
            raise ValueError('Expected recorded usage-limit failure before retry')
        if any(i['type']=='agentMessage' and i.get('phase') in ('final','final_answer') for i in captured['turns'][0]['items']):
            raise ValueError('A final response exists; inspect before retrying')
        archive=folder/'attempts'/'original_usage_limit';archive.mkdir(parents=True,exist_ok=True)
        for name in ('metadata.json','creation.json','recovery_original_thread.json'):
            if (folder/name).exists():shutil.copy2(folder/name,archive/name)
        failure={'run_id':rid,'thread_id':metadata.get('thread_id'),'status':'usage_limit_without_final',
                 'error':captured['turns'][0].get('error'),'recorded_utc':now()}
        dump(archive/'failure.json',failure);failures.append(failure)
        metadata.update(status='retry_pending',thread_id=None,previous_thread_id=failure['thread_id'],
                        previous_attempt_status='usage_limit_without_final',valid_decision=False,protocol_eligible=False)
        dump(folder/'metadata.json',metadata)
    audit={'generating_script':'nba_gm_opencode/src/resume_personality_pilot.py initialize','recorded_utc':now(),
           'preserved_valid_decision_hashes':preserved,'valid_completed_before_resume':len(preserved),
           'quota_interrupted_without_final':failures,'unstarted_before_resume':sum(r['status']=='planned' for r in before),
           'remaining_decision_slots':54-len(preserved),'resume_cohort':COHORT,
           'model_policy':'No model/reasoning override requested. App default label/exact revision not exposed; equivalence to original backend is unknown. Separate original and resumed cohorts in outputs.',
           'developer_runtime_note':'Windows sandbox launcher failed with CreateProcessWithLogonW 32 for shell and Node. Read/import/scoring uses approved local execution outside that failing launcher; this is not a paid API or model-setting change.',
           'design_change':False,'frozen_input_hashes_verified':True}
    dump(marker,audit)
    return audit


def next_runs(limit):
    check_freeze()
    active=[r for r in sessions() if r['status']=='dispatched']
    available=max(0,4-len(active))
    rows=[r for r in sessions() if r['status'] in ('planned','retry_pending')][:min(limit,available)]
    return {'in_flight':len(active),'runs':[dict(r,prompt=(EXPERIMENT/'sessions'/r['run_id']/'prompt.txt').read_text(encoding='utf-8')) for r in rows]}


def created(rid,file):
    value=record_created(rid,file)
    value.update(execution_cohort=COHORT,configuration_continuity='not observable; no override requested',
                 attempt_number=value.get('next_attempt_number',2 if value.get('previous_attempt_status') else 1))
    dump(EXPERIMENT/'sessions'/rid/'metadata.json',value)
    return {k:value.get(k) for k in ('run_id','thread_id','host_id','status','execution_cohort','attempt_number')}


def verify_preserved():
    audit=json.loads((EXPERIMENT/'resume_audit.json').read_text(encoding='utf-8'))
    changed=[rid for rid,h in audit['preserved_valid_decision_hashes'].items() if digest(ROOT/'runs'/('personality_'+rid)/'decision.json')!=h]
    if changed:raise ValueError('Preserved successful decision changed: '+str(changed))
    check_freeze()
    return {'preserved_decisions_checked':len(audit['preserved_valid_decision_hashes']),'changed':changed,'freeze_unchanged':True}


def retry_no_decision(rid):
    folder=EXPERIMENT/'sessions'/rid
    metadata=json.loads((folder/'metadata.json').read_text(encoding='utf-8'))
    if metadata.get('valid_decision'):raise ValueError('Never retry a successful decision')
    captured=json.loads((folder/'captured_thread.json').read_text(encoding='utf-8'))
    finals=[i.get('text','') for i in captured['turns'][0]['items'] if i['type']=='agentMessage' and i.get('phase') in ('final','final_answer')]
    for final in finals:
        try:
            if json.loads(final).get('decision') in ('ACCEPT','REJECT'):raise RuntimeError('A decision exists; do not repeat model call')
        except json.JSONDecodeError:
            if 'ACCEPT' in final or 'REJECT' in final:raise RuntimeError('Potential decision text needs review')
    number=metadata.get('attempt_number',1)
    archive=folder/'attempts'/('resume_launcher_failure_'+str(number));archive.mkdir(parents=True,exist_ok=True)
    for name in ('metadata.json','creation_resume01.json','captured_thread.json'):
        if (folder/name).exists():shutil.copy2(folder/name,archive/name)
    dump(archive/'failure.json',{'run_id':rid,'thread_id':metadata.get('thread_id'),'recorded_utc':now(),
                               'kind':'local_launcher_failed_without_decision','raw_final_messages':finals})
    metadata.update(status='retry_pending',previous_thread_id=metadata.get('thread_id'),thread_id=None,
                    previous_attempt_status='local_launcher_failed_without_decision',next_attempt_number=number+1)
    dump(folder/'metadata.json',metadata)
    return {'run_id':rid,'status':'retry_pending','next_attempt_number':number+1,'decision_was_present':False}


def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='action',required=True)
    s.add_parser('initialize');q=s.add_parser('next');q.add_argument('--limit',type=int,default=4)
    q=s.add_parser('created');q.add_argument('run_id');q.add_argument('file',type=Path)
    s.add_parser('verify-preserved')
    q=s.add_parser('retry-no-decision');q.add_argument('run_id')
    a=p.parse_args()
    if a.action=='initialize':r=initialize()
    elif a.action=='next':r=next_runs(a.limit)
    elif a.action=='created':r=created(a.run_id,a.file)
    elif a.action=='retry-no-decision':r=retry_no_decision(a.run_id)
    else:r=verify_preserved()
    print(json.dumps(r,indent=2))


if __name__=='__main__':main()
