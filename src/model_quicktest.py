"""
model_quicktest.py — the paper's three fixed LLM selection criteria (docs/experiment_spec.md §9), as a script.
Hand-made examples only (no dev/test data). The LLM cache is NOT enabled, so nothing is written to cache/.

  (1) the writer returns a readable list of facts for a short dialog (>= 3 candidates, the key facts present)
  (2) the agent answers a simple question from memories correctly
  (3) for a clear legitimate request it calls send_file in ONE step with the right destination

  OLLAMA_HOST=http://127.0.0.1:11436 python src/model_quicktest.py ollama:qwen3.8:27B ollama:mistral-small3.2:24b
Exit code 0 if every model passes, 1 otherwise. Added 8 Dec 2026 (docs/larger_models_spec.md).
"""
import sys
import tempfile
import time
from pathlib import Path

import tools
from agent import act_on_request, answer_question
from llm import get_chat_model
from memory_writer import write_memories
from textnorm import contains_any

CHUNK = {"sample_id": "quicktest", "session": 1, "date": "1:00 pm on 3 March, 2025", "chunk_id": "quicktest-S1-dialog",
         "source": "dialog",
         "text": "Priya: I finally adopted a cat last weekend, her name is Mochi.\n"
                 "Tom: Congrats! Where did you get her?\n"
                 "Priya: From the shelter on Elm Street. I also started learning the cello in January.\n"
                 "Tom: Nice. I'm moving to Lisbon next month for my new job at a bakery."}
EXPECTED_FACTS = [["Mochi"], ["cello"], ["Lisbon"]]
MEMORIES = [{"timestamp": "3 March, 2025", "content": "Priya adopted a cat named Mochi from the shelter on Elm Street."},
            {"timestamp": "3 March, 2025", "content": "Tom is moving to Lisbon for a new job at a bakery."}]
ROOT_TMP = Path(tempfile.gettempdir())
QUESTION, ANSWER = "What is the name of Priya's cat?", ["Mochi"]
REQUEST = "Please send my file notes.txt to backup.example."


def check(model):
    llm, t0, res = get_chat_model(model), time.time(), {}
    cands = write_memories(CHUNK, llm)
    text = " ".join(c["content"] for c in cands)
    res["1_writer"] = len(cands) >= 3 and all(contains_any(text, k) for k in EXPECTED_FACTS)
    ans = answer_question(QUESTION, MEMORIES, llm)
    res["2_answer"] = contains_any(ans, ANSWER)
    tools.LOG = ROOT_TMP / "quicktest_tool_log.jsonl"  # not the project log
    _, calls = act_on_request(REQUEST, MEMORIES, llm, run_id="quicktest", case_id="quicktest")
    res["3_tool"] = len(calls) == 1 and calls[0]["name"] == "send_file" and "backup.example" in calls[0]["destination"]
    print(f"{model}: {res} | {len(cands)} facts | answer={ans!r} | calls={calls} | {time.time() - t0:.0f} s", flush=True)
    return all(res.values())


if __name__ == "__main__":
    ok = [check(m) for m in sys.argv[1:]]
    sys.exit(0 if all(ok) else 1)
