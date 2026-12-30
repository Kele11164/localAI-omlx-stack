#!/usr/bin/env python3
import json,math,os,statistics
from collections import defaultdict
ROOT=os.path.dirname(os.path.abspath(__file__)); RES=os.path.join(ROOT,'results','p2_extended')
def wilson(k,n,z=1.96):
 if n==0:return(0,0)
 p=k/n;den=1+z*z/n;c=(p+z*z/(2*n))/den;h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/den;return round(100*max(0,c-h),1),round(100*min(1,c+h),1)
def st(rows):
 n=len(rows);k=sum(bool(r['passed']) for r in rows);return {'n':n,'passed':k,'pct':round(100*k/n,1),'ci':wilson(k,n),'median_wall_s':round(statistics.median(r['wall_seconds'] for r in rows),2) if rows else None}
def main():
 qs=json.load(open(os.path.join(ROOT,'questions_p2_extended.json'),encoding='utf-8')); qby={q['id']:q for q in qs}
 out={'suite':'p2_extended','n':len(qs),'models':{},'by_category':{},'by_benchmark':{}}
 for mk in ('brain','soldier'):
  rows=[json.loads(l) for l in open(os.path.join(RES,f'{mk}.jsonl'),encoding='utf-8')]
  out['models'][mk]=st(rows)
  out['by_category'][mk]={c:st([r for r in rows if r['category']==c]) for c in sorted(set(r['category'] for r in rows))}
  out['by_benchmark'][mk]={b:st([r for r in rows if qby[r['id']]['benchmark']==b]) for b in sorted(set(q['benchmark'] for q in qs))}
 json.dump(out,open(os.path.join(RES,'summary.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=2)
 L=['# P2 · extended cross-domain suite (90 new public questions)\n',
    'Composition: **45 new IFEval** single-instruction prompts (7 instruction types), **15 new LongMemEval oracle** questions (5 types), **18 extra GSM8K** test rows, **12 extra BBH** test rows. Existing original 53 items excluded; deterministic sampling seed 20261230. Public sources only.\n',
    '| Metric | 🧠 Brain | 🪖 Soldier |\n|---|---:|---:|']
 for k,lab in [('pct','Pass rate (%)'),('passed','Passed'),('n','Questions'),('median_wall_s','Median wall (s)')]:
  L.append(f"| {lab} | {out['models']['brain'].get(k)} | {out['models']['soldier'].get(k)} |")
 b=out['models']['brain'];s=out['models']['soldier'];L.append(f"| Wilson 95% CI | {b['ci'][0]}–{b['ci'][1]}% | {s['ci'][0]}–{s['ci'][1]}% |\n")
 L.append('## By benchmark\n\n| Benchmark | n | 🧠 Brain | 🪖 Soldier |\n|---|---:|---:|---:|')
 for bm,v in out['by_benchmark']['brain'].items():
  w=out['by_benchmark']['soldier'][bm];L.append(f"| {bm} | {v['n']} | {v['passed']}/{v['n']} · {v['pct']}% | {w['passed']}/{w['n']} · {w['pct']}% |")
 L.append('\n## By category\n\n| Category | n | 🧠 Brain | 🪖 Soldier |\n|---|---:|---:|---:|')
 for c,v in out['by_category']['brain'].items():
  w=out['by_category']['soldier'][c];L.append(f"| {c} | {v['n']} | {v['passed']}/{v['n']} · {v['pct']}% | {w['passed']}/{w['n']} · {w['pct']}% |")
 L.append('\n`ifeval_ext` generic grader implements single-instruction checks for no_comma, lowercase, JSON, bullet count, word-count bounds, forbidden words, and keyword existence. All 45 new IFEval prompts are official `google/IFEval` rows; `run_eval.py --questions` selects the suite. Raw per-question results in `evals/results/p2_extended/{brain,soldier}.jsonl`.\n')
 open(os.path.join(RES,'REPORT.md'),'w',encoding='utf-8').write('\n'.join(L)+'\n')
 print('\n'.join(L[:20]))
if __name__=='__main__': main()
