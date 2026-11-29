"""Separate fixed-model free-tier pilot version. Never launches main experiments.

V1 outputs are read-only. User authorized model selection and 54 practice decisions.
"""
import argparse
import datetime
import json
from pathlib import Path
import shutil
import time

import gemini_agent as agent
import gemini_runner as original
from first_version import dump, digest, read_csv

MODEL = 'gemini-3.1-flash-lite'
VERSION = 'gemini_v2_20261125_flash_lite'
ROOT = original.ROOT
EXPERIMENT = ROOT / VERSION
RESULTS = original.PROJECT / 'results' / VERSION
V1 = ROOT / 'gemini_experiment'
PRICE_INPUT=.25
PRICE_OUTPUT=1.5
COMPATIBILITY=['New provider model ID only; same LOW thinking and 8192 output limit supported. Original public instructions, schema, cases, profiles, owner messages and prompt bytes copied unchanged.',
          'Separate run/session/checkpoint directories; do not resume V1 model contexts or pool results.',
          'SDK implicit retry attempts remains1; bounded explicit resume and cross-run throttle are transport controls, not GM instruction changes.']


def activate():
    config_path=EXPERIMENT/'configuration.json'
    if config_path.exists():
        config=json.loads(config_path.read_text(encoding='utf-8'))
        if config['model_id']!=MODEL or config['settings']!=agent.SETTINGS:
            raise ValueError('Refusing changed model/settings within a prepared experimental version')
    agent.MODEL = MODEL
    original.MODEL = MODEL
    original.EXPERIMENT = EXPERIMENT
    original.RESULTS = RESULTS


def prepare():
    # Original function globals are changed only in this process after V1 validation.
    original.verify_freeze()
    if (EXPERIMENT/'configuration.json').exists():
        activate(); original.verify_freeze(); return
    EXPERIMENT.mkdir(parents=True,exist_ok=True)
    config=json.loads((V1/'configuration.json').read_text(encoding='utf-8'))
    config.update(experimental_version=VERSION,model_id=MODEL,previous_model_id='gemini-3.8-flash',
        reason_for_switch='User authorized replacement after six explicit HTTP503 failures; choose stable authenticated free-tier text model with numerical function calling and structured output.',
        created_utc=agent.utc(),pricing_checked_date='2026-11-25',settings=dict(agent.SETTINGS),
        pricing_url='https://aistudio.google.com/docs/models/'+MODEL+'#pricing',
        published_paid_tier_reference_usd_per_million={'input':PRICE_INPUT,'output_including_thinking':PRICE_OUTPUT},
        compatibility_changes=COMPATIBILITY,
        maximum_same_request_retries=2,maximum_consecutive_service_failures=3,model_fallback=None)
    config.pop('published_paid_tier_usd_per_million_through_2026_12_31',None)
    dump(EXPERIMENT/'configuration.json',config)
    schedule=read_csv(V1/'proposed_schedule.csv')
    for row in schedule:row.update(model_id=MODEL,status='prepared_not_launched',experimental_version=VERSION)
    original.write_csv(EXPERIMENT/'proposed_schedule.csv',schedule,list(schedule[0]))
    for source in (V1/'inputs').iterdir():
        if not source.is_dir():continue
        shutil.copytree(source,EXPERIMENT/'inputs'/source.name)
        oldsession=V1/'sessions'/source.name;newsession=EXPERIMENT/'sessions'/source.name
        newsession.mkdir(parents=True)
        shutil.copy2(oldsession/'prompt.txt',newsession/'prompt.txt')
        manifest=json.loads((oldsession/'manifest.json').read_text(encoding='utf-8'))
        manifest.update(model_id=MODEL,experimental_version=VERSION,status='prepared',valid_decision=False,
                        workspace=str((EXPERIMENT/'inputs'/source.name).resolve()))
        dump(newsession/'manifest.json',manifest)
    frozen=[EXPERIMENT/'configuration.json',EXPERIMENT/'proposed_schedule.csv']+list((EXPERIMENT/'inputs').glob('*/*'))+list((EXPERIMENT/'sessions').glob('*/prompt.txt'))
    dump(EXPERIMENT/'freeze.json',{'created_utc':agent.utc(),'files':{str(p.resolve()):digest(p) for p in frozen}})
    billing=json.loads((V1/'billing_evidence.json').read_text(encoding='utf-8'))
    billing.update(model_id=MODEL,pricing_url=config['pricing_url'],pricing_checked_utc=agent.utc(),
      account_evidence_copied_from=str((V1/'billing_evidence.json').resolve()),
      note='Account verification timestamp preserved from actual user screenshots, not refreshed by copying. Model pricing separately verified; list membership is not proof of quota.')
    dump(EXPERIMENT/'billing_evidence.json',billing)
    activate(); original.verify_freeze()


