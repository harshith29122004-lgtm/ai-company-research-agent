"""Command-line entry point."""
import argparse
import json
from pathlib import Path

from dotenv import load_dotenv

from agent.researcher import CompanyResearchAgent


def main() -> None:
    load_dotenv()
    parser = argparse.ArgumentParser(description="Research a company using an AI agent.")
    parser.add_argument("--company", required=True, help="Company name")
    parser.add_argument("--website", default="", help="Company website/domain")
    parser.add_argument("--output", default="company_research.md", help="Markdown output path")
    args = parser.parse_args()

    report = CompanyResearchAgent().run(args.company, args.website)
    lines = [f"# Company Research: {report['company']}", f"\n**Mode:** {report['mode']}"]
    for key, value in report.items():
        if key in {"company", "mode", "sources"}:
            continue
        lines.append(f"\n## {key.replace('_', ' ').title()}")
        lines.extend([f"- {item}" for item in value] if isinstance(value, list) else [str(value)])
    lines.append("\n## Sources")
    lines.extend([f"- [{s['title'] or s['url']}]({s['url']}) — {s['snippet']}" for s in report["sources"]])
    Path(args.output).write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps({"output": args.output, "mode": report["mode"], "sources": len(report["sources"])}, indent=2))


if __name__ == "__main__":
    load_dotenv()
    main()
