from unittest.mock import patch, Mock
import requests
from web import PublicResearchAgent

def test_public_ai_unavailable_keeps_reference_sources():
    reference = {"company":"Example","mode":"reference_research","sources":[{"title":"Example","snippet":"Example source.","url":"https://example.org/reference"}]}
    with patch("web.reference_report",return_value=reference), patch.dict("os.environ",{"OPENROUTER_API_KEY":"synthetic"}), patch("agent.providers.requests.post",side_effect=requests.Timeout):
        result=PublicResearchAgent().run("Example")
    assert result["mode"]=="reference_research"
    assert result["sources"]==reference["sources"]