def verify_isolation():
    original.verify_freeze()
    for name in ['PRACTICE001']+[r['gemini_run_id'] for r in read_csv(EXPERIMENT/'proposed_schedule.csv')]:
        for file in original.FILES:
            assert digest(EXPERIMENT/'inputs'/name/file)==digest(V1/'inputs'/name/file),(name,file)
        assert digest(EXPERIMENT/'sessions'/name/'prompt.txt')==digest(V1/'sessions'/name/'prompt.txt')
    return {'public_workspaces':55,'public_files_each':7,'prompt_and_input_bytes_unchanged':True,'private_keys_in_inputs':False}


def connectivity():
    activate();original.verify_freeze();key=agent.get_key()
    agent.check_billing(json.loads((EXPERIMENT/'billing_evidence.json').read_text(encoding='utf-8')))
    listing=json.loads((ROOT/'gemini_model_switch/authenticated_models.json').read_text(encoding='utf-8'))
    assert any(x.get('name')=='models/'+MODEL and 'generateContent' in x.get('supported_actions',[]) for x in listing['models'])
    prior=EXPERIMENT/'connectivity.json'
    attempt=1
    if prior.exists():
        old=json.loads(prior.read_text(encoding='utf-8'))
        if old.get('success'):return old
        existing=list(EXPERIMENT.glob('connectivity_attempt_*.json'))
        if not existing:
            agent.save(EXPERIMENT/'connectivity_attempt_01.json',old,key)
            existing=list(EXPERIMENT.glob('connectivity_attempt_*.json'))
        if old.get('http_status') not in (429,503) or len(existing)>=3:
            raise ValueError('Connectivity retries exhausted or error not transient; no paid fallback')
        delay=60*2**(len(existing)-1)
        due=datetime.datetime.fromisoformat(old['finished_utc']).timestamp()+delay
        if time.time()<due:
            return dict(old,retry_not_before_epoch=due,new_request_sent=False)
        attempt=len(existing)+1
    _,types=agent.sdk(); client=agent.make_client(key)
    probe_thinking=types.ThinkingConfig(thinking_budget=0,include_thoughts=False) if agent.SETTINGS.get('thinking_budget') is not None else types.ThinkingConfig(thinking_level='LOW',include_thoughts=False)
    record={'experimental_version':VERSION,'model_id':MODEL,'started_utc':agent.utc(),
      'kind':'connectivity_test_not_experimental_decision','request':'Return a JSON object with ok equal to true. No other content.',
      'settings':{'max_output_tokens':128,'thinking_config':agent.pack(probe_thinking),'response_mime_type':'application/json'},
      'success':False,'request_status':'in_flight','experimental_decisions':0,'attempt':attempt}
    agent.save(prior,record,key)
    try:
        response=client.models.generate_content(model=MODEL,contents=record['request'],config=types.GenerateContentConfig(
          max_output_tokens=128,candidate_count=1,thinking_config=probe_thinking,
          response_mime_type='application/json',response_json_schema={'type':'object','properties':{'ok':{'type':'boolean'}},'required':['ok']}))
        raw=agent.pack(response);agent.save(EXPERIMENT/'connectivity_response.json',raw,key)
        value=json.loads(response.text);record.update(success=value=={'ok':True},request_status='response_received',
           response=value,usage_metadata=agent.pack(response.usage_metadata),returned_model_version=response.model_version,
           free_quota_observed=True,finished_utc=agent.utc())
        if response.model_version and response.model_version.startswith('gemini-') and not response.model_version.startswith(MODEL):
            record.update(success=False,model_identity_mismatch=response.model_version,request_status='unexpected_model_response')
    except Exception as e:
        code=getattr(e,'code',None)
        record.update(request_status='failed' if code is not None else 'request_uncertain',error_type=type(e).__name__,http_status=code,finished_utc=agent.utc())
        status=getattr(e,'status',None)
        if status in ('UNAVAILABLE','NOT_FOUND','RESOURCE_EXHAUSTED','PERMISSION_DENIED','INVALID_ARGUMENT','UNAUTHENTICATED','INTERNAL'):
            record['google_error_status']=status
    finally:client.close()
    agent.save(prior,record,key)
    agent.save(EXPERIMENT/f'connectivity_attempt_{attempt:02d}.json',record,key)
    if record['success']:
        agent.save(EXPERIMENT/'model_preflight.json',{'model_id':MODEL,'name':'models/'+MODEL,'status':'metadata_accessible',
           'checked_utc':agent.utc(),'free_billing_verified':True,'free_quota_observed':True,
           'evidence':'Official free-tier pricing + still-current billing-disabled project screenshots + authenticated connectivity generation success',
           'generation_requests':1,'not_experimental_decision':True},key)
    return record


