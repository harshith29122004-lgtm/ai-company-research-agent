import json
from unittest.mock import Mock
import requests
from agent.reference import ReferenceSearchProvider, ResilientLLMProvider
from agent.researcher import CompanyResearchAgent, build_queries

def response(payload):
    mock = Mock()
    mock.json.return_value = payload
    return mock

def test_reference_provider_retrieves_exact_article_and_sections(monkeypatch):
    monkeypatch.delenv("SERPER_API_KEY", raising=False)
    first = response({"query":{"search":[{"title":"Acme Corporation","pageid":1},{"title":"Acme","pageid":2}]}})
    second = response({"query":{"pages":[{"fullurl":"https://en.wikipedia.org/wiki/Acme","extract":"Acme is a synthetic company.\n== Products ==\nAcme sells tools.\n== References ==\nReference list."}]}})
    get = Mock(side_effect=[first, second])
    monkeypatch.setattr("agent.reference.requests.get", get)
    rows = ReferenceSearchProvider().search(build_queries("Acme")[0])
    assert len(rows) == 2
    assert rows[1]["url"].endswith("#Products")
    assert "sells tools" in rows[1]["snippet"]
    assert get.call_args.kwargs["params"]["pageids"] == 2

def test_reference_provider_fails_closed_on_network_error(monkeypatch):
    monkeypatch.delenv("SERPER_API_KEY", raising=False)
    monkeypatch.setattr("agent.reference.requests.get", Mock(side_effect=requests.Timeout()))
    assert ReferenceSearchProvider().search(build_queries("Acme")[0]) == []

def test_ai_provider_falls_back_on_timeout(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "synthetic-test-key")
    monkeypatch.setattr("agent.providers.requests.post", Mock(side_effect=requests.Timeout()))
    assert ResilientLLMProvider().complete("synthetic request") is None

def test_report_analysis_preserves_source_evidence():
    class Search:
        def search(self, query):
            return [{"title":"Synthetic source","snippet":"Acme makes tools.","url":"https://example.org/acme"}]
    class LLM:
        api_key = "synthetic"
        def complete(self, prompt):
            assert "Acme makes tools." in prompt
            return json.dumps({"executive_summary":"Acme makes tools.","products_and_services":["Tools"]})
    report = CompanyResearchAgent(Search(), LLM()).run("Acme")
    assert report["mode"] == "ai_research"
    assert report["products_and_services"] == ["Tools"]
    assert len(report["sources"]) == 1
