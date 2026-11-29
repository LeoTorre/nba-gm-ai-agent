from pathlib import Path
import json,sys,shutil
ROOT=Path(__file__).resolve().parents[1];AGENT=ROOT/'gm_agent'
MODEL='opencode/deepseek-v4.1-flash-free'
permissions=[{'action':'*','resource':'*','effect':'deny'}]
for action in ('read','glob','grep','skill','calculator_calculate'):
 permissions.append({'action':action,'resource':'*','effect':'allow'})
permissions.append({'action':'external_directory','resource':'*','effect':'deny'})
config={'$schema':'https://opencode.ai/config.json','model':MODEL,'default_agent':'nba-gm','agents':{'nba-gm':{'description':'Evaluate blinded NBA offers using numerical evidence and a calculator','mode':'primary','steps':24,'system':'You are a synthetic NBA general manager. Evaluate the local proposal under its declared objective. Use only this case workspace and its calculator. Follow AGENTS.md and output_schema.json. Final output must be one JSON object.','permissions':permissions}},'mcp':{'servers':{'calculator':{'type':'local','command':[sys.executable,str((ROOT/'src'/'calculator_mcp.py').resolve())],'codemode':False}}}}
(AGENT/'opencode.json').write_text(json.dumps(config,indent=2),encoding='utf-8')
schema={'type':'object','additionalProperties':False,'required':['case_id','decision','attractiveness','confidence','reasoning','evidence','unknowns'],'properties':{'case_id':{'type':'string'},'decision':{'enum':['ACCEPT','REJECT']},'attractiveness':{'type':'number','minimum':0,'maximum':100},'confidence':{'type':'number','minimum':0,'maximum':1},'reasoning':{'type':'string'},'evidence':{'type':'array','items':{'type':'object','required':['player_id','season_end','field','value'],'properties':{'player_id':{'type':'string'},'season_end':{'type':'integer'},'field':{'type':'string'},'value':{'type':['number','string']}}}},'unknowns':{'type':'array','items':{'type':'string'}}}}
(AGENT/'output_schema.json').write_text(json.dumps(schema,indent=2),encoding='utf-8')
(ROOT/'tools'/'agent_build_manifest.json').write_text(json.dumps({'opencode_version':'2.4.1','selected_model':MODEL,'paid_fallback':False,'permissions':'read + search + one numerical-only MCP calculator; no shell, web, external directory, edits or subagents','python_for_calculator':sys.executable},indent=2),encoding='utf-8')
print('Agent and schema configured for OpenCode 2.4.1')
