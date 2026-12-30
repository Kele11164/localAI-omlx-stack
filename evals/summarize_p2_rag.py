#!/usr/bin/env python3
"""Compare P2 90-question security baseline with the CWE/WSTG BM25 RAG arm."""
import json, os, statistics
from collections import Counter
ROOT=os.path.dirname(os.path.abspath(__file__)); RES=os.path.join(ROOT,'results','p2_security'); RAG=os.path.join(ROOT,'results','p2_security_rag')
CATS=['pentest','web','secrets']
def read(path): return [json.loads(l) for l in open(path,encoding='utf-8') if l.strip()]
out={'suite':'p2_security_rag','top_k':4,'models':{},'by_category':{}}
for mk in ('brain','soldier'):
    base=read(os.path.join(RES,f'{mk}.jsonl')); rag=read(os.path.join(RAG,f'{mk}.jsonl')); b={x['id']:x for x in base}; r={x['id']:x for x in rag}
    out['models'][mk]={'baseline_passed':sum(x['passed'] for x in base),'rag_passed':sum(x['passed'] for x in rag),'n':len(base),
                       'baseline_median_wall_s':round(statistics.median(x['wall_seconds'] for x in base),2),
                       'rag_median_wall_s':round(statistics.median(x['wall_seconds'] for x in rag),2),
                       'baseline_mean_prompt_tokens':round(statistics.mean(x.get('prompt_tokens') or 0 for x in base),1),
                       'rag_mean_prompt_tokens':round(statistics.mean(x.get('prompt_tokens') or 0 for x in rag),1),
                       'gains':[k for k in r if r[k]['passed'] and not b[k]['passed']], 'losses':[k for k in r if b[k]['passed'] and not r[k]['passed']]}
    out['by_category'][mk]={c:{'baseline':sum(x['passed'] for x in base if x['category']==c),'rag':sum(x['passed'] for x in rag if x['category']==c),'n':sum(1 for x in base if x['category']==c)} for c in CATS}
    src=Counter(s['title'] for x in rag for s in x.get('rag_sources',[])); out['models'][mk]['top_retrieved_titles']=src.most_common(8)
json.dump(out,open(os.path.join(RAG,'summary.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=2)
L=['# P2 · Security RAG pilot (CWE 5.1 + OWASP WSTG BM25)\n',
   'Corpus: official CWE 5.1 XML catalog (985 chunks) + OWASP WSTG master Markdown (2,301 chunks) = **3,286 chunks**. Dependency-free BM25 (k1=1.5,b=0.75), question+options as query, top-4 diverse excerpts (max2 per source document), each excerpt includes title/URL; prompt asks the model to use references when relevant. Same 90 SecEval questions, temperature0, default effort; only retrieval context changed.\n',
   '| Model | Baseline | RAG | Δ | Baseline median wall | RAG median wall | Prompt tokens base→RAG |\n|---|---:|---:|---:|---:|---:|---:|']
for mk,name in [('brain','🧠 Brain'),('soldier','🪖 Soldier')]:
    x=out['models'][mk]; L.append(f"| {name} | {x['baseline_passed']}/90 | {x['rag_passed']}/90 | {x['rag_passed']-x['baseline_passed']:+d} | {x['baseline_median_wall_s']}s | {x['rag_median_wall_s']}s | {x['baseline_mean_prompt_tokens']:.0f}→{x['rag_mean_prompt_tokens']:.0f} |")
L.append('\n| Category | Baseline Brain | RAG Brain | Baseline Soldier | RAG Soldier |\n|---|---:|---:|---:|---:|')
for c in CATS:
    b=out['by_category']['brain'][c]; s=out['by_category']['soldier'][c]; L.append(f"| {c} | {b['baseline']}/{b['n']} | {b['rag']}/{b['n']} | {s['baseline']}/{s['n']} | {s['rag']}/{s['n']} |")
L.append('\n## Gains / losses')
for mk,name in [('brain','🧠 Brain'),('soldier','🪖 Soldier')]:
    x=out['models'][mk]; L.append(f"- **{name}**: +{len(x['gains'])} gains {x['gains']}; -{len(x['losses'])} losses {x['losses']}")
L.append('\n## Readout\n')
L.append('RAG is scored by the same exact-MCQ grader as baseline. A positive Δ means the referenced excerpts helped on this sample; noisy single-question swaps are expected. Full per-question retrieval citations are stored in each RAG JSONL row under `rag_sources`. No questions were authored; queries are the original SecEval question/choices and references are public CWE/WSTG docs.\n')
open(os.path.join(RAG,'REPORT.md'),'w',encoding='utf-8').write('\n'.join(L)+'\n')
print('\n'.join(L[:8]))
