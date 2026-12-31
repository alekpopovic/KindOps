import json,sys,subprocess,os
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
tasks=json.loads(Path('tracking/tasks.json').read_text())
state=Path('tracking/status.json')
done=json.loads(state.read_text())
cmd=sys.argv[1:] or ['next']
if cmd==['status']:
    for t in tasks:
        print('✓' if t['id'] in done else '·',t['id'],t['phase'],t['title'],t['effort'])
    print(len(done),'/',len(tasks))
    sys.exit()
t=next((t for t in tasks if t['id'] not in done),None)
if not t: sys.exit(0)
n=t['id']
prompt=Path(t['file']).read_text()
if cmd==['next']: print(prompt)
elif cmd==['run']:
    sys.exit(subprocess.run(['codex','exec','-C',str(Path.cwd().parent),'-c','model_reasoning_effort="'+t['effort']+'"','-'],input='Read KindOps/AGENTS.md and KindOps/MONOREPO.md first. '+prompt,text=True).returncode)
elif cmd==['done',n]:
    p=Path('tracking/evidence/'+n+'.md')
    if not p.exists() or len(p.read_text().strip())<40: sys.exit('Record evidence in '+str(p))
    done.append(n)
    tmp=state.with_suffix('.tmp')
    tmp.write_text(json.dumps(done,indent=2)+'\n')
    tmp.replace(state)
    print('Completed',n)
else: sys.exit('next | status | run | done '+n)
