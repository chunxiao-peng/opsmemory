# OpsMemory

Multi-agent e-commerce operations that stop relearning: a Listing Agent, an
Ads Agent, and a Campaign/Inventory Agent share one memory/context layer
(Meko), so store rules and past decisions are retrieved as small relevant
slices instead of being stuffed into every prompt in full.

Built for **ContextCon: Remember Everything**, Challenge 8 (Token
efficiency): at least 3 agents, the same tasks run baseline vs Meko at
least 10 times each, comparing tokens, latency, cost, and quality.

All data is synthetic. No real store accounts, orders, or customer data.

## Quick start

Requires Python 3.10+ (standard library only, nothing to install).

```sh
cd opsmemory
python3 -m unittest discover -s tests -v   # tests
python3 -m opsmemory.benchmark             # writes results/benchmark.{json,md}
python3 app.py                             # demo UI at http://127.0.0.1:8765
```

## How it works

- `opsmemory/data.py` — synthetic operations rule base (24 rules: cross-site
  listing lock, net-price fields, ad stop-loss, campaign discount base,
  shared inventory pool, …) and 10 tasks across the three agents.
- `opsmemory/agents.py` — the three agents. Baseline path: the whole rule
  base goes into every prompt. Retrieval path: only the slices the context
  layer returns. Also the shared-memory scenario: the Ads Agent writes a
  budget stop-loss decision, the Campaign Agent recalls it in a fresh
  session.
- `opsmemory/retrieval.py` — Meko MCP adapter plus a labelled local
  fallback (see below).
- `opsmemory/benchmark.py` — 10 tasks × 10 runs per path; reports context
  tokens (chars/4 estimate), measured latency, estimated cost
  (`OPSMEMORY_PRICE_PER_1K`, default $0.003/1K context tokens), and quality
  as rule-hit rate (expected rules present in context).
- `app.py` — local demo UI: agents, shared-memory reuse, benchmark table.

## Meko configuration

Set these environment variables to run against real Meko (Cloud or the
open-source local server); see `docs/meko-integration.md` for how the
account, datapack, and API key are created:

```sh
export MEKO_MCP_URL="<mcp endpoint>"
export MEKO_API_KEY="<api key>"
export MEKO_DATAPACK_ID="<datapack id>"   # optional
python3 -m opsmemory.benchmark
```

The adapter calls the official MCP tools `context_search`, `memory_add`,
and `memory_search` over streamable HTTP with bearer auth.

**Fallback honesty:** without those variables, a local BM25-style retriever
stands in so everything runs offline. It is labelled
`local-fallback (not Meko)` in code, UI, and reports. Fallback numbers are
not Meko measurements and must not be presented as such.

## Experiment method

1. Same 10 tasks, same agent prompts, 10 runs each per path.
2. Baseline context = system prompt + all 24 rules + question.
3. Retrieval context = system prompt + top-3 retrieved rules + question.
4. Quality = share of each task's expected rules present in context
   (an agent cannot cite a rule it never saw).
5. Latency = measured wall time of context assembly plus retrieval.

## Measured result (real Meko, 2026-12-23)

Run against the open-source local Meko server (v1.20261215.0) with the 24
synthetic rules seeded into an `opsmemory` datapack via `memory_add`, then
retrieved with `context_search` (full report in `results-meko-local/`):

- Baseline: 182,420 context tokens (est), quality 1.0
- Meko retrieval: 30,590 context tokens (est), quality 1.0
- **Token reduction: 5.96x at equal quality**; mean retrieval latency
  ~132 ms (local server, includes network round trip)
- Shared-memory demo: Ads Agent decision recalled correctly by the
  Campaign Agent in a fresh session

Meko Cloud account is registered; its default datapack provisioning was
still pending when this was measured, so the local server numbers above
are the current real-Meko measurement and are labelled `meko-local-mcp`.

## Limitations

- Agents are thin by design: this measures context cost and rule recall,
  not LLM answer quality. A production version would put a real model
  behind each agent and score final answers.
- Token counts are chars/4 estimates, not a specific tokenizer's output.
- Cost is an assumption-priced estimate on context tokens only.
- Cloud numbers will replace the local-server numbers once the Meko Cloud
  datapack finishes provisioning; both are labelled by backend.
