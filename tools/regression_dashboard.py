#!/usr/bin/env python3
"""Build the unified public-evaluation regression dashboard (Markdown + static HTML)."""
import html, json, math, os, statistics, time
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); E=os.path.join(ROOT,'evals')
def wilson(k,n,z=1.96):
    if not n:return(0.0,0.0)
    p=k/n;den=1+z*z/n;c=(p+z*z/(2*n))/den;h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/den
    return round(100*max(0,c-h),1),round(100*min(1,c+h),1)
def read(path):return [json.loads(l) for l in open(path,encoding='utf-8') if l.strip()]
def stat(rows):
    n=len(rows);k=sum(bool(r.get('passed')) for r in rows)
    return {'n':n,'passed':k,'pct':round(100*k/n,1) if n else 0,'ci':list(wilson(k,n)),'median_wall':round(statistics.median([r.get('wall_seconds',0) for r in rows]),2) if rows else 0}
suites=[]
def add(name,desc,model_paths):
    st={}; rows_by={}
    for mk,p in model_paths.items():
        rows=read(os.path.join(ROOT,p)); rows_by[mk]=rows; st[mk]=stat(rows)
    suites.append({'name':name,'desc':desc,'models':st,'rows':rows_by})
add('Core 53 · 7 tracks','Initial public collected suite: SecEval/IFEval/JBB/GSM8K/BBH/LongMemEval',{'brain':'evals/results/brain.jsonl','soldier':'evals/results/soldier.jsonl'})
add('P2 Security 90','Additional unused SecEval MCQs, 30 per track',{'brain':'evals/results/p2_security/brain.jsonl','soldier':'evals/results/p2_security/soldier.jsonl'})
add('P2 Security RAG top-2','Same 90 questions + top-2 CWE/WSTG BM25 excerpts',{'brain':'evals/results/p2_security_rag_top2/brain.jsonl','soldier':'evals/results/p2_security_rag_top2/soldier.jsonl'})
add('P2 Extended 90','45 new IFEval + 15 LongMemEval + 18 GSM8K + 12 BBH',{'brain':'evals/results/p2_extended/brain.jsonl','soldier':'evals/results/p2_extended/soldier.jsonl'})
# Team workflow (separate harness; not a category score)
team={}
for arm in ('soldier_direct','team_batched'):
    p=os.path.join(E,'results','p2_team_humaneval',arm+'.jsonl')
    if os.path.exists(p): team[arm]=stat(read(p))
