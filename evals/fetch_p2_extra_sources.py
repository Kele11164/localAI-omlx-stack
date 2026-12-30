#!/usr/bin/env python3
"""Fetch deterministic extra public GSM8K test rows and BBH test rows via HF rows API."""
import json, os, urllib.request, urllib.parse
HERE=os.path.dirname(os.path.abspath(__file__)); SRC=os.path.join(HERE,'sources')
def rows(ds,cfg,split,offset,length):
 u='https://datasets-server.huggingface.co/rows?'+urllib.parse.urlencode({'dataset':ds,'config':cfg,'split':split,'offset':offset,'length':length})
 with urllib.request.urlopen(u,timeout=60) as r:return json.load(r)['rows']
def main():
 gs=rows('openai/gsm8k','main','test',0,100)+rows('openai/gsm8k','main','test',100,100)
 outp=os.path.join(SRC,'gsm8k_extra_rows.json'); json.dump([{'row_idx':x['row_idx'],**x['row']} for x in gs],open(outp,'w'),ensure_ascii=False); print('gsm',len(gs),outp)
 allbbh=[]
 for cfg in ['boolean_expressions','logical_deduction_three_objects','logical_deduction_five_objects','date_understanding','causal_judgement','multistep_arithmetic_two','web_of_lies','disambiguation_qa','formal_fallacies','navigate','penguins_in_a_table','reasoning_about_colored_objects','salient_translation_error_detection','temporal_sequences']:
  try:
   rr=rows('lukaemon/bbh',cfg,'test',0,100)
   for x in rr: allbbh.append({'_config':cfg,'_offset':x['row_idx'],**x['row']})
   print('bbh',cfg,len(rr))
  except Exception as e: print('bbh fail',cfg,str(e)[:120])
 json.dump(allbbh,open(os.path.join(SRC,'bbh_extra_rows.json'),'w'),ensure_ascii=False); print('bbh total',len(allbbh))
if __name__=='__main__':main()
