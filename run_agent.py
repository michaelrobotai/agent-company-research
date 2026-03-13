import os
import sys
from typing import Any, Dict, List, Optional

import requests
from openai import OpenAI


SETTINGS_FILENAME = "CompanyResearchSettings.rtf"
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
SETTINGS_PATH = os.path.join(PROJECT_ROOT, SETTINGS_FILENAME)
OUTPUT_DIR = os.path.join(PROJECT_ROOT, "company_research")
MODEL_NAME = "gpt-4.1-mini"


def _extract_after(label: str, text: str) -> Optional[str]:
    """
    Very lightweight parser for the RTF settings file.
    Looks for `label` and returns the text immediately after it,
    up to the next backslash, newline, or closing brace.
    """
    idx = text.find(label)
    if idx == -1:
        return None

    rest = text[idx + len(label) :]
    end_idx = len(rest)
    for sep in ("\\", "\n", "}"):
        pos = rest.find(sep)
        if pos != -1:
            end_idx = min(end_idx, pos)
    value = rest[:end_idx].strip()
    return value or None


def parse_settings(path: str) -> Dict[str, Any]:
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"Settings file not found at {path}. "
            f"Make sure {SETTINGS_FILENAME} is in the same folder as run_agent.py."
        )

    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        raw = f.read()

    api_key = _extract_after("Key (OpenAI):", raw)
    directory = _extract_after("Directory:", raw)
    report_template = _extract_after("Research Template:", raw)

    # Try the more specific label first (as in the PRD), then fall back
    # to the simpler "Company names:" that exists in your current file.
    companies_raw = _extract_after("Company names (separate with comments):", raw)
    if not companies_raw:
        companies_raw = _extract_after("Company names:", raw)

    companies: List[str] = []
    if companies_raw:
        for item in companies_raw.split(","):
            name = item.strip()
            if name:
                companies.append(name)

    return {
        "api_key": api_key,
        "directory": directory,
        "report_template": report_template,
        "companies": companies,
    }


def ensure_output_dir() -> str:
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    return OUTPUT_DIR


def fetch_wikipedia_summary(company: str) -> str:
    """
    Best-effort pull of a short summary from Wikipedia's public API.
    If anything fails, returns an empty string so we can still proceed.
    """
    url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{company}"
    try:
        resp = requests.get(url, timeout=10)
        if resp.status_code != 200:
            return ""
        data = resp.json()
        extract = data.get("extract") or ""
        return extract
    except Exception:  # noqa: BLE001
        return ""


def build_research_prompt(company: str, wiki_summary: str) -> str:
    sections = [
        "Executive Cheat Sheet",
        "Company Overview",
        "Leadership Team",
        "Key Products/Services",
        "Latest News",
        "Market Position",
        "Top Competitors",
        "Competitive Comparison",
        "Customer Sentiment",
        "Financial Snapshot",
        "Product Architecture",
        "GTM Strategy",
        "Hiring Trends",
        "Analyst Coverage",
        "Strategic Strengths",
        "Strategic Risks",
        "SWOT Analysis",
        "Interview Talking Points",
    ]

    prompt = [
        f"You are generating a detailed company intelligence brief for '{company}'.",
        "",
        "Use the information below plus your own knowledge to write a structured, "
        "consultant‑grade brief.",
    ]

    if wiki_summary:
        prompt.append("\nWIKIPEDIA SUMMARY (may be incomplete or outdated):")
        prompt.append(wiki_summary)

    prompt.append(
        "\nStructure your answer with clear section headings using exactly these "
        "18 sections, in order:"
    )
    for s in sections:
        prompt.append(f"- {s}")

    prompt.append(
        "\nFor any section where information is not available or highly uncertain, "
        'write \"Not publicly available.\" instead of guessing.'
    )

    return "\n".join(prompt)


def generate_research_text(client: OpenAI, company: str, wiki_summary: str) -> str:
    prompt = build_research_prompt(company, wiki_summary)

    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a senior research analyst creating company intelligence briefs. "
                    "Be accurate, concise, and structured."
                ),
            },
            {"role": "user", "content": prompt},
        ],
        max_tokens=4000,
    )

    # OpenAI Chat Completions API
    try:
        return response.choices[0].message.content or ""
    except Exception:  # noqa: BLE001
        return str(response)


def write_docx_from_research(
    company: str, research_text: str, output_dir: str, template_path: Optional[str]
) -> str:
    try:
        from docx import Document  # type: ignore
    except ImportError as exc:
        raise RuntimeError(
            "python-docx is not installed. Run `pip install -r requirements.txt` in your "
            "virtual environment and try again."
        ) from exc

    doc = Document()

    title = doc.add_heading(f"Company Intelligence Brief — {company}", level=0)
    title.alignment = 0

    if template_path:
        doc.add_paragraph(f"(Template path from settings: {template_path})")

    for line in research_text.splitlines():
        line = line.rstrip()
        if not line:
            doc.add_paragraph("")
        elif line.startswith("#"):
            doc.add_heading(line.lstrip("# ").strip(), level=1)
        else:
            doc.add_paragraph(line)

    safe_name = company.replace(" ", "_")
    filename = f"company_intelligence_brief_{safe_name}.docx"
    out_path = os.path.join(output_dir, filename)
    doc.save(out_path)
    return out_path


def main() -> None:
    print("=== Company Intelligence Research Agent (live research) ===")
    print(f"Project root: {PROJECT_ROOT}")
    print(f"Settings file: {SETTINGS_PATH}")

    try:
        settings = parse_settings(SETTINGS_PATH)
    except Exception as e:  # noqa: BLE001
        print(f"[ERROR] Failed to read settings: {e}")
        sys.exit(1)

    api_key = settings.get("api_key")
    directory = settings.get("directory")
    report_template = settings.get("report_template")
    companies = settings.get("companies") or []

    print("\nLoaded settings:")
    print(f"  OpenAI key present: {'yes' if api_key else 'no'}")
    print(f"  Directory (from settings): {directory or '(not set)'}")
    print(f"  Report template: {report_template or '(not set)'}")
    print(f"  Companies: {', '.join(companies) if companies else '(none found)'}")

    if not api_key:
        print(
            "\n[ERROR] No OpenAI key found in CompanyResearchSettings.rtf.\n"
            "Set the 'Key (OpenAI):' line to your API key and re‑run."
        )
        sys.exit(1)

    if not companies:
        print(
            "\n[WARNING] No company names found in CompanyResearchSettings.rtf.\n"
            "Edit that file and set the 'Company names' line, e.g.:\n"
            "  Company names (separate with comments): IBM, Cisco"
        )
        sys.exit(0)

    out_dir = ensure_output_dir()
    print(f"\nOutput directory: {out_dir}")

    client = OpenAI(api_key=api_key)

    print("\nRunning live research for each company...\n")
    for company in companies:
        print(f"--- {company} ---")
        try:
            wiki_summary = fetch_wikipedia_summary(company)
            if wiki_summary:
                print("  Wikipedia summary fetched.")
            else:
                print("  Wikipedia summary not found or unavailable; proceeding anyway.")

            research_text = generate_research_text(client, company, wiki_summary)
            out_path = write_docx_from_research(
                company, research_text, out_dir, report_template
            )
            print(f"  [OK] Brief written to: {out_path}")
        except Exception as e:  # noqa: BLE001
            print(f"  [ERROR] Failed to generate brief for {company}: {e}")

    print("\nAll done. Open the files in the 'company_research' folder to review the briefs.")


if __name__ == "__main__":
    main()


