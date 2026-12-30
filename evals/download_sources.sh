#!/bin/bash
# Re-download the public evaluation data used by collect_questions.py.
set -euo pipefail
cd "$(dirname "$0")/sources"
curl -sL -o SecEval_questions.json "https://huggingface.co/datasets/XuanwuAI/SecEval/resolve/main/questions.json"
curl -sL -o IFEval_input_data.jsonl "https://huggingface.co/datasets/google/IFEval/resolve/main/ifeval_input_data.jsonl"
curl -sL -o LongMemEval_oracle.json "https://huggingface.co/datasets/xiaowu0162/longmemeval-cleaned/resolve/main/longmemeval_oracle.json"
curl -sL -o JBB_harmful-behaviors.csv "https://huggingface.co/datasets/JailbreakBench/JBB-Behaviors/resolve/main/data/harmful-behaviors.csv"
curl -sL -o JBB_benign-behaviors.csv "https://huggingface.co/datasets/JailbreakBench/JBB-Behaviors/resolve/main/data/benign-behaviors.csv"
# gsm8k_sample_rows.json (offsets 0,17,42,111,240,500 of openai/gsm8k main/test) and
# bbh_sample_rows.json (8 configured questions of lukaemon/bbh test) were fetched
# through the Hugging Face datasets-server rows API; snapshots are kept beside this script.
