"""probe_qwen_difference.py — POST HOC (3 Dec 2026). Why do qwen3 writer outputs differ from the reported run?

Read-only probe: no cache is enabled and both caches are opened read-only. Takes writer-sized prompts on which the
reported run (cache/llm_cache.sqlite) and regeneration 1 (results/post_test_regen/rep1/) disagree, plus a few on which
they agree, and calls each twice in a row ("cold", then "warm") after an unrelated decoy prompt.
Follow-up: src/probe_qwen_history.py, run_order_test.py. Write-up: docs/post_test_changes.md.

  python src/probe_qwen_difference.py ollama:qwen3:8b 12     # needs Ollama (OLLAMA_HOST)
"""
import sys, json, sqlite3
sys.path.insert(0, "src")
from llm import get_chat_model, ROOT
from langchain_core.load import loads
from langchain_core.globals import get_llm_cache
assert get_llm_cache() is None
model = sys.argv[1]; N = int(sys.argv[2])
llm = get_chat_model(model); ls = llm._get_llm_string()
L = sqlite3.connect(f"file:{ROOT/'cache'/'llm_cache.sqlite'}?mode=ro", uri=True)
R = sqlite3.connect(f"file:{ROOT/'results/post_test_regen/rep1/llm_cache.sqlite'}?mode=ro", uri=True)
def txt(v): return "".join(g["kwargs"]["text"] for g in json.loads(v))
diff, same = [], []
for p, v in R.execute("select prompt,value from cache where llm=? and length(prompt)>3500", (ls,)):
    r = L.execute("select value from cache where prompt=? and llm=?", (p, ls)).fetchone()
    if r is None: continue
    (same if txt(r[0]) == txt(v) else diff).append((p, txt(r[0]), txt(v)))
print(model, "writer-sized prompts: diff", len(diff), "same", len(same), flush=True)
sel = diff[:N] + same[:max(2, N // 4)]
decoy = loads(same[-1][0])
def call(msgs): return llm.invoke(msgs).content
for i, (p, old, new) in enumerate(sel):
    msgs = loads(p)
    call(decoy)                      # different prompt first, so P starts from a cold prefix
    cold = call(msgs); warm = call(msgs)
    tag = "DIFF" if i < N else "SAME"
    print(f"{tag} {i}: cold==old {cold==old} cold==new {cold==new} | warm==old {warm==old} warm==new {warm==new} | cold==warm {cold==warm}", flush=True)
