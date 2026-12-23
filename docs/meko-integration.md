# Meko integration notes (checked 2026-12-23)

Sources: official Meko documentation (docs.mekodata.ai) quick start,
connect/integrations, API keys, and datapack API pages; open-source repo
github.com/yugabyte/meko README.

## Two official routes

1. **Meko Cloud (hosted)** — sign up for an account (Free tier exists),
   create a datapack in the portal, generate an API key under
   Settings > API Keys (keys start with `mko_tkn_`, shown once, up to 10
   active keys, one-year expiry), and connect any MCP client to the shared
   hosted MCP endpoint with `Authorization: Bearer <key>` plus a
   `User-Agent` header (requests without either are rejected). The
   datapack is selected per tool call via `datapack_id`, not by URL.
   OAuth is an alternative for custom-connector clients; command-line
   clients should use the installer or an API key. A REST datapack API
   also exists for datapack/file/artifact management, while memory and
   knowledge search stay on the MCP server.
2. **Open-source local Meko** — a single binary (server + web UI + MCP
   tools + REST API) for Linux x64/arm64 or Apple Silicon macOS 14+.
   No account needed; listens on port 7777 with MCP at `/mcp` and REST
   at `/api/v1`, authenticated by a local token rather than a cloud key.

Free-tier limits: public pages and account readings have conflicted, so
the account's own portal reading is authoritative. The main session is
registering the account and confirming the free quota; this project does
not register accounts and contains no keys.

## How OpsMemory connects

`opsmemory/retrieval.py::MekoMCPClient` speaks MCP streamable HTTP
(JSON-RPC 2.0): `initialize`, then `tools/call` for the official tools
`context_search`, `memory_add`, and `memory_search`, sending the bearer
key, a User-Agent, and `datapack_id` when configured. Configuration is
environment-only:

- `MEKO_MCP_URL` — MCP endpoint (cloud or local)
- `MEKO_API_KEY` — API key / local token
- `MEKO_DATAPACK_ID` — datapack to select (optional if the server has a
  default)

## Fallback honesty rule

Without those variables the project runs a local BM25-style retriever so
the demo and benchmark work offline. Every surface (code, README, demo
UI, benchmark report) labels it `local-fallback (not Meko)`. Fallback
numbers must never be presented as Meko measurements. Once the account
key exists, re-run `python3 -m opsmemory.benchmark` with the environment
set; the report then flips `meko_measured` to true.

## Remaining steps to a real Meko run

1. Main session finishes Meko Cloud registration and confirms free quota.
2. Create a datapack (e.g. `opsmemory`) and an API key in the portal.
3. Seed the datapack with the synthetic rule base (knowledge upload or
   `memory_add` per rule) — synthetic data only.
4. Export the three environment variables and re-run the benchmark;
   compare against the fallback numbers in `results/`.
