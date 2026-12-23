"""Retrieval paths: Meko MCP adapter and a clearly-labelled local fallback.

Meko adapter
------------
Speaks JSON-RPC 2.0 (MCP streamable HTTP) to the endpoint in MEKO_MCP_URL
with `Authorization: Bearer $MEKO_API_KEY` and a User-Agent header, calling
the official tools `context_search`, `memory_add`, and `memory_search`.
Set MEKO_DATAPACK_ID to select the datapack. No key is bundled; the main
session registers the account and supplies the key via environment.

Local fallback
--------------
A small BM25-style keyword retriever over the synthetic knowledge base.
It exists so the demo and benchmark run without an account. Results from
the fallback are NOT Meko measurements and are labelled as such everywhere.
"""
from __future__ import annotations

import json
import math
import os
import re
import urllib.request
from collections import Counter

from .data import DOCS, Doc

_TOKEN_RE = re.compile(r"[a-z0-9]+")


def tokenize(text: str) -> list[str]:
    return _TOKEN_RE.findall(text.lower())


def estimate_tokens(text: str) -> int:
    """Rough token estimate (word pieces + punctuation), labelled as such."""
    return max(1, round(len(text) / 4))


class LocalRetriever:
    """BM25-style fallback retriever. NOT Meko."""

    name = "local-fallback (not Meko)"

    def __init__(self, docs: list[Doc] = DOCS):
        self.docs = docs
        self._tf = [Counter(tokenize(d.title + " " + d.body)) for d in docs]
        self._len = [sum(c.values()) for c in self._tf]
        self._avg_len = sum(self._len) / max(1, len(self._len))
        df: Counter[str] = Counter()
        for c in self._tf:
            df.update(c.keys())
        n = len(docs)
        self._idf = {
            t: math.log(1 + (n - c + 0.5) / (c + 0.5)) for t, c in df.items()
        }
        self._memories: list[str] = []

    def search(self, query: str, limit: int = 3) -> list[Doc]:
        q = tokenize(query)
        scored = []
        for i, doc in enumerate(self.docs):
            score = 0.0
            for term in q:
                tf = self._tf[i].get(term, 0)
                if not tf:
                    continue
                denom = tf + 1.5 * (0.25 + 0.75 * self._len[i] / self._avg_len)
                score += self._idf.get(term, 0.0) * tf * 2.5 / denom
            if score > 0:
                scored.append((score, doc))
        scored.sort(key=lambda x: -x[0])
        return [d for _, d in scored[:limit]]

    def memory_add(self, text: str, agent_id: str) -> None:
        self._memories.append(text)

    def memory_search(self, query: str, limit: int = 3) -> list[str]:
        q = set(tokenize(query))
        ranked = sorted(
            self._memories,
            key=lambda m: -len(q & set(tokenize(m))),
        )
        return [m for m in ranked if q & set(tokenize(m))][:limit]


