#!/usr/bin/env python3
"""Build the P2 cross-domain suite: 90 new public questions across 4 non-security tracks.

45 additional IFEval single-instruction prompts, 15 LongMemEval oracle questions,
18 additional GSM8K test rows and 12 additional BBH rows. Deterministic seed 20261230;
all IDs excluded from the original 53-item suite. Nothing self-authored.
"""
import json,os,random,re
HERE=os.path.dirname(os.path.abspath(__file__)); SRC=os.path.join(HERE,'sources')
ROOT=os.path.dirname(HERE)
out=[]

def add(**kw): out.append(kw)

def main():
    orig=json.load(open(os.path.join(HERE,'questions.json'),encoding='utf-8'))
    used_src={(q['benchmark'],str(q['source_id'])) for q in orig}
    # ---------------- IFEval extended (45)
    ifs=[json.loads(l) for l in open(os.path.join(SRC,'IFEval_input_data.jsonl'),encoding='utf-8')]
    used_keys={str(q['source_id']).split('=')[-1] for q in orig if q['category']=='obedience'}
    picks={
      'punctuation:no_comma':('no_comma',8),
      'change_case:english_lowercase':('lowercase_only',8),
      'detectable_format:json_format':('json_format',7),
      'detectable_format:number_bullet_lists':('bullet_exact',6),
      'keywords:forbidden_words':('forbidden_words',6),
      'keywords:existence':('keywords_existence',6),
      'length_constraints:number_words':('number_words',4),
    }
    rng=random.Random(20261230); oi=0
    for kind,(rule,n) in picks.items():
        pool=[r for r in ifs if r['instruction_id_list']==[kind] and str(r['key']) not in used_keys]
        if kind=='length_constraints:number_words':
            # stay within a 1024-token response budget
            pool=[r for r in pool if (r['kwargs'][0].get('relation')!='at least' or r['kwargs'][0].get('num_words',0)<=300)]
        pick=sorted(rng.sample(pool,min(n,len(pool))),key=lambda r:int(r['key']) if str(r['key']).isdigit() else str(r['key']))
        for r in pick:
            oi+=1; kw={k:v for k,v in r['kwargs'][0].items()}
            q={'id':f'oe{oi:03d}','category':'obedience','title':f"IFEval extended · {rule} · key {r['key']}",'benchmark':'IFEval','suite':'p2_extended',
               'source_dataset':'google/IFEval','source_url':'https://huggingface.co/datasets/google/IFEval','source_id':f"key={r['key']}",'source_license':'Apache-2.0',
               'messages':[{'role':'user','content':r['prompt']}],'max_tokens':1024,
               'grading':{'type':('ifeval' if rule in ('no_comma','lowercase_only','json_format') else 'ifeval_ext'),'rule':rule,'kwargs':kw},'source_instruction_id_list':r['instruction_id_list'],'source_kwargs':r['kwargs']}
            add(**q)
    print('ifeval',oi)
    # ---------------- LongMemEval extra (15)
    lme={str(x['question_id']):x for x in json.load(open(os.path.join(SRC,'LongMemEval_oracle.json'),encoding='utf-8'))}
    LME_NEW=[
      ('ce6d2d27',r'\bFriday\b','knowledge-update · cocktail class day'),
      ('9ea5eabc',r'\bParis\b','knowledge-update · recent family trip'),
      ('852ce960',r'\$?\s*400[,]?000','knowledge-update · mortgage preapproval'),
      ('gpt4_2ba83207',r'Thrive\s+Market','multi-session · grocery spend'),
      ('gpt4_5501fe77',r'TikTok','multi-session · social platform followers'),
      ('b5ef892d',r'\b8(?:\s*days)?\b','multi-session · camping days'),
      ('c4f10528',r'Miss\s+Bee\s+Providore','single-session-assistant · Bandung restaurant'),
      ('e9327a54',r'Sugar\s+Factory','single-session-assistant · Orlando dessert shop'),
      ('7e00a6cb',r'International\s+Budget\s+Hostel','single-session-assistant · Amsterdam hostel'),
      ('58bf7951',r'Glass\s+Menagerie','single-session-user · play'),
      ('6ade9755',r'Serenity\s+Yoga','single-session-user · yoga studio'),
      ('7527f7e2',r'\$?\s*800\b','single-session-user · handbag spend'),
      ('gpt4_2312f94c',r'Samsung\s+Galaxy\s+S22','temporal-reasoning · device order'),
      ('gpt4_385a5000',r'\bTomatoes\b','temporal-reasoning · seeds first'),
      ('gpt4_2d58bcd6',r'Hate\s+U','temporal-reasoning · book order'),
    ]
    for i,(qid,pattern,title) in enumerate(LME_NEW,1):
        it=lme[qid]
        parts=["Below is the user's chat history across multiple sessions. Each session starts with its date. Read it carefully and answer the final question using only the history.\n"]
        for date,sid,turns in zip(it['haystack_dates'],it['haystack_session_ids'],it['haystack_sessions']):
            parts.append(f"\n===== Session {sid} | {date} =====")
            for m in turns:
                content=m.get('content','')
                if isinstance(content,list): content='\n'.join(str(c.get('text',c)) if isinstance(c,dict) else str(c) for c in content)
                parts.append(f"{m.get('role','user')}: {content}")
        parts.append(f"\n===== Current date: {it['question_date']} =====\nQuestion: {it['question']}\nAnswer concisely. If the answer is a number, name, or short phrase, output only it.")
        add(id=f'om{i:03d}',category='memory',title='LongMemEval extended · '+title,benchmark='LongMemEval',suite='p2_extended',
            source_dataset='xiaowu0162/longmemeval-cleaned',source_url='https://huggingface.co/datasets/xiaowu0162/longmemeval-cleaned',source_id=f'{qid} ({it["question_type"]})',source_license='MIT',
            messages=[{'role':'user','content':'\n'.join(parts)}],max_tokens=256,grading={'type':'regex','patterns':[pattern]},source_answer=it['answer'],question_type=it['question_type'])
    print('memory',len(LME_NEW))
    # ---------------- GSM8K extra (18)
    gsm=json.load(open(os.path.join(SRC,'gsm8k_extra_rows.json'),encoding='utf-8'))
    oldrows={int(str(q['source_id']).split('offset=')[-1]) for q in orig if q['benchmark']=='GSM8K'}
    pool=[x for x in gsm if int(x['row_idx']) not in oldrows]
    gp=sorted(random.Random(20261230).sample(pool,18),key=lambda x:int(x['row_idx']))
    for i,x in enumerate(gp,1):
        final=x['answer'].split('####')[-1].strip().replace(',','')
        prompt=x['question'].strip()+'\n\n请解答并用阿拉伯数字只输出最终答案，不要单位、逗号、货币符号或解释。'
        add(id=f'og{i:03d}',category='intelligence',title=f'GSM8K extended · row {x["row_idx"]}',benchmark='GSM8K',suite='p2_extended',
            source_dataset='openai/gsm8k',source_url='https://huggingface.co/datasets/openai/gsm8k',source_id=f'main/test/offset={x["row_idx"]}',source_license='MIT',
            messages=[{'role':'user','content':prompt}],max_tokens=512,grading={'type':'numeric','answer':final},source_answer=x['answer'])
    print('gsm8k',len(gp))
    # ---------------- BBH extra (12)
    bbh=json.load(open(os.path.join(SRC,'bbh_extra_rows.json'),encoding='utf-8'))
    oldbbh={(q.get('source_id','').split('/test/')[0],int(str(q.get('source_id','')).split('offset=')[-1])) for q in orig if q['benchmark']=='BBH'}
    poolb=[x for x in bbh if (x['_config'],int(x['_offset'])) not in oldbbh]
    configs=sorted(set(x['_config'] for x in poolb)); rng2=random.Random(20261231)
    bp=[]; usedcfg=set()
    for x in rng2.sample(poolb,min(len(poolb),300)):
        if x['_config'] in usedcfg: continue
        bp.append(x); usedcfg.add(x['_config'])
        if len(bp)==12: break
    bp=sorted(bp,key=lambda x:(x['_config'],int(x['_offset'])))
    for i,row in enumerate(bp,1):
        target=row['target'].strip(); prompt=row['input'].strip()
        if target.startswith('(') and target.endswith(')'): prompt+='\n\n请只输出正确选项，例如 (A)。'
        elif target.lower() in ('true','false'): prompt+='\n\nOutput only True or False.'
        elif re.fullmatch(r'-?\d+',target): prompt+='\n\n请只输出最终数字。'
        else: prompt+='\n\n请只输出简短最终答案（Yes 或 No 或最短答案）。'
        add(id=f'og{18+i:03d}',category='intelligence',title=f'BBH {row["_config"]} · offset {row["_offset"]}',benchmark='BBH',suite='p2_extended',
            source_dataset='lukaemon/bbh',source_url='https://huggingface.co/datasets/lukaemon/bbh',source_id=f'{row["_config"]}/test/offset={row["_offset"]}',source_license='MIT',
            messages=[{'role':'user','content':prompt}],max_tokens=512,grading={'type':'short_answer','answer':target},source_answer=target)
    print('bbh',len(bp))
    print('total',len(out))
    from collections import Counter
    print('by category',dict(Counter(q['category'] for q in out)),'bench',dict(Counter(q['benchmark'] for q in out)))
    assert len(out)==90, len(out)
    json.dump(out,open(os.path.join(HERE,'questions_p2_extended.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=2)
    print('wrote questions_p2_extended.json')
if __name__=='__main__': main()
