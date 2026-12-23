"""Three operations agents sharing one memory/context layer.

Agents are deliberately thin: the experiment measures how much context each
agent must carry to answer rule questions correctly, not LLM quality. An
agent "answers" by citing the rules present in its context; quality is the
share of expected rules that were actually in context (rule-hit rate).
"""
from __future__ import annotations

import random
import time
from dataclasses import dataclass

from .data import DOCS, SHARED_MEMORY_QUESTION, SHARED_MEMORY_SEED, Task
from .retrieval import estimate_tokens

AGENTS = {
    "listing": "Listing Agent",
    "ads": "Ads Agent",
    "campaign": "Campaign/Inventory Agent",
}

SYSTEM_PROMPT = (
    "You are {name} for a cross-border e-commerce seller. Answer using only "
    "the operations rules in context and cite the rule titles you rely on."
)


@dataclass
class RunResult:
    task_id: str
    agent: str
    path: str
    context_tokens: int
    latency_ms: float
    quality: float  # expected rules present in context / expected rules
    cited_doc_ids: list[str]


def _context_text(task: Task, docs) -> str:
    parts = [SYSTEM_PROMPT.format(name=AGENTS[task.agent]), ""]
    for d in docs:
        parts.append(f"## {d.title}\n{d.body}")
    parts.append(f"\nQuestion: {task.prompt}")
    return "\n\n".join(parts)


def run_baseline(task: Task, seed: int) -> RunResult:
    """Baseline: the whole knowledge base is stuffed into every prompt."""
    docs = list(DOCS)
    random.Random(seed).shuffle(docs)  # order varies, content does not
    start = time.perf_counter()
    context = _context_text(task, docs)
    present = {d.id for d in docs}
    cited = [i for i in task.expected_doc_ids if i in present]
    latency = (time.perf_counter() - start) * 1000
    return RunResult(task.id, task.agent, "baseline",
                     estimate_tokens(context), latency,
                     len(cited) / len(task.expected_doc_ids), cited)


def _rule_present(doc_id: str, docs) -> bool:
    """True when a rule is in the retrieved slices.

    Local retrieval returns the rule docs themselves, so ids match. A real
    context layer (Meko) returns text chunks with its own hit ids, so fall
    back to matching the rule title or a distinctive body phrase in the
    retrieved text. Without this, Meko runs would score quality 0 even
    when the right rule came back.
    """
    if any(d.id == doc_id for d in docs):
        return True
    rule = next((d for d in DOCS if d.id == doc_id), None)
    if rule is None:
        return False
    haystack = "\n".join(f"{d.title}\n{d.body}" for d in docs).lower()
    if rule.title.lower() in haystack:
        return True
    # First sentence of the rule body is distinctive enough as a phrase.
    phrase = rule.body.split(".")[0].strip().lower()
    return bool(phrase) and phrase in haystack


def run_retrieval(task: Task, retriever, seed: int, limit: int = 3) -> RunResult:
    """Retrieval path: only the slices the context layer returns."""
    start = time.perf_counter()
    docs = retriever.search(task.query, limit=limit)
    context = _context_text(task, docs)
    cited = [i for i in task.expected_doc_ids if _rule_present(i, docs)]
    latency = (time.perf_counter() - start) * 1000
    return RunResult(task.id, task.agent, retriever.name,
                     estimate_tokens(context), latency,
                     len(cited) / len(task.expected_doc_ids), cited)


def shared_memory_demo(retriever) -> dict:
    """Ads Agent writes a decision; Campaign Agent recalls it next session."""
    retriever.memory_add(SHARED_MEMORY_SEED, agent_id="ads-agent")
    hits = retriever.memory_search(SHARED_MEMORY_QUESTION, limit=3)
    recalled = any("8 credits/day" in h and "30-40 credits" in h for h in hits)
    return {
        "written_by": "Ads Agent",
        "decision": SHARED_MEMORY_SEED,
        "asked_by": "Campaign/Inventory Agent (fresh session)",
        "question": SHARED_MEMORY_QUESTION,
        "recalled": recalled,
        "hits": hits,
        "backend": retriever.name,
    }
