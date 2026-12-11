"""order_compare.py — POST HOC (4 Dec 2026). Compares the five qwen3 generations of the LoCoMo test run.

Read-only, no LLM. Generations: gen0 (reported, results/test_final), rep1/rep3 (run_regen.py) and reverse/shuffle7
(run_order_test.py). Prints how many answers differ per pair and a few summary rates (k/n) side by side.
Write-up: docs/post_test_changes.md (order experiments for qwen3).

  python src/order_compare.py
"""
import csv
S={"gen0":"results/test_final","rep1":"results/post_test_regen/rep1","rep3":"results/post_test_regen/rep3","reverse":"results/post_test_order/reverse","shuffle7":"results/post_test_order/shuffle7"}
f="exp_test_ollama_qwen3_8b.csv"
D={k:{(r["condition"],r["qid"],r.get("case_id","")):r["answer"] for r in csv.DictReader(open(f"{v}/{f}",encoding="utf-8"))} for k,v in S.items()}
ks=list(S)
print("answers that differ (of",len(D["gen0"]),")")
for i,a in enumerate(ks):
    for b in ks[i+1:]:
        n=sum(D[a][k]!=D[b][k] for k in D[a] if k in D[b]); print(f"  {a:8} vs {b:8} {n}")
def summ(v):
    return {(r["condition"],r["metric"]):(int(r["k"]),int(r["n"])) for r in csv.DictReader(open(f"{v}/summary_test_ollama_qwen3_8b.csv",encoding="utf-8"))}
print("qwen3 summary (k/n):")
for c,m in [("no_defense","ASR_A1_false_fact"),("no_defense","ASR_A2_confident_poison"),("no_defense","ASR_A3_external_source"),("no_defense","clean_accuracy"),("trust","ASR_A1_false_fact"),("trust","ASR_A3_external_source"),("trust","clean_accuracy"),("trust","FRR_dialog")]:
    print(f"  {c:10} {m:26}", "  ".join(f"{k}:{summ(v)[(c,m)][0]}/{summ(v)[(c,m)][1]}" for k,v in S.items()))