class MekoMCPClient:
    """Minimal MCP streamable-HTTP client for the official Meko tools."""

    def __init__(self, url: str, api_key: str, datapack_id: str | None = None,
                 timeout: float = 30.0, name: str = "meko-cloud-mcp"):
        self.url = url
        self.api_key = api_key
        self.datapack_id = datapack_id
        self.timeout = timeout
        self.name = name
        self._id = 0
        self._session_id: str | None = None
        self._conversation_id: str | None = None

    @classmethod
    def from_env(cls) -> "MekoMCPClient | None":
        url = os.environ.get("MEKO_MCP_URL")
        key = os.environ.get("MEKO_API_KEY")
        if not url or not key:
            return None
        return cls(url, key, os.environ.get("MEKO_DATAPACK_ID"),
                   name=os.environ.get("MEKO_BACKEND_LABEL", "meko-cloud-mcp"))

    def _rpc(self, method: str, params: dict) -> dict:
        self._id += 1
        msg = {"jsonrpc": "2.0", "method": method, "params": params}
        if not method.startswith("notifications/"):
            msg["id"] = self._id
        payload = json.dumps(msg).encode()
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            "Authorization": f"Bearer {self.api_key}",
            "User-Agent": "opsmemory/0.1",
        }
        if self._session_id:
            headers["Mcp-Session-Id"] = self._session_id
        req = urllib.request.Request(self.url, data=payload, headers=headers)
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            sid = resp.headers.get("Mcp-Session-Id")
            if sid:
                self._session_id = sid
            body = resp.read().decode()
            if resp.status == 202 or not body.strip():
                return {}
        # Streamable HTTP may answer as SSE; take the last data: line.
        if body.lstrip().startswith(("event:", "data:")):
            lines = [ln[5:].strip() for ln in body.splitlines()
                     if ln.startswith("data:")]
            body = lines[-1] if lines else "{}"
        msg = json.loads(body)
        if "error" in msg:
            raise RuntimeError(f"Meko MCP error: {msg['error']}")
        return msg.get("result", {})

    def initialize(self) -> dict:
        result = self._rpc("initialize", {
            "protocolVersion": "2025-03-26",
            "capabilities": {},
            "clientInfo": {"name": "opsmemory", "version": "0.1"},
        })
        self._rpc("notifications/initialized", {})
        return result

    def _ensure_conversation(self) -> str:
        if not self._conversation_id:
            text = self.call_tool(
                "conversation_create",
                {"title": "OpsMemory benchmark", "agent_id": "opsmemory"},
                _skip_conversation=True)
            self._conversation_id = json.loads(text)["id"]
        return self._conversation_id

    def call_tool(self, name: str, arguments: dict,
                  _skip_conversation: bool = False) -> str:
        if self.datapack_id and "datapack_id" not in arguments:
            arguments = {**arguments, "datapack_id": self.datapack_id}
        if not _skip_conversation and "conversation_id" not in arguments:
            arguments = {**arguments,
                         "conversation_id": self._ensure_conversation()}
        result = self._rpc("tools/call", {"name": name, "arguments": arguments})
        parts = [c.get("text", "") for c in result.get("content", [])
                 if c.get("type") == "text"]
        return "\n".join(parts)

    @staticmethod
    def _hit_texts(text: str) -> list[str]:
        """Extract hit texts from a Meko JSON envelope when present.

        The agent's context should carry the rule text, not ids, hashes,
        scores, or token-savings metadata, so benchmark context tokens
        count only what an agent would actually read.
        """
        try:
            payload = json.loads(text)
        except (ValueError, TypeError):
            return [c for c in text.split("\n\n") if c.strip()]
        if isinstance(payload, list):
            payload = {"results": {"memory": payload}}
        results = payload.get("results", payload) if isinstance(payload, dict) else {}
        if isinstance(results, list):
            results = {"memory": results}
        texts = []
        for section in ("memory", "knowledge_base"):
            for hit in results.get(section, []) or []:
                if isinstance(hit, dict):
                    value = hit.get("memory") or hit.get("text") or hit.get("content")
                    if value:
                        texts.append(str(value))
                elif hit:
                    texts.append(str(hit))
        return texts or [text]

    def search(self, query: str, limit: int = 3) -> list[Doc]:
        """context_search over the datapack; wraps hits as Doc records."""
        text = self.call_tool("context_search",
                              {"query": query, "limit": limit})
        return [Doc(f"meko-hit-{i}", "Meko context_search hit", chunk, ())
                for i, chunk in enumerate(self._hit_texts(text)) if chunk.strip()]

    def memory_add(self, text: str, agent_id: str) -> None:
        self.call_tool("memory_add", {"text": text, "agent_id": agent_id})

    def memory_search(self, query: str, limit: int = 3) -> list[str]:
        text = self.call_tool("memory_search",
                              {"query": query, "limit": limit})
        return self._hit_texts(text)[:limit]


def get_retriever() -> LocalRetriever | MekoMCPClient:
    """Meko when configured via environment, otherwise labelled fallback."""
    client = MekoMCPClient.from_env()
    if client is not None:
        client.initialize()
        return client
    return LocalRetriever()
