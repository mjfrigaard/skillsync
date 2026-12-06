"""OpenAI-compatible chat server for tests: answers every tool prompt with one tool call.

When offered load_skill, it first loads r-program once. The first code answer
fails, so a flow run exercises its redraft loop. SEEN keeps every request body.
"""
import json, sys
from http.server import BaseHTTPRequestHandler, HTTPServer
N=[0]
SEEN=[]
SKILL_TOOLS={"load_skill","read_skill_resource"}
class H(BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def do_POST(self):
        body=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        SEEN.append(body)
        tools=[t["function"]["name"] for t in body.get("tools",[])]
        loaded=any(m.get("role")=="tool" for b in SEEN for m in b.get("messages",[]))
        if "load_skill" in tools and not loaded:
            msg={"role":"assistant","content":None,"tool_calls":[{"id":"call_0","type":"function","function":{"name":"load_skill","arguments":json.dumps({"name":"r-program"})}}]}
        elif tools:
            tools=[t for t in tools if t not in SKILL_TOOLS]
            N[0]+=1
            args={"code":"add_one <- function(x) x + 2" if N[0]==1 else "add_one <- function(x) { stopifnot(is.numeric(x)); x + 1 }","tests":'test_that("adds", expect_equal(add_one(1), 2))\ntest_that("rejects text", expect_error(add_one("a")))'}
            msg={"role":"assistant","content":None,"tool_calls":[{"id":"call_1","type":"function","function":{"name":tools[0],"arguments":json.dumps(args)}}]}
        else:
            msg={"role":"assistant","content":"ok"}
        out={"id":"x","object":"chat.completion","created":0,"model":"m","choices":[{"index":0,"message":msg,"finish_reason":"tool_calls" if tools else "stop"}],"usage":{"prompt_tokens":1,"completion_tokens":1,"total_tokens":2}}
        if body.get("stream"):
            delta={"role":"assistant","content":msg["content"]}
            if msg.get("tool_calls"): delta["tool_calls"]=[dict(index=0, **tc) for tc in msg["tool_calls"]]
            chunks=[{"id":"x","object":"chat.completion.chunk","created":0,"model":"m","choices":[{"index":0,"delta":delta,"finish_reason":None}]},
                    {"id":"x","object":"chat.completion.chunk","created":0,"model":"m","choices":[{"index":0,"delta":{},"finish_reason":out["choices"][0]["finish_reason"]}]}]
            b="".join("data: "+json.dumps(c)+"\n\n" for c in chunks).encode()+b"data: [DONE]\n\n"
            self.send_response(200); self.send_header('Content-Type','text/event-stream'); self.send_header('Content-Length',str(len(b))); self.end_headers(); self.wfile.write(b); return
        b=json.dumps(out).encode(); self.send_response(200); self.send_header('Content-Type','application/json'); self.send_header('Content-Length',str(len(b))); self.end_headers(); self.wfile.write(b)
if __name__ == "__main__":
    HTTPServer(('127.0.0.1', int(sys.argv[1])), H).serve_forever()