def main():
    p=argparse.ArgumentParser();p.add_argument('action',choices=['prepare','connectivity','practice','pilot']);a=p.parse_args()
    if a.action=='prepare':prepare();print(json.dumps({'version':VERSION,'model_id':MODEL,'isolation':verify_isolation()}));return
    activate()
    if a.action=='connectivity':print(json.dumps(connectivity(),indent=2));return
    if not json.loads((EXPERIMENT/'connectivity.json').read_text(encoding='utf-8')).get('success'):raise ValueError('Connectivity gate failed')
    if a.action=='practice':print(json.dumps(original.run_one('PRACTICE001',resume=True),indent=2));return
    from gemini_version_report import practice_gate, report
    validation=practice_gate(__import__(__name__))
    if not validation['passed']:raise ValueError('Practice numerical/tool/isolation gate failed; preserve response, never rerun it to obtain a preferred decision')
    binding_path=ROOT/'gemini_model_switch/active_pilot_version.json'
    if binding_path.exists():
        binding=json.loads(binding_path.read_text(encoding='utf-8'))
        if binding['experimental_version']!=VERSION:raise ValueError('Another pilot model version is already bound; no additional54-run cohort without authorization')
    else:
        dump(binding_path,{'experimental_version':VERSION,'model_id':MODEL,'bound_utc':agent.utc(),'planned_decisions':54,'main_execution_authorized':False})
    for row in read_csv(EXPERIMENT/'proposed_schedule.csv'):
        run=row['gemini_run_id'];folder=EXPERIMENT/'sessions'/run
        manifest=json.loads((folder/'manifest.json').read_text(encoding='utf-8'))
        if manifest.get('valid_decision'):continue
        for retry in range(3):
            checkpoint=EXPERIMENT/'runs'/run/'checkpoint.json'
            state=json.loads(checkpoint.read_text(encoding='utf-8')) if checkpoint.exists() else {}
            due=max(state.get('retry_not_before_epoch',0),float((EXPERIMENT/'last_transport_epoch.txt').read_text())+6 if (EXPERIMENT/'last_transport_epoch.txt').exists() else 0)
            while time.time()<due:
                wait=min(30,due-time.time());print(json.dumps({'run_id':run,'status':'bounded_backoff','remaining_seconds':round(due-time.time())}),flush=True);time.sleep(wait)
            result=original.run_one(run,resume=True)
            (EXPERIMENT/'last_transport_epoch.txt').write_text(str(time.time()))
            report(__import__(__name__))
            print(json.dumps(result),flush=True)
            if result['status'] in ('completed','already_completed_skipped'):break
            if result['status'] not in ('service_unavailable','rate_limited') or retry==2:
                print(json.dumps({'status':'pilot_stopped','run_id':run,'reason':result['status'],'no_model_fallback':True}),flush=True)
                return
    report(__import__(__name__))


if __name__=='__main__':
    try:main()
    except Exception as e:
        print(json.dumps({'status':'stopped','error_type':type(e).__name__}))
        raise SystemExit(1) from None
