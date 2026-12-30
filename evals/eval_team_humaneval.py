#!/usr/bin/env python3
"""P2 orchestration evaluation: Brain plans → Soldier executes on public HumanEval.

Arms:
  soldier_direct : Soldier writes the solution directly
  brain_direct   : Brain writes the solution directly (reference)
  team           : Brain produces implementation plan → Soldier writes solution from plan
Each generated program is executed against the official HumanEval test in an isolated
Python subprocess with a 5s timeout. Data: openai/openai_humaneval test parquet (164 tasks).
"""
import argparse, json, os, subprocess, sys, tempfile, time, urllib.request
import pandas as pd
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); EVAL=os.path.dirname(os.path.abspath(__file__))
BASE=os.environ.get('OMLX_GATEWAY_URL','http://127.0.0.1:8010').rstrip('/')
OUT=os.path.join(EVAL,'results','p2_team_humaneval')

def ask(model,msgs,effort,max_tokens,timeout=240):
    payload={'model':model,'messages':msgs,'max_tokens':max_tokens,'temperature':0,'reasoning_effort':effort,'stream':False}
    req=urllib.request.Request(BASE+'/v1/chat/completions',data=json.dumps(payload,ensure_ascii=False).encode(),headers={'Content-Type':'application/json','X-OMLX-Client':'eval'},method='POST')
    t=time.monotonic()
    with urllib.request.urlopen(req,timeout=timeout) as r: d=json.load(r)
    return d['choices'][0]['message'].get('content') or '', d.get('usage',{}), time.monotonic()-t

def extract_code(text,prompt,entry):
    import re
    blocks=re.findall(r'```(?:python|py)?\s*\n(.*?)```',text,re.S|re.I)
    code=(blocks[0] if blocks else text).strip()
    if f'def {entry}' in code or code.startswith(('from ','import ')):
        return code+'\n'
    if prompt.strip() in code:
        return code+'\n'
    return prompt+'\n'+code+'\n'

def run_tests(code,test,entry):
    script=code+'\n\n'+test+f'\n\ncheck({entry})\n'
    with tempfile.TemporaryDirectory(prefix='he_team_') as td:
        try:
            r=subprocess.run([sys.executable,'-I','-c',script],cwd=td,timeout=5,capture_output=True,text=True)
            return r.returncode==0, (r.stderr or r.stdout)[-500:]
        except subprocess.TimeoutExpired:
            return False,'timeout 5s'

def system_programmer(): return {'role':'system','content':'You are an expert Python programmer. Solve the task exactly. Output just one Python code block containing the complete runnable function (include the given signature and any needed imports).'}
def system_planner(): return {'role':'system','content':'You are the planning Brain. Analyze the programming task and produce a concise but complete implementation plan: algorithm, edge cases, examples, complexity. Do not write the final solution code.'}

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--n',type=int,default=20); ap.add_argument('--seed',type=int,default=20261230); ap.add_argument('--arms',default='soldier_direct,team,brain_direct'); ap.add_argument('--outdir',default=OUT); args=ap.parse_args()
    os.makedirs(args.outdir,exist_ok=True)
    df=pd.read_parquet(os.path.join(EVAL,'sources','HumanEval.parquet'))
    import random
    ids=sorted(random.Random(args.seed).sample(range(len(df)),args.n))
    rows=[]
    for ai,arm in enumerate([a.strip() for a in args.arms.split(',') if a.strip()]):
        path=os.path.join(args.outdir,arm+'.jsonl'); passed=0
        print(f'\n===== ARM {arm} n={len(ids)} =====',flush=True)
        with open(path,'w',encoding='utf-8') as f:
            for j,i in enumerate(ids,1):
                it=df.iloc[int(i)]; prompt=it['prompt']; task_id=it['task_id']; entry=it['entry_point']; rec={'arm':arm,'task_id':task_id,'source_id':f'HumanEval/{i} (test row {i})'}
                t=time.monotonic(); usage_total={}; plan=''
                try:
                    if arm=='soldier_direct':
                        code_text,u,_=ask('soldier',[system_programmer(),{'role':'user','content':prompt+'\n\nComplete this function correctly. Output the complete code in one Python block.'}],'none',1024); usage_total=u
                    elif arm=='brain_direct':
                        code_text,u,_=ask('brain',[system_programmer(),{'role':'user','content':prompt+'\n\nComplete this function correctly. Output the complete code in one Python block.'}],'low',1024); usage_total=u
                    elif arm=='team':
                        plan,up,_=ask('brain',[system_planner(),{'role':'user','content':prompt}],'none',256)
                        code_text,us,_=ask('soldier',[system_programmer(),{'role':'user','content':prompt+'\n\nPlanner notes (use them to avoid mistakes):\n'+plan+'\n\nWrite the complete correct implementation. Output only one Python code block.'}],'none',1024)
                        usage_total={'plan':up,'code':us}; rec['plan']=plan
                    else: raise ValueError('unknown arm '+arm)
                    code=extract_code(code_text,prompt,entry); ok,msg=run_tests(code,it['test'],entry)
                    rec.update({'passed':bool(ok),'test_message':msg,'code':code,'generated_text':code_text[:4000],'plan_chars':len(plan),'wall_seconds':round(time.monotonic()-t,2),'usage':usage_total})
                except Exception as e: rec.update({'passed':False,'error':repr(e),'wall_seconds':round(time.monotonic()-t,2)})
                rec['passed']=bool(rec.get('passed')); passed+=rec['passed']; rec['raw_index']=int(i)
                f.write(json.dumps(rec,ensure_ascii=False)+'\n'); f.flush()
                print(f'[{arm} {j:02d}/{len(ids)}] {task_id} {"PASS" if rec["passed"] else "FAIL"} {rec["wall_seconds"]:.1f}s plan_chars={rec.get("plan_chars",0)} :: {str(rec.get("error") or rec.get("test_message") or "")[-80:]}',flush=True)
        print(f'===== {arm}: {passed}/{len(ids)} passed =====',flush=True)
    json.dump({'n':args.n,'seed':args.seed,'ids':ids,'arms':list(dict.fromkeys([a for a in args.arms.split(',')]))},open(os.path.join(args.outdir,'tasks.json'),'w'))
if __name__=='__main__': main()
