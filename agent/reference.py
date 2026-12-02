"""Reference-backed research for the public portfolio deployment."""
from __future__ import annotations
import re
from urllib.parse import quote
import requests
from agent.providers import SearchProvider, LLMProvider

WIKI = "https://en.wikipedia.org/w/api.php"
HEADERS = {"User-Agent": "HarshithPortfolioResearch/1.0 (https://github.com/harshith29122004-lgtm/ai-company-research-agent)"}

class ReferenceSearchProvider(SearchProvider):
    request_timeout = (3, 5)

    def search(self, query: str) -> list[dict[str, str]]:
        if self.api_key:
            try:
                rows = super().search(query)
                if rows:
                    return rows
            except (requests.RequestException, ValueError, KeyError, TypeError):
                pass
        if "company overview products services" not in query:
            return []
        match = re.search(r'"([^"]+)"', query)
        if not match:
            return []
        name = match.group(1)
        try:
            response = requests.get(WIKI, params={"action":"query","list":"search","srsearch":name+" company","srlimit":3,"format":"json"}, headers=HEADERS, timeout=(3, 5))
            response.raise_for_status()
            candidates = response.json().get("query",{}).get("search",[])
            if not candidates:
                return []
            # Prefer an exact article title, otherwise use the top search match.
            article = next((p for p in candidates if p["title"].casefold()==name.casefold()), candidates[0])
            response = requests.get(WIKI, params={"action":"query","pageids":article["pageid"],"prop":"extracts|info","explaintext":1,"exsectionformat":"wiki","inprop":"url","format":"json","formatversion":2}, headers=HEADERS, timeout=(3, 6))
            response.raise_for_status()
            page = response.json()["query"]["pages"][0]
            url = page.get("fullurl","")
            raw = page.get("extract","")
            if not url or not raw:
                return []
            chunks = re.split(r"(?m)^={2,}\s*(.*?)\s*={2,}\s*$", raw)
            out = [{"title":article["title"]+" — overview","snippet":chunks[0][:1800],"url":url}]
            for heading, content in zip(chunks[1::2],chunks[2::2]):
                if not content.strip() or heading.casefold() in {"references","external links","see also","notes","bibliography","further reading"}:
                    continue
                if len(out) >= 14:
                    break
                out.append({"title":article["title"]+" — "+heading,"snippet":content.strip()[:1500],"url":url+"#"+quote(heading.replace(" ","_"))})
            return out
        except (requests.RequestException, ValueError, KeyError, IndexError, TypeError):
            return []

class ResilientLLMProvider(LLMProvider):
    request_timeout = (3, 9)

    def complete(self, prompt: str) -> str | None:
        try:
            return super().complete(prompt)
        except (requests.RequestException, ValueError, KeyError, IndexError, TypeError):
            return None
