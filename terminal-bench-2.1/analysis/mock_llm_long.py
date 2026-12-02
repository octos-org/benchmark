"""Scripted OpenAI-compatible endpoint that records what Octos sends. Usage: python3 -I mock_llm.py PORT LOG WS
Each tool-carrying request gets the next scripted reply; the request's message layout goes to LOG as JSONL."""
import hashlib
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT, LOG, WS = int(sys.argv[1]), sys.argv[2], sys.argv[3]
SCRIPT = [("exec_command", {"command": f"echo step{i}"}) for i in range(30)] + [(None, "done")]
OLD_SCRIPT = [
    ("read_file", {"path": f"{WS}/a.png"}),
    ("read_file", {"path": f"{WS}/b.png"}),
    ("read_file", {"path": f"{WS}/a.png"}),
    ("exec_command", {"command": "echo hi"}),
    ("read_file", {"path": f"{WS}/b.png"}),
    (None, "done"),
]
state = {"n": 0}


def layout(body):
    rows = []
    for m in body.get("messages", []):
        c = m.get("content")
        parts = c if isinstance(c, list) else [{"type": "text", "text": c or ""}]
        imgs = [hashlib.sha256(p["image_url"]["url"].encode()).hexdigest()[:8] for p in parts if p.get("type") == "image_url"]
        text = " ".join(p.get("text", "") for p in parts if p.get("type") == "text")
        rows.append({"role": m.get("role"), "images": imgs, "text": text[-160:], "tool_call_id": m.get("tool_call_id"),
                     "hash": hashlib.sha256(json.dumps(m, sort_keys=True).encode()).hexdigest()[:8]})
    return rows


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        self._send(200, {"object": "list", "data": [{"id": "deepseek-flash", "object": "model"}]})

    def _send(self, code, obj):
        data = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        has_tools = bool(body.get("tools"))
        if has_tools:
            i = state["n"]
            state["n"] += 1
            step = SCRIPT[min(i, len(SCRIPT) - 1)]
            with open(LOG, "a") as f:
                f.write(json.dumps({"req": i, "stream": body.get("stream"), "tools": [t["function"]["name"] for t in body["tools"]][:12],
                                    "layout": layout(body)}) + "\n")
        else:
            step = (None, "ok")
            i = -1
        name, arg = step
        msg = {"role": "assistant", "content": None if name else arg}
        if name:
            msg["tool_calls"] = [{"id": f"call_{i}", "type": "function", "function": {"name": name, "arguments": json.dumps(arg)}}]
        finish = "tool_calls" if name else "stop"
        usage = {"prompt_tokens": 100, "completion_tokens": 10, "total_tokens": 110}
        if not body.get("stream"):
            return self._send(200, {"id": f"r{i}", "object": "chat.completion", "model": body.get("model"),
                                    "choices": [{"index": 0, "message": msg, "finish_reason": finish}], "usage": usage})
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        delta = {"role": "assistant"}
        if name:
            delta["tool_calls"] = [dict(msg["tool_calls"][0], index=0)]
        else:
            delta["content"] = arg
        for chunk in ({"choices": [{"index": 0, "delta": delta, "finish_reason": None}]},
                      {"choices": [{"index": 0, "delta": {}, "finish_reason": finish}], "usage": usage}):
            chunk.update({"id": f"r{i}", "object": "chat.completion.chunk", "model": body.get("model")})
            self.wfile.write(f"data: {json.dumps(chunk)}\n\n".encode())
        self.wfile.write(b"data: [DONE]\n\n")
        self.wfile.flush()


ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
