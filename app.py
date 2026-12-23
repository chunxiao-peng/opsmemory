"""Local demo UI for OpsMemory (stdlib only).

Run:  python3 app.py [--port 8765]
Then open http://127.0.0.1:8765
"""
from __future__ import annotations

import argparse
import json
from http.server import BaseHTTPRequestHandler, HTTPServer

from opsmemory.agents import AGENTS, shared_memory_demo
from opsmemory.benchmark import run_benchmark
from opsmemory.data import DOCS, TASKS
from opsmemory.retrieval import get_retriever

PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<title>OpsMemory — multi-agent ops memory</title>
<style>
body{font-family:system-ui,sans-serif;margin:2rem auto;max-width:960px;padding:0 1rem;color:#1a1a2e}
.card{border:1px solid #ddd;border-radius:12px;padding:1rem 1.25rem;margin:1rem 0}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:1rem}
table{border-collapse:collapse;width:100%}td,th{border:1px solid #ddd;padding:.4rem .6rem;text-align:left}
.badge{background:#eef;border-radius:999px;padding:.15rem .6rem;font-size:.85em}
button{padding:.5rem 1rem;border-radius:8px;border:0;background:#3b5bdb;color:#fff;cursor:pointer}
pre{white-space:pre-wrap;background:#f6f6fa;padding:1rem;border-radius:8px}
</style></head><body>
<h1>OpsMemory</h1>
<p>Three e-commerce operations agents sharing one memory layer, so they stop
relearning the same store rules — and stop burning tokens re-reading them.
Built for ContextCon Challenge 8: Token efficiency. All data is synthetic.</p>
<p>Retrieval backend: <span class="badge" id="backend">…</span></p>
<div class="grid" id="agents"></div>
<div class="card"><h2>Shared-memory reuse</h2>
<p>The Ads Agent writes a stop-loss decision; the Campaign Agent recalls it in
a fresh session without being re-told.</p>
<button onclick="demo()">Run shared-memory demo</button><pre id="demo"></pre></div>
<div class="card"><h2>Baseline vs retrieval benchmark</h2>
<p>10 tasks × 10 runs per path. Baseline stuffs the whole rule base into every
prompt; retrieval fetches only relevant slices.</p>
<button onclick="bench()">Run benchmark</button><div id="bench"></div></div>
<script>
async function j(u){const r=await fetch(u);return r.json()}
j('/api/state').then(s=>{
 document.getElementById('backend').textContent=s.backend;
 document.getElementById('agents').innerHTML=s.agents.map(a=>
  `<div class="card"><h3>${a.name}</h3><p>${a.role}</p></div>`).join('');
});
async function demo(){const d=await j('/api/demo');
 document.getElementById('demo').textContent=
  `Written by: ${d.written_by}\nDecision: ${d.decision}\n\n`+
  `Asked by: ${d.asked_by}\nQuestion: ${d.question}\n\n`+
  `Recalled correctly: ${d.recalled}`;}
async function bench(){const b=await j('/api/benchmark');
 const row=(n,x)=>`<tr><td>${n}</td><td>${x.runs}</td><td>${x.total_context_tokens_est}</td>`+
  `<td>${x.mean_latency_ms}</td><td>${x.mean_quality_rule_hit}</td><td>$${x.est_cost_usd}</td></tr>`;
 document.getElementById('bench').innerHTML=
  `<p>Token reduction factor: <b>${b.token_reduction_factor}x</b>`+
  (b.meko_measured?'':' (local fallback — not a Meko measurement)')+`</p>`+
  `<table><tr><th>Path</th><th>Runs</th><th>Total ctx tokens (est)</th>`+
  `<th>Mean latency ms</th><th>Quality</th><th>Est. cost</th></tr>`+
  row('Baseline (full context)',b.baseline)+row('Retrieval',b.retrieval)+`</table>`;}
</script></body></html>"""

ROLES = {
    "listing": "Listing edits, variants, images, net-price fields. Must never "
               "submit cross-site while another site is under review.",
    "ads": "Campaigns, bids, ACOS stop-loss. Writes budget decisions to "
           "shared memory for the other agents.",
    "campaign": "Sale enrolment, shared inventory pool, discount bases. "
                "Reuses decisions the Ads Agent already made.",
}


class Handler(BaseHTTPRequestHandler):
    def _send(self, body: bytes, content_type: str) -> None:
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        if self.path == "/":
            self._send(PAGE.encode(), "text/html; charset=utf-8")
        elif self.path == "/api/state":
            retriever = get_retriever()
            payload = {
                "backend": retriever.name,
                "agents": [{"id": k, "name": v, "role": ROLES[k]}
                           for k, v in AGENTS.items()],
                "knowledge_docs": len(DOCS),
                "tasks": len(TASKS),
            }
            self._send(json.dumps(payload).encode(), "application/json")
        elif self.path == "/api/demo":
            self._send(json.dumps(shared_memory_demo(get_retriever())).encode(),
                       "application/json")
        elif self.path == "/api/benchmark":
            self._send(json.dumps(run_benchmark()).encode(),
                       "application/json")
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, *args) -> None:
        pass


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    print(f"OpsMemory demo at http://127.0.0.1:{args.port}")
    HTTPServer(("127.0.0.1", args.port), Handler).serve_forever()
