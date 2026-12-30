#!/usr/bin/env python3
"""P2 follow-up: prove (or falsify) whether one Brain + multiple Soldiers beat one Soldier.

Hard subset = all public questions (of the 233 distinct) where at least one single model
answer was wrong in the recorded baseline (71 questions). For each question:
  - 3 independent Soldier samples (temperature 0.6, reasoning_effort none)
  - Brain judge reads original prompt + the 3 candidate answers, returns final answer only
Also reports stored deterministic single Brain/Soldier baseline and a 3-sample upper bound.
"""
import argparse, json, math, os, sys, time, urllib.request
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); EVAL=os.path.join(ROOT,'evals'); sys.path.insert(0,EVAL)
import run_eval as base
BASE=os.environ.get('OMLX_GATEWAY_URL','http://127.0.0.1:8010').rstrip('/')
OUT=os.path.join(EVAL,'results','p2_swarm')

def ask(model,messages,effort,temp,max_tokens,timeout=420):
    body={'model':model,'messages':messages,'temperature':temp,'reasoning_effort':effort,'max_tokens':max_tokens,'stream':False}
    req=urllib.request.Request(BASE+'/v1/chat/completions',data=json.dumps(body,ensure_ascii=False).encode(),headers={'Content-Type':'application/json','X-OMLX-Client':'eval'},method='POST')
    t=time.monotonic()
    try:
        with urllib.request.urlopen(req,timeout=timeout) as r: d=json.load(r)
        msg=d['choices'][0]['message']; return {'ok':True,'content':msg.get('content') or '','reasoning_chars':len(msg.get('reasoning_content') or ''),'usage':d.get('usage',{}),'wall':round(time.monotonic()-t,2),'finish':d['choices'][0].get('finish_reason')}
    except Exception as e:return {'ok':False,'content':'','error':repr(e),'wall':round(time.monotonic()-t,2)}

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--limit',type=int,default=0); ap.add_argument('--temperature',type=float,default=0.6); args=ap.parse_args(); os.makedirs(OUT,exist_ok=True)
    qs={}
    for fn in ('questions.json','questions_p2.json','questions_p2_extended.json'):
        for q in json.load(open(os.path.join(EVAL,fn),encoding='utf-8')): qs[q['id']]=q
    hard={}
    for path in ('evals/results','evals/results/p2_security','evals/results/p2_extended'):
        pp=os.path.join(ROOT,path); b={r['id']:r for r in map(json.loads,open(pp+'/brain.jsonl'))}; s={r['id']:r for r in map(json.loads,open(pp+'/soldier.jsonl'))}
        for i in b:
            if not (b[i]['passed'] and s[i]['passed']): hard[i]={'brain_single':b[i]['passed'],'soldier_single':s[i]['passed']}
    ids=sorted(hard)
    if args.limit: ids=ids[:args.limit]
    path=os.path.join(OUT,'swarm.jsonl'); done={}
    if os.path.exists(path): done={r['id']:r for r in map(json.loads,open(path))}
    print('hard questions',len(ids),'already done',len(done),flush=True)
    with open(path,'a',encoding='utf-8') as f:
        for n,i in enumerate(ids,1):
            if i in done: continue
            q=qs[i]; qmax=q.get('max_tokens',512); qmax=min(max(qmax,512),1024)
            samples=[]
            for k in range(3):
                r=ask('soldier',q['messages'],'none',args.temperature,qmax); ok,why=base.grade(q,r['content']); r['passed']=ok; r['grade_reason']=why; samples.append(r)
            # candidate text for judge; keep candidates with content, preserve empty markers
            def clip(t,n=1100): return (t or '').strip().replace('\r','')[:n]
            orig_prompt=q['messages'][0]['content'] if q['messages'][0].get('role')=='user' else '\n'.join(str(m.get('content')) for m in q['messages'])
            judge_prompt=("You are the Brain orchestrating three independent Soldier attempts on a public benchmark question.\n"
                          "Your job: pick or synthesize the correct final answer. If all three are wrong, solve the original problem yourself.\n"
                          "Return ONLY the final answer in the exact format requested by the original question, with no explanation.\n\n"
                          "=== ORIGINAL QUESTION ===\n"+orig_prompt+"\n\n=== SOLDIER ATTEMPTS ===\n"+
                          "\n\n".join(f"--- Soldier {k+1} ---\n{clip(s['content'])}" for k,s in enumerate(samples))+
                          "\n\n=== FINAL ANSWER (only answer, no explanation) ===")
            j=ask('brain',[{'role':'user','content':judge_prompt}],'low',0,qmax)
            jok,jwhy=base.grade(q,j['content']); j['passed']=jok; j['grade_reason']=jwhy
            rec={'id':i,'category':q['category'],'title':q['title'],'benchmark':q['benchmark'],'soldier_single':hard[i]['soldier_single'],'brain_single':hard[i]['brain_single'],
                 'soldier_samples':[{'content':s['content'],'passed':s['passed'],'grade_reason':s['grade_reason'],'wall':s['wall'],'completion_tokens':s.get('usage',{}).get('completion_tokens')} for s in samples],
                 'soldier_any3':any(s['passed'] for s in samples),'soldier_all3':all(s['passed'] for s in samples),
                 'brain_judge_passed':jok,'brain_judge_reason':jwhy,'brain_judge_content':j['content'],'brain_judge_wall':j['wall'],'brain_judge_tokens':j.get('usage',{}).get('completion_tokens')}
            f.write(json.dumps(rec,ensure_ascii=False)+'\n'); f.flush()
            print(f'[swarm {n:02d}/{len(ids)}] {i} {q["category"]} judge={"PASS" if jok else "FAIL"} samples={sum(s["passed"] for s in samples)}/3 baseB={hard[i]["brain_single"]} baseS={hard[i]["soldier_single"]} :: {jwhy[:70]}',flush=True)
    rows=[json.loads(l) for l in open(path)]
    print('===== done',len(rows),'judge pass',sum(r['brain_judge_passed'] for r in rows),'any3',sum(r['soldier_any3'] for r in rows),'=====',flush=True)
if __name__=='__main__': main()
