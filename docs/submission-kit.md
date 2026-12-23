# OpsMemory submission kit (prepared 2026-12-23, local only)

Status: ContextCon registered (single-person team), Meko Free account
registered with one-time allowances confirmed, local fallback benchmark
done. Nothing here has been published or submitted. Public repo, online
demo, video, presentation upload, and the HackerEarth submission each
still need the owner's go-ahead.

Deadline: 2027-01-17 23:59 PT (2027-01-18 15:59 Beijing). Internal
deadline 2027-01-16. Scoring: Meko use 30%, impact 25%, technical
execution 20%, innovation 15%, presentation 10%.

## Numbers we can already say (labelled honestly)

Local fallback, 10 tasks x 10 runs per path, NOT a Meko measurement:
baseline 182,420 context tokens (est.) vs retrieval 28,910, a 6.31x
reduction, rule-hit quality 1.0 on both paths, estimated cost $0.547
vs $0.087 at an assumed $0.003/1K context tokens. These numbers must
be replaced by the Meko-measured run before submission; the fallback
run only proves the harness works.

## Meko run plan (quota is one-time, do not debug against it)

Free allowances confirmed on the account: 10 datapacks, 1,000
conversation turns, 10,000 memory adds, 1,000 memory searches, 1,000
KB searches, 10M Workbench tokens, 100MB KB storage, 25MB per file.
Free limits do not reset.

Call budget for one full benchmark: 100 `context_search` calls
(10 tasks x 10 runs) + 1 `memory_add` + 1 `memory_search` for the
shared-memory demo. That is about 10% of the search allowance, so:

1. First confirm the default datapack finished provisioning (it was
   still "setting up" and manual creation failed twice on 2026-12-23).
2. Confirm which surface `context_search` reads before seeding: if it
   reads datapack knowledge files, upload the synthetic rule base as
   one file; only use per-rule `memory_add` (24 adds) if that is what
   `context_search` actually searches. Seeding the wrong surface
   wastes the run, not just quota.
3. Smoke test with ONE task first and check the returned chunks
   contain the expected rule text. Quality scoring matches rule
   title/body text in returned chunks (fixed 2026-12-23; hit ids from
   Meko never equal rule ids, which would have scored quality 0).
4. Only then run the full benchmark once. Keep at most one re-run in
   reserve; total planned search spend stays under ~210 of 1,000.
5. Save the Meko report separately from the fallback report so the
   two are never confused in the submission.

API key handling: generate in Settings > API keys, store only in the
secure vault / environment, never commit it. `.gitignore` already
excludes `.env*` and key files.

## Presentation outline (8 slides)

1. Title: OpsMemory — multi-agent e-commerce operations that stop
   relearning. One line: three agents, one shared Meko memory.
2. Problem: listing, ads, and campaign agents re-read the same store
   rules and past decisions every session; forgotten cross-site rules
   cause repeated mistakes and burned tokens.
3. Design: Listing / Ads / Campaign-Inventory agents over one Meko
   datapack (rules knowledge base, decision memories, learnings).
4. Shared memory moment: Ads Agent writes a stop-loss decision;
   Campaign Agent recalls it in a fresh session and applies it.
5. Experiment: same 10 tasks, baseline full-context vs Meko
   retrieval, 10 runs each; tokens, latency, cost, rule-hit quality.
6. Results: Meko-measured table (replace fallback numbers), token
   reduction factor, quality held.
7. Honesty/limitations: synthetic data, chars/4 token estimate,
   rule-hit quality proxy, thin agents by design.
8. What's next: real model behind each agent, answer-level scoring,
   production rule base from a live store.

## 5-minute demo video storyboard

- 0:00-0:30 Problem in one screen: three agents, same rule book
  stuffed into every prompt.
- 0:30-1:30 Demo UI tour: agents, rule base, task list.
- 1:30-2:30 Shared-memory scene: Ads writes the stop-loss decision,
  fresh Campaign session recalls it.
- 2:30-4:00 Benchmark run and results table, baseline vs Meko.
- 4:00-4:40 How Meko is used: datapack, `context_search`,
  `memory_add` / `memory_search`, MCP adapter.
- 4:40-5:00 Limitations and next steps. End card with repo link.

Record only after the Meko-measured numbers exist, so the video never
shows fallback numbers as Meko results.

## Public repo preflight (before any push)

- [x] No real store data, accounts, orders, or customer info; all
      rules and SKUs are synthetic (checked 2026-12-23).
- [x] No secrets in tree; API key comes from environment only.
- [x] `.gitignore` covers `.env*`, key files, caches.
- [ ] Owner picks a license (none added yet; adding one is a rights
      decision, not a default).
- [ ] README updated with Meko-measured results and demo link.
- [ ] Online demo deployed and linked (needs owner approval).
- [ ] Final submission on HackerEarth before 2027-01-16 internal
      deadline (needs owner approval).
