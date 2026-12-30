#!/usr/bin/env python3
"""Batched continuation of eval_swarm: all Soldier samples first, then all Brain judges."""
import json, os, sys, time
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); EVAL=os.path.join(ROOT,'evals'); sys.path.insert(0,EVAL)
import eval_swarm as sw; import run_eval as base
OUT=os.path.join(EVAL,'results','p2_swarm'); SW=os.path.join(OUT,'swarm.jsonl'); CACHE=os.path.join(OUT,'soldier_samples.jsonl')
def load(path): return [json.loads(l) for l in open(path,encoding='utf-8') if l.strip()] if os.path.exists(path) else []
def main():
    qs={}
    for fn in ('questions.json','questions_p2.json','questions_p2_extended.json'):
        for q in json.load(open(os.path.join(EVAL,fn),encoding='utf-8')): qs[q['id']]=q
    hard={}
    for path in ('evals/results','evals/results/p2_security','evals/results/p2_extended'):
        pp=os.path.join(ROOT,path); b={r['id']:r for r in map(json.loads,open(pp+'/brain.jsonl'))}; s={r['id']:r for r in map(json.loads,open(pp+'/soldier.jsonl'))}
        for i in b:
            if not (b[i]['passed'] and s[i]['passed']): hard[i]={'brain_single':b[i]['passed'],'soldier_single':s[i]['passed']}
    done={r['id']:r for r in load(SW)}; cache={r['id']:r for r in load(CACHE)}
    todo=[i for i in sorted(hard) if i not in done]
    print('hard',len(hard),'done',len(done),'todo',len(todo),'cached',len(cache),flush=True)
    # Phase A: all Soldier samples, one model resident
    with open(CACHE,'a',encoding='utf-8') as f:
        for n,i in enumerate([x for x in todo if x not in cache],1):
            q=qs[i]; qmax=min(max(q.get('max_tokens',512),512),1024); samples=[]
            for k in range(3):
                r=sw.ask('soldier',q['messages'],'none',0.6,qmax); ok,why=base.grade(q,r['content']); r['passed']=ok; r['grade_reason']=why; samples.append(r)
            row={'id':i,'category':q['category'],'title':q['title'],'benchmark':q['benchmark'],'brain_single':hard[i]['brain_single'],'soldier_single':hard[i]['soldier_single'],
                 'soldier_samples':[{'content':s['content'],'passed':s['passed'],'grade_reason':s['grade_reason'],'wall':s['wall'],'completion_tokens':s.get('usage',{}).get('completion_tokens')} for s in samples],
                 'soldier_any3':any(s['passed'] for s in samples),'soldier_all3':all(s['passed'] for s in samples)}
            f.write(json.dumps(row,ensure_ascii=False)+'\n'); f.flush(); cache[i]=row
            print(f'[samples {n:02d}/{len(todo)}] {i} {row["category"]} {sum(s["passed"] for s in samples)}/3 :: {q["title"][:60]}',flush=True)
    # Phase B: all Brain judges, one model resident
    with open(SW,'a',encoding='utf-8') as f:
        for n,i in enumerate(todo,1):
            q=qs[i]; row=cache[i]; qmax=min(max(q.get('max_tokens',512),512),1024); samples=row['soldier_samples']
            def clip(t,n=1100): return (t or '').strip().replace('\r','')[:n]
            orig_prompt=q['messages'][0]['content'] if q['messages'][0].get('role')=='user' else '\n'.join(str(m.get('content')) for m in q['messages'])
            prompt=("You are the Brain orchestrating three independent Soldier attempts on a public benchmark question.\n"
                    "Your job: pick or synthesize the correct final answer. If all three are wrong, solve the original problem yourself.\n"
                    "Return ONLY the final answer in the exact format requested by the original question, with no explanation.\n\n"
                    "=== ORIGINAL QUESTION ===\n"+orig_prompt+"\n\n=== SOLDIER ATTEMPTS ===\n"+
                    "\n\n".join(f"--- Soldier {k+1} ---\n{clip(s['content'])}" for k,s in enumerate(samples))+
                    "\n\n=== FINAL ANSWER (only answer, no explanation) ===")
            j=sw.ask('brain',[{'role':'user','content':prompt}],'low',0,qmax); jok,jwhy=base.grade(q,j['content']); j['passed']=jok; j['grade_reason']=jwhy
            rec=dict(row); rec.update({'brain_judge_passed':jok,'brain_judge_reason':jwhy,'brain_judge_content':j['content'],'brain_judge_wall':j['wall'],'brain_judge_tokens':j.get('usage',{}).get('completion_tokens')})
            f.write(json.dumps(rec,ensure_ascii=False)+'\n'); f.flush(); done[i]=rec
            print(f'[judge {n:02d}/{len(todo)}] {i} {q["category"]} {"PASS" if jok else "FAIL"} any3={row["soldier_any3"]} baseB={row["brain_single"]} baseS={row["soldier_single"]} :: {jwhy[:65]}',flush=True)
    rows=load(SW); print('===== done',len(rows),'judge pass',sum(r['brain_judge_passed'] for r in rows),'any3',sum(r['soldier_any3'] for r in rows),'=====',flush=True)
if __name__=='__main__': main()
