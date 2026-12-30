#!/usr/bin/env python3
"""Batched Brain→Soldier orchestration: all Brain plans first, then all Soldier solutions.

Avoids one cross-model swap per task (~20s each). Uses the same 20 sampled HumanEval
tasks and same prompts as eval_team_humaneval.py, compares against stored soldier_direct.
"""
import json,os,random,time
import pandas as pd
import eval_team_humaneval as e
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); EVAL=os.path.dirname(os.path.abspath(__file__)); OUT=os.path.join(EVAL,'results','p2_team_humaneval')
df=pd.read_parquet(os.path.join(EVAL,'sources','HumanEval.parquet')); ids=sorted(random.Random(20261230).sample(range(len(df)),20))
plans={}
print('phase 1: Brain plans (batch)',flush=True)
tphase=time.monotonic()
for j,i in enumerate(ids,1):
 it=df.iloc[int(i)]; t=time.monotonic()
 try:
  plan,u,_=e.ask('brain',[e.system_planner(),{'role':'user','content':it['prompt']}],'none',256); plans[int(i)]={'plan':plan,'usage':u,'wall':time.monotonic()-t}
 except Exception as ex: plans[int(i)]={'plan':'','usage':{},'wall':time.monotonic()-t,'error':repr(ex)}
 print(f'plan {j:02d}/20 {it["task_id"]} {plans[int(i)]["wall"]:.1f}s chars={len(plans[int(i)]["plan"])}',flush=True)
print('phase1 total',round(time.monotonic()-tphase,1),flush=True)
passed=0
with open(os.path.join(OUT,'team_batched.jsonl'),'w',encoding='utf-8') as f:
 for j,i in enumerate(ids,1):
  it=df.iloc[int(i)]; p=plans[int(i)]; t=time.monotonic(); rec={'arm':'team_batched','task_id':it['task_id'],'source_id':f'HumanEval/{i} (test row {i})'}
  try:
   code_text,u,code_wall=e.ask('soldier',[e.system_programmer(),{'role':'user','content':it['prompt']+'\n\nPlanner notes (use them to avoid mistakes):\n'+p['plan']+'\n\nWrite the complete correct implementation. Output only one Python code block.'}],'none',1024)
   code=e.extract_code(code_text,it['prompt'],it['entry_point']); ok,msg=e.run_tests(code,it['test'],it['entry_point']); rec.update({'passed':bool(ok),'test_message':msg,'code':code,'generated_text':code_text[:4000],'plan':p['plan'],'plan_chars':len(p['plan']),'plan_wall_seconds':round(p['wall'],2),'code_wall_seconds':round(code_wall,2),'wall_seconds':round(p['wall']+code_wall,2),'usage':{'plan':p['usage'],'code':u}})
  except Exception as ex: rec.update({'passed':False,'error':repr(ex),'wall_seconds':round(time.monotonic()-t,2)})
  rec['passed']=bool(rec.get('passed')); passed+=rec['passed']; rec['raw_index']=int(i)
  f.write(json.dumps(rec,ensure_ascii=False)+'\n'); f.flush(); print(f'[team_batched {j:02d}/20] {it["task_id"]} {"PASS" if rec["passed"] else "FAIL"} plan={rec.get("plan_wall_seconds",0)}s code={rec.get("code_wall_seconds",0)}s :: {str(rec.get("error") or rec.get("test_message") or "")[-70:]}',flush=True)
print('===== team_batched:',passed,'/20 passed =====',flush=True)
