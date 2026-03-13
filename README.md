# Company Intelligence Research Agent

Python agent that generates consultant‑grade company intelligence briefs as `.docx` files from a simple RTF configuration file. Designed to be dropped straight onto GitHub as a small, self‑contained tool.

The agent:

- Reads configuration (API key, output directory, template path, company list) from `CompanyResearchSettings.rtf`
- Calls the OpenAI API to generate a structured 18‑section brief per company
- Writes formatted Word documents into `company_research/`, one per company

> **Security:** Your API key lives only in `CompanyResearchSettings.rtf`, which is ignored by git. Never commit that file or any other secrets.

---

## 1. Requirements

- Python **3.10+** (3.11 recommended)
- An **OpenAI API key** with sufficient quota
- Microsoft Word or Google Docs to view the generated `.docx` briefs

Install Python dependencies into a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate           # macOS / Linux
pip install -r requirements.txt
```

---

## 2. Project layout

- `run_agent.py` – main entry point; reads settings, calls OpenAI, writes `.docx` briefs
- `requirements.txt` – Python dependencies (`requests`, `openai`, `python-docx`)
- `company_research/` – output folder for generated briefs (created automatically)
- `company_intelligence_brief_template.docx` – example branding / layout template
- `Company Intelligence Research Agent _ PRD.pdf` – product requirements and UX spec

Local‑only (already in `.gitignore`):

- `CompanyResearchSettings.rtf` – contains your OpenAI key and run configuration
- `SecretKeyCopy.rtf` – any scratch/backup keys or secrets
- `company_research/*.docx` – generated reports and their Office temp files

---

## 3. Configure `CompanyResearchSettings.rtf`

Create `CompanyResearchSettings.rtf` in the project root (or open the existing one and edit) with content in this shape:

```text
Key (OpenAI): sk-...your-api-key-here...
Directory: /absolute/path/where/you/want/outputs
Research Template: company_intelligence_brief_template.docx
Company names: IBM, Cisco
```

**Fields:**

- **`Key (OpenAI):`** your OpenAI API key (kept local only; never committed)
- **`Directory:`** absolute path for where you want reports written (for UX only; the script uses `company_research/` inside the repo)
- **`Research Template:`** path or filename of the `.docx` template for branding
- **`Company names:`** comma‑separated list of company names you want researched

The parser is deliberately simple:

- It looks for the literal labels above (e.g. `Company names:`) in the RTF text.
- It splits the value after `Company names:` on commas and trims whitespace.

Keep the format close to the example to avoid parsing issues.

---

## 4. Run the agent

From the project root:

```bash
source .venv/bin/activate           # if not already active
python run_agent.py
```

What the script does:

1. Reads `CompanyResearchSettings.rtf` and prints a summary of the config.
2. For each company in `Company names:`:
   - Best‑effort fetch of a short Wikipedia summary.
   - Calls OpenAI (`gpt-4.1-mini` by default) with an 18‑section research prompt.
   - Writes `company_intelligence_brief_<Company>.docx` into `company_research/`.

Open the generated `.docx` files in Word or Google Docs to review, edit, and share.

---

## 5. Ready‑for‑GitHub notes

This folder is structured to be safely published:

- `.gitignore` excludes:
  - `.venv/` and Python cache files
  - `CompanyResearchSettings.rtf` and `SecretKeyCopy.rtf`
  - Generated reports in `company_research/` and Office temp files (`~$*.docx`)
- Source documents like the PRD PDF/docx and default template **are included** so others can understand and use the project.

To create a new GitHub repo from this folder:

```bash
cd /path/to/aaaaCompanyResearch
git init
git add .
git commit -m "Initial commit: company intelligence research agent"
git branch -M main
git remote add origin git@github.com:<your-username>/<your-repo-name>.git
git push -u origin main
```

Before the first push, double‑check that **no secrets** are being committed:

```bash
git status
git diff --cached
```

You now have a clean, self‑contained package ready for GitHub.

# agent-company-research
# agent-company-research
