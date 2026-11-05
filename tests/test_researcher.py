from agent.researcher import (
    CompanyResearchAgent,
    build_queries,
    evidence_only_report,
    normalize_evidence,
)


def test_build_queries_uses_company_and_domain():
    queries = build_queries("Acme", "https://acme.example")
    assert len(queries) == 4
    assert all("Acme" in query for query in queries)
    assert "site:acme.example" in queries[0]


def test_normalize_evidence_deduplicates_urls_and_skips_empty():
    rows = [
        {"title": "First", "snippet": "  hello   world ", "url": "https://a.test"},
        {"title": "Duplicate", "snippet": "other", "url": "https://a.test"},
        {"title": "", "snippet": "", "url": ""},
    ]
    result = normalize_evidence(rows)
    assert len(result) == 1
    assert result[0]["snippet"] == "hello world"


def test_evidence_only_report_is_honest_about_demo_mode():
    report = evidence_only_report("Acme", [])
    assert report["mode"] == "demo"
    assert report["sources"] == []
    assert "No live evidence" in report["executive_summary"]


def test_agent_runs_without_keys():
    class EmptySearch:
        def search(self, query):
            return []

    class EmptyLLM:
        api_key = ""
        def complete(self, prompt):
            return None

    report = CompanyResearchAgent(EmptySearch(), EmptyLLM()).run("Acme")
    assert report["company"] == "Acme"
    assert report["mode"] == "demo"