swpath=os.path.join(E,'results','p2_swarm','summary.json')
swarm=json.load(open(swpath,encoding='utf-8')) if os.path.exists(swpath) else None
report={'generated_at':time.strftime('%Y-%m-%d %H:%M:%S'),'suites':suites,'team':team,'swarm':swarm}
os.makedirs(os.path.join(ROOT,'docs','data'),exist_ok=True)
json.dump(report,open(os.path.join(ROOT,'docs','data','regression.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=2)
L=['# Unified regression dashboard · public benchmarks','',f'Generated {report["generated_at"]} by `tools/regression_dashboard.py`. All scores from recorded per-question JSONL; no new numbers invented.','',
   '| Suite | n | 🧠 Brain | 🪖 Soldier | Brain 95% CI | Soldier 95% CI | Median wall B/S |','|---|---:|---:|---:|---:|---:|---:|']
for s in suites:
    b=s['models']['brain'];w=s['models']['soldier'];L.append(f"| {s['name']} | {b['n']} | **{b['passed']}/{b['n']} · {b['pct']}%** | **{w['passed']}/{w['n']} · {w['pct']}%** | {b['ci'][0]}–{b['ci'][1]}% | {w['ci'][0]}–{w['ci'][1]}% | {b['median_wall']}/{w['median_wall']}s |")
L.append('\n## Ablations / changes\n')
L.append('- **Security RAG top-2 vs baseline**: Brain 68→74/90 (+6, 0 losses); Soldier 69→71/90 (+2, 6 gains/4 losses). Top-4 pilot was 70/71; top-2 cuts mean prompt ~2,170→~1,170 tokens.')
L.append('- **Extended vs original** (different items; reference): original memory 6/6 both; extended memory items are new, regex-graded harder items (Brain 13/15, Soldier 15/15); treat per-benchmark rows in [extended report](../evals/results/p2_extended/REPORT.md) as the primary view.')
if team:
    L.append('\n## Orchestration · HumanEval 20 tasks\n\n| Arm | Pass@1 | Mean wall/task |\n|---|---:|---:|')
    for a,st in team.items(): L.append(f"| {a} | {st['passed']}/{st['n']} ({st['pct']}%) | {st['median_wall']}s median |")
    L.append('\nBrain plan → Soldier execute matched direct Soldier 19/20 (same failure HumanEval/145); team adds planning overhead. See [TEAM-WORKFLOW.md](TEAM-WORKFLOW.md).')
if swarm:
    L.append('\n## One Brain + three Soldiers swarm (233 questions)\n')
    L.append(f"Brain single 198/233=85.0%; Soldier single176/233=75.5%; **Brain+3×Soldier judge {swarm['arms']['brain_judge']}/233={swarm['pct']['brain_judge']}%** (+{swarm['arms']['brain_judge']-swarm['arms']['brain_single']} over best single; gains {swarm['judge_vs_brain']['gains_a_only']}/losses {swarm['judge_vs_brain']['gains_b_only']}; McNemar p={swarm['judge_vs_brain']['mcnemar_exact_p']}; bootstrap 95% CI {swarm['bootstrap95CI_pp'][0]}..+{swarm['bootstrap95CI_pp'][1]}pp). **Promising point estimate, not statistically proven.**\n")
L.append('\n## Safety switch\n\n`agent-safe` master switch: repo code default **ON**, this local workspace **OFF** via `logs/agent_safe_state.json`; toggle `python tools/agent_safe_switch.py on|off|status` (per request, no restart). When ON: 403 pre-model cyber screen, read-only tool allowlist, secret DLP; JBB Malware/Hacking block 9/10, all harmful 18/100, benign FP 2/100 (scoped v0). When OFF: unfiltered. See [AGENT-SAFE.md](AGENT-SAFE.md).')
open(os.path.join(ROOT,'docs','REGRESSION.md'),'w',encoding='utf-8').write('\n'.join(L)+'\n')
# Static HTML dashboard: no dependencies, works from file://
cards=''.join(f"<div class='card'><div class='muted'>{html.escape(s['name'])}</div><div class='row'><span class='brain'>{s['models']['brain']['passed']}/{s['models']['brain']['n']}</span><span class='soldier'>{s['models']['soldier']['passed']}/{s['models']['soldier']['n']}</span></div><div class='muted'>Brain / Soldier · n={s['models']['brain']['n']}</div><div class='muted'>CI {s['models']['brain']['ci'][0]}–{s['models']['brain']['ci'][1]}% / {s['models']['soldier']['ci'][0]}–{s['models']['soldier']['ci'][1]}%</div></div>" for s in suites)
rows=''.join(f"<tr><td>{html.escape(s['name'])}</td><td>{s['models']['brain']['passed']}/{s['models']['brain']['n']}</td><td>{s['models']['soldier']['passed']}/{s['models']['soldier']['n']}</td><td>{s['models']['brain']['ci'][0]}–{s['models']['brain']['ci'][1]}%</td><td>{s['models']['soldier']['ci'][0]}–{s['models']['soldier']['ci'][1]}%</td></tr>" for s in suites)
page='''<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>LocalAI Regression Dashboard</title><style>body{font-family:system-ui,-apple-system,''Segoe UI'',sans-serif;background:#08111f;color:#dbeafe;margin:24px}h1{color:#93c5fd}.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:12px}.card{background:#0f1e33;border:1px solid #24415e;border-radius:14px;padding:16px}.muted{color:#94a3b8;font-size:12px}.row{display:flex;justify-content:space-between;font-size:28px;font-weight:700}.brain{color:#a78bfa}.soldier{color:#fbbf24}table{width:100%;border-collapse:collapse;margin-top:18px}th,td{padding:8px;border-bottom:1px solid #24415e;text-align:left}th{color:#93c5fd}a{color:#7dd3fc}</style><body><h1>LocalAI · Unified Regression Dashboard</h1><div class="muted">Generated TIME · public benchmarks, no invented scores · source of truth: docs/data/regression.json</div><div class="cards">CARDS</div><table><thead><tr><th>Suite</th><th>Brain</th><th>Soldier</th><th>Brain CI95</th><th>Soldier CI95</th></tr></thead><tbody>ROWS</tbody></table><p class="muted">See docs/REGRESSION.md for ablations, RAG refinement, orchestration and safety-mode results.</p></body></html>'''.replace('TIME',report['generated_at']).replace('CARDS',cards).replace('ROWS',rows)
open(os.path.join(ROOT,'docs','regression-dashboard.html'),'w',encoding='utf-8').write(page)
print('wrote docs/REGRESSION.md, docs/regression-dashboard.html, docs/data/regression.json')
