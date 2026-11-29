from pathlib import Path
import subprocess,os,json
root=Path(__file__).resolve().parents[1]
env=os.environ.copy()
for key,folder in [('XDG_DATA_HOME','data'),('XDG_CONFIG_HOME','config'),('XDG_CACHE_HOME','cache'),('XDG_STATE_HOME','state')]:
 p=root/'tools'/'profile'/folder;p.mkdir(parents=True,exist_ok=True);env[key]=str(p)
exe=root/'tools'/'opencode'/'package'/'bin'/'opencode.exe'
out={}
for name,args in [('version',['--version']),('run_help',['run','--help']),('models',['models'])]:
 try:
  r=subprocess.run([str(exe),*args],cwd=root,env=env,text=True,encoding='utf-8',errors='replace',capture_output=True,timeout=45)
  out[name]=dict(exit_code=r.returncode,stdout=r.stdout,stderr=r.stderr)
  print(name,r.returncode,(r.stdout if name!='models' else '\n'.join(l for l in r.stdout.splitlines() if 'deepseek' in l or 'free' in l))[:5000],r.stderr[:500])
 except subprocess.TimeoutExpired:out[name]={'timeout_seconds':45};print(name,'timeout')
(root/'tools'/'opencode_probe.json').write_text(json.dumps(out,indent=2),encoding='utf-8')
