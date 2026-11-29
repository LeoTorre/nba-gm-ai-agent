"""Final pre-pilot legacy stable candidate; never used after its redirect cutoff."""
import datetime
import json
import gemini_v2 as v

v.MODEL='gemini-2.5-flash'
v.VERSION='gemini_v3_20261125_flash'
v.EXPERIMENT=v.ROOT/v.VERSION
v.RESULTS=v.original.PROJECT/'results'/v.VERSION
v.PRICE_INPUT=.30
v.PRICE_OUTPUT=2.50
v.agent.SETTINGS.update(thinking_level=None,thinking_budget=1024)
v.COMPATIBILITY=[
 'V1 gemini-3.8-flash had six503 failures. V2 gemini-3.1-flash-lite minimal connectivity failed503; zero NBA decisions on either. This final candidate is selected before any pilot decision.',
 'Gemini2.5 uses thinking_budget=1024 instead of thinking_level=LOW. Connectivity uses budget0 only for its minimal nonexperimental check. Output cap8192, candidate1 and other sampling defaults retained.',
 'Public inputs, profiles, owner wording, prompt bytes, manual numerical tools and scoring unchanged. Separate model version, no pooling with V1/V2 or Codex.',
 'Google documents existing-user API access only until December1 2026, then automatic routing. Refuse all requests after2026-12-01T00:00:00Z; no automatic migration or fallback.',
 'Official SDK attempts=1; bounded explicit retries and global request pacing are logged transport controls.'
]
_gate=v.original.gate
def before_redirect():
    if datetime.datetime.now(datetime.timezone.utc)>=datetime.datetime(2026,12,1,tzinfo=datetime.timezone.utc):
        raise ValueError('Refusing deprecated-model automatic redirect; a new explicit experimental version is required')
def gate_before_redirect():
    before_redirect()
    _gate()
v.original.gate=gate_before_redirect
_connectivity=v.connectivity
def guarded_connectivity():
    before_redirect()
    return _connectivity()
v.connectivity=guarded_connectivity

if __name__=='__main__':
    try:v.main()
    except Exception as e:
        print(json.dumps({'status':'stopped','error_type':type(e).__name__}))
        raise SystemExit(1) from None
