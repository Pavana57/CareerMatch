# CareerMatch — Resume Analyser & Job Finder

A local Python web application that lets a user create an application account, upload a resume, search supported job APIs, compare job descriptions with resume skills/experience, and download a report.

## Features

- Local account registration and login. Passwords are stored as salted PBKDF2-HMAC-SHA256 hashes; plaintext passwords are not stored.
- Resume upload: PDF, DOCX, and TXT. You can also paste resume text.
- Skill detection using a transparent editable skill/alias dictionary.
- Estimated experience extraction, with an optional user correction.
- Job search integrations:
  - **Adzuna API** (requires app ID and key).
  - **Jooble REST API** (requires a regional/domain-specific API key).
- Match score, strong/possible/low category, matched skills, missing skills, and detected experience requirements.
- Resume checklist and improvement suggestions.
- Direct links to search LinkedIn, Naukri, and Indeed in their own websites. This app does not collect those account passwords or scrape those sites.
- JSON and CSV report downloads.

## Important limitations — read this

1. **No service can guarantee every job online.** Results are limited to the sources you configure, their API coverage, access rules, and the search terms.
2. LinkedIn, Naukri, and Indeed are provided as direct search links, not scraped listings. Do not give this app your platform passwords.
3. The score is a rule-based estimate, not a machine-learning/LLM assessment and not a hiring prediction. A short API snippet can hide requirements, so missing skills are only those detected in returned text.
4. The experience number is estimated from text patterns. Correct it in the UI if the resume does not state it clearly.
5. Scanned/image-only PDFs are not OCR processed. Use a text-based PDF or paste the resume text.
6. This is a local learning/MVP app, not a production multi-user deployment. For public hosting, add HTTPS, CSRF/session hardening, rate limiting, email verification, secure secret management, database migrations, and a proper production authentication system.
7. API access, quotas, regional availability, and provider terms can change. Review the provider's current terms before deploying or redistributing results.

## Setup (Windows)

### 1. Install Python

Install Python 3.10 or later. During installation, enable **Add Python to PATH**.

### 2. Extract the ZIP

Extract `resume_job_matcher_complete.zip` to a folder.

### 3. Open the folder in VS Code

Open the extracted `resume_job_matcher_complete` folder.

### 4. Create a virtual environment

Open VS Code Terminal and run:

```bash
python -m venv .venv
.venv\\Scripts\\activate
```

If PowerShell blocks activation, use Command Prompt terminal or run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.venv\\Scripts\\Activate.ps1
```

### 5. Install packages

```bash
pip install -r requirements.txt
```

### 6. Configure job APIs

Copy `.env.example` to a new file named `.env`.

**Adzuna**
- Register at https://developer.adzuna.com/
- Create/get an app ID and app key.
- Put them into `.env`:

```env
ADZUNA_APP_ID=your_app_id
ADZUNA_APP_KEY=your_app_key
ADZUNA_COUNTRY=in
```

**Jooble**
- Register for API access at https://jooble.org/api/about (use the correct regional Jooble domain for the country you want).
- Put the received key in `.env`:

```env
JOOBLE_API_KEY=your_key
JOOBLE_API_DOMAIN=jooble.org
```

You can start the application without API keys, but the API job list will be empty. Direct job-platform search links will still work.

### 7. Run the application

```bash
streamlit run app.py
```

A browser tab will open. Create your CareerMatch User ID and password in the **Create account** tab, then log in.

### 8. Use it

1. Upload your resume or paste its text.
2. Enter the target role and location in the sidebar.
3. Select work preference and result limit.
4. Optionally correct your years of experience.
5. Click **Analyze resume and find jobs**.
6. Review match scores, missing skills, suggestions, and original job links.
7. Download the JSON or CSV report.

## Run tests

```bash
python -m unittest discover -s tests -v
```

## Project structure

```text
resume_job_matcher_complete/
├── app.py
├── src/
│   ├── __init__.py
│   ├── auth.py
│   ├── resume_parser.py
│   ├── skills.py
│   ├── matcher.py
│   ├── job_aggregator.py
│   └── report.py
├── tests/
│   └── test_core.py
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## API references

- Adzuna API overview: https://developer.adzuna.com/overview
- Adzuna job search: https://developer.adzuna.com/docs/search
- Jooble REST API documentation: https://jooblehelpcenter.freshdesk.com/en/support/solutions/articles/60001448238-rest-api-documentation

Check current API documentation and terms before use.
