# AI Company Research Agent

> **[▶ Open Atlas demo](https://harshith-company-research-agent.onrender.com/)** · [Engineering case studies](https://harshith29122004-lgtm.github.io/portfolio/#work) · [Automated checks](https://github.com/harshith29122004-lgtm/ai-company-research-agent/actions)
>
> Research a company, inspect public reference passages, request optional AI analysis and export Markdown. Reference-first mode; optional AI depends on provider availability.

[![Actual browser capture of Atlas](https://raw.githubusercontent.com/harshith29122004-lgtm/portfolio/main/assets/screenshots/atlas.webp)](https://harshith-company-research-agent.onrender.com/)


A practical AI agent that turns a company name and website into a structured research brief. It gathers public web results, extracts evidence, identifies competitors and market signals, and can use an OpenAI-compatible LLM (including OpenRouter) to write a concise report.

## Features
- Company research from a name, domain, or website
- Web evidence collection through Serper (optional)
- AI-generated executive summary, products, customers, strengths, risks, and competitor analysis
- Source URLs included in the report so findings can be checked
- FastAPI endpoint and simple command-line interface
- Graceful demo mode when API keys are not configured
- Unit tests for core parsing and report generation

## Architecture
```text
Input (company + website)
        |
        v
Research Agent
  |-- Search provider (Serper)
  |-- Evidence normalizer / deduplicator
  |-- LLM analyst (OpenAI-compatible API)
  |-- Structured report builder
        |
        +--> Markdown report / JSON response
        +--> FastAPI REST endpoint
```

## Quick start
1. Create and activate a virtual environment.
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Copy `.env.example` to `.env` and add keys if available:
   ```env
   SERPER_API_KEY=your_serper_key
   OPENROUTER_API_KEY=your_openrouter_key
   MODEL_NAME=openai/gpt-4o-mini
   ```
4. Run a research report:
   ```bash
   python main.py --company "NVIDIA" --website "https://www.nvidia.com"
   ```
5. Start the API:
   ```bash
   uvicorn api:app --reload
   ```
   Open `http://127.0.0.1:8000/docs` for interactive API documentation.

## API example
```bash
curl -X POST http://127.0.0.1:8000/research \
  -H "Content-Type: application/json" \
  -d '{"company":"NVIDIA","website":"https://www.nvidia.com"}'
```

## Configuration
| Variable | Purpose | Required |
|---|---|---|
| SERPER_API_KEY | Google-style web search via Serper | No (demo mode otherwise) |
| OPENROUTER_API_KEY | LLM analysis via OpenRouter | No (evidence-only report otherwise) |
| MODEL_NAME | OpenRouter model identifier | No |
| MAX_SEARCH_RESULTS | Maximum results per search query | No |

Never commit API keys. Keep them in your local `.env` file.

## How the agent works
1. Builds targeted search queries for the company, products, leadership, market, and competitors.
2. Retrieves public search results when Serper is configured.
3. Normalizes and deduplicates snippets and source links.
4. Sends bounded evidence to an LLM when configured, requesting a JSON research brief.
5. Validates the response and returns a report with its source list.

Without API keys the project runs in demo mode and clearly labels the output as limited; it does not pretend to have performed live research.

## Project structure
```text
ai-company-research-agent/
├── agent/
│   ├── __init__.py
│   ├── researcher.py
│   └── providers.py
├── tests/
│   └── test_researcher.py
├── .env.example
├── .gitignore
├── api.py
├── main.py
└── requirements.txt
```

## Personal contribution
I designed and implemented the research workflow, provider integrations, evidence-cleaning pipeline, structured report generation, REST API, CLI, configuration handling, and tests. The project demonstrates Python development, API integration, prompt design, data processing, and practical AI-agent architecture.

## Responsible use
Use public information only. Verify important claims against the cited sources. This tool is for research assistance, not investment, legal, or hiring decisions.
