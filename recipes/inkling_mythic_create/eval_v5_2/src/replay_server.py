"""replay_server.py RAW.jsonl PORT : OpenAI-compatible SSE replay of saved Modal generations, keyed by
sha256([messages, seed, max_tokens, reasoning_effort]) exactly as src/build_jobs.py. Lets the UNMODIFIED canonical harnesses
(run_ifeval.py / score.py / run_tooljson.py) score the saved v5 outputs. Unknown request -> HTTP 404 (harness records an error)."""
import json, sys, hashlib, http.server, socketserver
RAW, PORT = sys.argv[1], int(sys.argv[2])
DB = {}
for l in open(RAW):
    r = json.loads(l)
    if r.get("finish") != "error" or r["key"] not in DB: DB[r["key"]] = r
def key(b):
    return hashlib.sha256(json.dumps([b["messages"], b["seed"], b["max_tokens"], b["chat_template_kwargs"]["reasoning_effort"]], sort_keys=True).encode()).hexdigest()
class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        self.send_response(200); self.send_header("Content-Type", "application/json"); self.end_headers()
        self.wfile.write(json.dumps({"data": [{"id": "Inkling-2-Mini", "replay_of": RAW}]}).encode())
    def do_POST(self):
        b = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        r = DB.get(key(b))
        if r is None or r.get("finish") == "error":
            print("MISS", b.get("seed"), str(b.get("messages"))[:80], flush=True); self.send_response(404); self.end_headers(); return
        self.send_response(200); self.send_header("Content-Type", "text/event-stream"); self.end_headers()
        ev = [{"choices": [{"index": 0, "delta": {"content": r["raw"]}, "finish_reason": None}]},
              {"choices": [{"index": 0, "delta": {}, "finish_reason": r["finish"]}]},
              {"choices": [], "usage": {"completion_tokens": r["ctoks"], "prompt_tokens": r.get("ptoks", 0)}}]
        for e in ev: self.wfile.write(("data: " + json.dumps(e) + "\n\n").encode())
        self.wfile.write(b"data: [DONE]\n\n")
class S(socketserver.ThreadingMixIn, http.server.HTTPServer): daemon_threads = True
print("replay", RAW, len(DB), "port", PORT, flush=True)
S(("127.0.0.1", PORT), H).serve_forever()
