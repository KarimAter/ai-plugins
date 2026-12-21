"""A stand-in for `claude -p` or `copilot`. It calls no AI. FAKE_* environment variables say what to do."""
import json
import os
import subprocess
import sys
import time

prompt = sys.stdin.buffer.read().decode("utf-8")
if os.environ.get("FAKE_LOG"):
    with open(os.environ["FAKE_LOG"], "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"argv": sys.argv[1:], "prompt": prompt}) + "\n")
if os.environ.get("FAKE_HANG"):  # start a grandchild, note both pids, and never end
    child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(300)"])
    with open(os.environ["FAKE_HANG"] + ".tmp", "w") as fh:
        json.dump([os.getpid(), child.pid], fh)
    os.replace(os.environ["FAKE_HANG"] + ".tmp", os.environ["FAKE_HANG"])
    if os.environ.get("FAKE_LEAVE"):  # the first process ends, the grandchild stays
        os._exit(0)
    time.sleep(300)
text = "\u0645\u0631\u062d\u0628\u0627 \u2192 fine"
verdict = os.environ.get("FAKE_VERDICT", "APPROVE")
if "--max-ai-credits" in sys.argv:
    events = [{"type": "assistant.message", "data": {"content": f"{text}\nVERDICT: {verdict}"}},
              {"type": "session.usage_checkpoint", "data": {"totalNanoAiu": 1e9}}, {"type": "result", "exitCode": 0}]
    out = "\n".join(json.dumps(e) for e in events)
else:
    out = json.dumps({"type": "result", "subtype": "success", "result": text, "total_cost_usd": 0.01,
                      "structured_output": {"verdict": verdict, "findings": [text]}}, ensure_ascii=False)
sys.stdout.buffer.write(out.encode("utf-8"))
