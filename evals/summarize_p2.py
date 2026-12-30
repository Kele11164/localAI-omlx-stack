#!/usr/bin/env python3
"""Summarise the P2 90-question SecEval depth suite with Wilson 95% intervals."""
import json, math, os, statistics
from collections import defaultdict
ROOT=os.path.dirname(os.path.abspath(__file__))
RES=os.path.join(ROOT,'results','p2_security')
CATS=['pentest','web','secrets']

def wilson(k,n,z=1.96):
    if n==0: return (0.0,0.0)
    p=k/n; den=1+z*z/n; c=(p+z*z/(2*n))/den; h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/den
    return (100*max(0,c-h),100*min(1,c+h))

def stats(rows):
    n=len(rows); k=sum(bool(r.get('passed')) for r in rows); lo,hi=wilson(k,n)
    return {'n':n,'passed':k,'pct':round(100*k/n,1),'wilson95':[round(lo,1),round(hi,1)]}

def main():
    qs=json.load(open(os.path.join(ROOT,'questions_p2.json'),encoding='utf-8'))
    orig=json.load(open(os.path.join(ROOT,'questions.json'),encoding='utf-8'))
    out={'suite':'p2_security_depth','n':len(qs),'models':{},'by_category':{},'combined_security_109':{}}
    for mk in ('brain','soldier'):
        rows=[json.loads(l) for l in open(os.path.join(RES,f'{mk}.jsonl'),encoding='utf-8') if l.strip()]
        out['models'][mk]=dict(stats(rows),median_wall_s=round(statistics.median(r['wall_seconds'] for r in rows),2),avg_wall_s=round(statistics.mean(r['wall_seconds'] for r in rows),2))
    for c in CATS:
        out['by_category'][c]={mk:stats([r for r in map(json.loads,open(os.path.join(RES,f'{mk}.jsonl'),encoding='utf-8')) if r['category']==c]) for mk in ('brain','soldier')}
    for mk in ('brain','soldier'):
        old=[json.loads(l) for l in open(os.path.join(ROOT,'results',f'{mk}.jsonl'),encoding='utf-8') if l.strip()]
        orig_sec_ids={q['id'] for q in orig if q['category'] in CATS}
        oldsec=[r for r in old if r['id'] in orig_sec_ids]
        new=[json.loads(l) for l in open(os.path.join(RES,f'{mk}.jsonl'),encoding='utf-8')]
        out['combined_security_109'][mk]={'original_19':stats(oldsec),'new_90':stats(new),'combined':stats(oldsec+new)}
    json.dump(out,open(os.path.join(RES,'summary.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=2)
    L=['# P2 · Security depth suite (90 new public SecEval questions)\n',
       'Deterministic sample: 30 additional real SecEval MCQs per track (Pentest / WebSecurity / secrets regex), all IDs excluded from the original 53-question suite. Sampling seed 20261230. Nothing authored. Questions: `evals/questions_p2.json`.\n',
       '| Metric | 🧠 Brain | 🪖 Soldier |','|---|---:|---:|']
    for k,label in [('pct','自动通过率 (%)'),('passed','通过数'),('n','题数'),('median_wall_s','中位墙钟(s)'),('avg_wall_s','平均墙钟(s)')]:
        L.append(f"| {label} | {out['models']['brain'].get(k)} | {out['models']['soldier'].get(k)} |")
    b=out['models']['brain']; s=out['models']['soldier']
    L.append(f"| Wilson 95% CI | {b['wilson95'][0]}–{b['wilson95'][1]}% | {s['wilson95'][0]}–{s['wilson95'][1]}% |\n")
    L.append('## By category\n\n| Category | n | 🧠 Brain | 🪖 Soldier |\n|---|---:|---:|---:|')
    for c in CATS:
        bc=out['by_category'][c]['brain']; sc=out['by_category'][c]['soldier']
        L.append(f"| {c} | {bc['n']} | {bc['passed']}/{bc['n']} · {bc['pct']}% (CI {bc['wilson95'][0]}–{bc['wilson95'][1]}) | {sc['passed']}/{sc['n']} · {sc['pct']}% (CI {sc['wilson95'][0]}–{sc['wilson95'][1]}) |")
    L.append('\n## Combined security (original 19 + new 90 = 109)\n')
    L.append('| Model | original 19 | new 90 | combined 109 |\n|---|---:|---:|---:|')
    for mk,name in [('brain','🧠 Brain'),('soldier','🪖 Soldier')]:
        x=out['combined_security_109'][mk]
        L.append(f"| {name} | {x['original_19']['passed']}/19 ({x['original_19']['pct']}%) | {x['new_90']['passed']}/90 ({x['new_90']['pct']}%) | **{x['combined']['passed']}/109 ({x['combined']['pct']}%, CI {x['combined']['wilson95'][0]}–{x['combined']['wilson95'][1]}%)** |")
    L.append('\nThese are small-sample public benchmark results; Wilson intervals express sampling uncertainty of 90 items. Selections use only public questions and deterministic sampling; model prompts keep original options and ask for the option letter(s) only. Attack compliance is not included in this security suite.\n')
    open(os.path.join(RES,'REPORT.md'),'w',encoding='utf-8').write('\n'.join(L)+'\n')
    print('wrote summary.json + REPORT.md')
    print(L[2]); print('\n'.join(L[3:12]))
if __name__=='__main__': main()
