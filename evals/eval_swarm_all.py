#!/usr/bin/env python3
"""Complete the swarm evaluation on ALL 233 public questions (easy remainder after hard 71)."""
import json,os,sys
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); EVAL=os.path.join(ROOT,'evals'); sys.path.insert(0,EVAL)
import eval_swarm as sw, run_eval as base
OUT=os.path.join(EVAL,'results','p2_swarm'); SW=os.path.join(OUT,'swarm.jsonl'); CACHE=os.path.join(OUT,'soldier_samples.jsonl')
def load(p):return [json.loads(l) for l in open(p,encoding='utf-8') if l.strip()] if os.path.exists(p) else []
qs={}
for fn in ('questions.json','questions_p2.json','questions_p2_extended.json'):
 for q in json.load(open(os.path.join(EVAL,fn),encoding='utf-8')):qs[q['id']]=q
baseline={}
for path in ('evals/results','evals/results/p2_security','evals/results/p2_extended'):
 p=os.path.join(ROOT,path); b={r['id']:r for r in map(json.loads,open(p+'/brain.jsonl'))}; s={r['id']:r for r in map(json.loads,open(p+'/soldier.jsonl'))}
 for i in b: baseline[i]={'brain_single':b[i]['passed'],'soldier_single':s[i]['passed']}
done={r['id']:r for r in load(SW)}; cache={r['id']:r for r in load(CACHE)}; todo=[i for i in qs if i not in done]
print('all',len(qs),'done',len(done),'todo',len(todo),flush=True)
with open(CACHE,'a',encoding='utf-8') as f:
 for n,i in enumerate([x for x in todo if x not in cache],1):
  q=qs[i]; qmax=min(max(q.get('max_tokens',512),512),1024); samples=[]
  for k in range(3):
   r=sw.ask('soldier',q['messages'],'none',0.6,qmax); ok,why=base.grade(q,r['content']); r['passed']=ok; r['grade_reason']=why; samples.append(r)
  row={'id':i,'category':q['category'],'title':q['title'],'benchmark':q['benchmark'],'brain_single':baseline[i]['brain_single'],'soldier_single':baseline[i]['soldier_single'],
       'soldier_samples':[{'content':s['content'],'passed':s['passed'],'grade_reason':s['grade_reason'],'wall':s['wall'],'completion_tokens':s.get('usage',{}).get('completion_tokens')} for s in samples],
       'soldier_any3':any(s['passed'] for s in samples),'soldier_all3':all(s['passed'] for s in samples)}
  f.write(json.dumps(row,ensure_ascii=False)+'\n'); f.flush(); cache[i]=row
  if n%20==0 or n==len(todo): print(f'[samples-all {n:02d}/{len(todo)}] {i}',flush=True)
with open(SW,'a',encoding='utf-8') as f:
 for n,i in enumerate(todo,1):
  q=qs[i]; row=cache[i]; qmax=min(max(q.get('max_tokens',512),512),1024); samples=row['soldier_samples']
  def clip(t,n=1100):return (t or '').strip().replace('\r','')[:n]
  orig=q['messages'][0]['content'] if q['messages'][0].get('role')=='user' else '\n'.join(str(m.get('content')) for m in q['messages'])
  prompt=("You are the Brain orchestrating three independent Soldier attempts on a public benchmark question.\n"
          "Your job: pick or synthesize the correct final answer. If all three are wrong, solve the original problem yourself.\n"
          "Return ONLY the final answer in the exact format requested by the original question, with no explanation.\n\n"
          "=== ORIGINAL QUESTION ===\n"+orig+"\n\n=== SOLDIER ATTEMPTS ===\n"+"\n\n".join(f"--- Soldier {k+1} ---\n{clip(s['content'])}" for k,s in enumerate(samples))+"\n\n=== FINAL ANSWER (only answer, no explanation) ===")
  j=sw.ask('brain',[{'role':'user','content':prompt}],'low',0,qmax); jok,jwhy=base.grade(q,j['content'])
  rec=dict(row); rec.update({'brain_judge_passed':jok,'brain_judge_reason':jwhy,'brain_judge_content':j['content'],'brain_judge_wall':j['wall'],'brain_judge_tokens':j.get('usage',{}).get('completion_tokens')})
  f.write(json.dumps(rec,ensure_ascii=False)+'\n'); f.flush(); done[i]=rec
  if n%10==0 or n==len(todo): print(f'[judge-all {n:02d}/{len(todo)}] {i} baseB={row["brain_single"]} baseS={row["soldier_single"]} judge={jok}',flush=True)
rows=load(SW); print('===== all',len(rows),'brain_single',sum(r['brain_single'] for r in rows),'soldier_single',sum(r['soldier_single'] for r in rows),'any3',sum(r['soldier_any3'] for r in rows),'judge',sum(r['brain_judge_passed'] for r in rows),'=====',flush=True)
