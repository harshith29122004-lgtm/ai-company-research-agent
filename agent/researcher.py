"""Research orchestration, evidence normalization, and report generation."""
from __future__ import annotations

import json
import re
from collections import OrderedDict
from typing import Any
from urllib.parse import urlparse

from agent.providers import LLMProvider, SearchProvider

SECTIONS = [
    "executive_summary", "products_and_services", "target_customers",
    "competitors", "strengths", "risks_and_unknowns", "market_signals",
]


def build_queries(company: str, website: str = "") -> list[str]:
    domain = urlparse(website if "://" in website else f"https://{website}").netloc
    suffix = f" site:{domain}" if domain else ""
    return [
        f'"{company}" company overview products services{suffix}',
        f'"{company}" customers industries business model',
        f'"{company}" competitors alternatives market',
        f'"{company}" recent news partnerships growth',
    ]


def normalize_evidence(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    """Remove empty rows and duplicate URLs while preserving search order."""
    unique: OrderedDict[str, dict[str, str]] = OrderedDict()
    for row in rows:
        url = row.get("url", "").strip()
        title = row.get("title", "").strip()
        snippet = re.sub(r"\s+", " ", row.get("snippet", "")).strip()
        if not (url and (title or snippet)):
            continue
        unique.setdefault(url, {"title": title, "snippet": snippet, "url": url})
    return list(unique.values())


def evidence_only_report(company: str, evidence: list[dict[str, str]]) -> dict[str, Any]:
    summary = (
        f"Collected {len(evidence)} public search result(s) for {company}. "
        "AI analysis was unavailable or timed out; review the retrieved sources directly."
        if evidence else
        f"No live evidence was collected for {company}. The reference or search provider may be unavailable."
    )
    return {
        "company": company,
        "mode": "evidence_only" if evidence else "demo",
        "executive_summary": summary,
        "products_and_services": ["Not assessed: AI analysis was unavailable."],
        "target_customers": ["Not assessed from available evidence."],
        "competitors": ["Not verified; run live research with provider keys."],
        "strengths": ["No strengths asserted without analysis."],
        "risks_and_unknowns": ["Search coverage may be incomplete.", "Verify all claims against original sources."],
        "market_signals": ["Not assessed."],
        "sources": evidence,
    }


class CompanyResearchAgent:
    def __init__(self, search: SearchProvider | None = None, llm: LLMProvider | None = None):
        self.search = search or SearchProvider()
        self.llm = llm or LLMProvider()

    def run(self, company: str, website: str = "") -> dict[str, Any]:
        company = company.strip()
        if not company:
            raise ValueError("Company name is required.")
        gathered: list[dict[str, str]] = []
        for query in build_queries(company, website):
            gathered.extend(self.search.search(query))
        evidence = normalize_evidence(gathered)
        fallback = evidence_only_report(company, evidence)
        if not evidence or not self.llm.api_key:
            return fallback

        prompt = (
            f"Research {company} (website: {website or 'not supplied'}). "
            f"Analyze only this evidence and do not use outside knowledge. "
            f"Return a JSON object with these keys: {', '.join(SECTIONS)}. "
            "Use concise strings or lists of strings. If evidence is insufficient, say unknown.\n\n"
            + json.dumps(evidence[:20], ensure_ascii=False)
        )
        raw = self.llm.complete(prompt)
        if not raw:
            return fallback
        try:
            match = re.search(r"\{.*\}", raw, flags=re.DOTALL)
            if not match:
                return fallback
            analysis = json.loads(match.group(0))
            report = {"company": company, "mode": "ai_research", **{
                key: analysis.get(key, ["Not found in supplied evidence."])
                for key in SECTIONS
            }, "sources": evidence}
            return report
        except (json.JSONDecodeError, TypeError):
            return fallback
