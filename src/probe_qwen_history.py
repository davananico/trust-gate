"""
probe_qwen_history.py — POST HOC (3 Dec 2026). Does the qwen3 writer output depend on what the server did before?
For writer prompts on which the reported run and regeneration 1 disagree (plus 2 control prompts on which they agree),
the same prompt is sent under five histories, with NO cache:
  fresh1 / fresh2  right after the model was unloaded (two separate reloads)
  after_writer     right after a different writer prompt (shares the template prefix)
  after_short      right after a short unrelated prompt
  repeat           the same prompt a second time in a row
Prints which histories give identical text and whether any equals the reported output (old) or regeneration 1 (new).
Read-only on the caches.   OLLAMA_HOST=http://127.0.0.1:11436 python src/probe_qwen_history.py ollama:qwen3:8b 12
"""
import json
import os
import sqlite3
import sys
import time
import urllib.request

sys.path.insert(0, os.path.dirname(__file__))
from langchain_core.globals import get_llm_cache  # noqa: E402
from langchain_core.load import loads  # noqa: E402

from llm import ROOT, get_chat_model  # noqa: E402

assert get_llm_cache() is None
model, N = sys.argv[1], int(sys.argv[2])
host = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434")
llm = get_chat_model(model)
ls = llm._get_llm_string()
L = sqlite3.connect(f"file:{ROOT / 'cache' / 'llm_cache.sqlite'}?mode=ro", uri=True)
R = sqlite3.connect(f"file:{ROOT / 'results/post_test_regen/rep1/llm_cache.sqlite'}?mode=ro", uri=True)


def txt(v):
    return "".join(g["kwargs"]["text"] for g in json.loads(v))


def unload():
    body = json.dumps({"model": model.split(":", 1)[1], "keep_alive": 0}).encode()
    urllib.request.urlopen(urllib.request.Request(host + "/api/generate", body, {"Content-Type": "application/json"}), timeout=120).read()
    time.sleep(3)


diff, same = [], []
for p, v in R.execute("select prompt,value from cache where llm=? and length(prompt)>3500", (ls,)):
    r = L.execute("select value from cache where prompt=? and llm=?", (p, ls)).fetchone()
    if r is not None:
        (same if txt(r[0]) == txt(v) else diff).append((p, txt(r[0]), txt(v)))
sel = [("DIFF",) + x for x in diff[:N - 2]] + [("SAME",) + x for x in same[:2]]
decoy_w = loads(same[-1][0], allowed_objects="messages")
call = lambda m: llm.invoke(m).content  # noqa: E731
agree = {}
print(f"{model}: writer-sized prompts diff={len(diff)} same={len(same)}; probing {len(sel)}", flush=True)
for i, (tag, p, old, new) in enumerate(sel):
    m = loads(p, allowed_objects="messages")
    out = {}
    unload(); out["fresh1"] = call(m)
    unload(); out["fresh2"] = call(m)
    call(decoy_w); out["after_writer"] = call(m)
    call("Say hi."); out["after_short"] = call(m)
    out["repeat"] = call(m)
    groups = {}
    for k, v in out.items():
        groups.setdefault(v, []).append(k)
    eq_old = [k for k, v in out.items() if v == old]
    eq_new = [k for k, v in out.items() if v == new]
    print(f"{tag} {i}: {len(groups)} distinct outputs among 5 histories: {list(groups.values())} | =old {eq_old} | =new {eq_new}", flush=True)
    for a in out:
        for b in out:
            if a < b:
                agree.setdefault((a, b), [0, 0])
                agree[(a, b)][0] += out[a] == out[b]
                agree[(a, b)][1] += 1
print("pairs of histories that gave identical text (count/prompts):")
for (a, b), (k, n) in sorted(agree.items()):
    print(f"  {a:13} vs {b:13} {k}/{n}")
