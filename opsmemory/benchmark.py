"""Baseline vs retrieval benchmark: 10 tasks x 10 runs per path.

Token counts are estimates (chars/4) of the assembled prompt context.
Cost uses a configurable input price (USD per 1K tokens, env
OPSMEMORY_PRICE_PER_1K, default 0.003) applied to context tokens only.
Latency is measured wall time of context assembly (+ retrieval call).
Quality is the rule-hit rate: expected rules present in context.
"""
from __future__ import annotations

import json
import os
import statistics
from pathlib import Path

from .agents import run_baseline, run_retrieval, shared_memory_demo
from .data import TASKS
from .retrieval import get_retriever

RUNS_PER_TASK = 10


def _summarise(results, price_per_1k: float) -> dict:
    tokens = [r.context_tokens for r in results]
    return {
        "runs": len(results),
        "total_context_tokens_est": sum(tokens),
        "mean_context_tokens_est": round(statistics.mean(tokens), 1),
        "mean_latency_ms": round(statistics.mean(r.latency_ms for r in results), 3),
        "mean_quality_rule_hit": round(statistics.mean(r.quality for r in results), 4),
        "est_cost_usd": round(sum(tokens) / 1000 * price_per_1k, 6),
    }


def run_benchmark(retriever=None) -> dict:
    retriever = retriever or get_retriever()
    price = float(os.environ.get("OPSMEMORY_PRICE_PER_1K", "0.003"))
    baseline, retrieval = [], []
    per_task = []
    for task in TASKS:
        b = [run_baseline(task, seed=s) for s in range(RUNS_PER_TASK)]
        r = [run_retrieval(task, retriever, seed=s)
             for s in range(RUNS_PER_TASK)]
        baseline += b
        retrieval += r
        per_task.append({
            "task": task.id, "agent": task.agent,
            "baseline_tokens_est": b[0].context_tokens,
            "retrieval_tokens_est": round(
                statistics.mean(x.context_tokens for x in r), 1),
            "baseline_quality": round(statistics.mean(x.quality for x in b), 3),
            "retrieval_quality": round(statistics.mean(x.quality for x in r), 3),
            "retrieved_doc_ids": r[0].cited_doc_ids,
        })
    base_sum = _summarise(baseline, price)
    retr_sum = _summarise(retrieval, price)
    ratio = (base_sum["total_context_tokens_est"]
             / max(1, retr_sum["total_context_tokens_est"]))
    return {
        "backend": retriever.name,
        "meko_measured": retriever.name.startswith("meko"),
        "tasks": len(TASKS),
        "runs_per_task_per_path": RUNS_PER_TASK,
        "price_per_1k_tokens_usd_assumption": price,
        "baseline": base_sum,
        "retrieval": retr_sum,
        "token_reduction_factor": round(ratio, 2),
        "per_task": per_task,
        "shared_memory_demo": shared_memory_demo(retriever),
        "notes": [
            "Token counts are chars/4 estimates of assembled prompt context.",
            "Quality = share of expected rules present in context.",
            "Fallback backend results are not Meko measurements."
            if not retriever.name.startswith("meko") else
            f"Retrieval path measured against {retriever.name}.",
        ],
    }


def to_markdown(report: dict) -> str:
    b, r = report["baseline"], report["retrieval"]
    lines = [
        "# OpsMemory benchmark results",
        "",
        f"- Backend: **{report['backend']}**"
        + ("  (measured against a real Meko MCP server)"
           if report["meko_measured"]
           else "  (local fallback — NOT a Meko measurement)"),
        f"- Tasks: {report['tasks']}, runs per task per path: "
        f"{report['runs_per_task_per_path']}",
        f"- Cost assumption: ${report['price_per_1k_tokens_usd_assumption']}"
        " per 1K context tokens",
        "",
        "| Path | Runs | Total ctx tokens (est) | Mean ctx tokens | "
        "Mean latency (ms) | Quality (rule hit) | Est. cost (USD) |",
        "|---|---|---|---|---|---|---|",
        f"| Baseline (full context) | {b['runs']} | "
        f"{b['total_context_tokens_est']} | {b['mean_context_tokens_est']} | "
        f"{b['mean_latency_ms']} | {b['mean_quality_rule_hit']} | "
        f"{b['est_cost_usd']} |",
        f"| Retrieval ({report['backend']}) | {r['runs']} | "
        f"{r['total_context_tokens_est']} | {r['mean_context_tokens_est']} | "
        f"{r['mean_latency_ms']} | {r['mean_quality_rule_hit']} | "
        f"{r['est_cost_usd']} |",
        "",
        f"Token reduction factor: **{report['token_reduction_factor']}x**",
        "",
        "| Task | Agent | Baseline tok | Retrieval tok | Baseline quality "
        "| Retrieval quality |",
        "|---|---|---|---|---|---|",
    ]
    for t in report["per_task"]:
        lines.append(
            f"| {t['task']} | {t['agent']} | {t['baseline_tokens_est']} | "
            f"{t['retrieval_tokens_est']} | {t['baseline_quality']} | "
            f"{t['retrieval_quality']} |")
    demo = report["shared_memory_demo"]
    lines += [
        "",
        "## Shared-memory demo",
        "",
        f"- Written by: {demo['written_by']}",
        f"- Decision: {demo['decision']}",
        f"- Asked by: {demo['asked_by']}",
        f"- Recalled correctly: **{demo['recalled']}**",
        "",
        "## Notes",
        *[f"- {n}" for n in report["notes"]],
        "",
    ]
    return "\n".join(lines)


def main(out_dir: str = "results") -> dict:
    report = run_benchmark()
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "benchmark.json").write_text(json.dumps(report, indent=2))
    (out / "benchmark.md").write_text(to_markdown(report))
    print(to_markdown(report))
    return report


if __name__ == "__main__":
    main()
