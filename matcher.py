import re
from collections import Counter
from .skills import SKILL_ALIASES

def _has_term(text: str, term: str) -> bool:
    term = term.lower().strip()
    if not term:
        return False
    if len(term) <= 3 and term.isalpha():
        return bool(re.search(r"(?<![a-z0-9])" + re.escape(term) + r"(?![a-z0-9])", text))
    return term in text

def extract_skills(text: str) -> list[str]:
    normalized = " " + re.sub(r"\s+", " ", text.lower()) + " "
    found = []
    for skill, aliases in SKILL_ALIASES.items():
        if any(_has_term(normalized, alias) for alias in aliases):
            found.append(skill)
    return sorted(set(found))

def detect_experience(text: str) -> float:
    patterns = [
        r"(\d+(?:\.\d+)?)\s*\+?\s*(?:years|year|yrs|yr)\s+(?:of\s+)?(?:professional\s+)?experience",
        r"(?:experience|experienced)\s*[:\-]?\s*(\d+(?:\.\d+)?)\s*\+?\s*(?:years|year|yrs|yr)"
    ]
    found = []
    for pattern in patterns:
        found.extend(re.findall(pattern, text.lower()))
    valid = [float(x) for x in found if float(x) <= 40]
    return max(valid) if valid else 0.0

def analyse_resume(text: str, target: str = "") -> dict:
    skills = extract_skills(text)
    lower = text.lower()
    checks = [
        ("Email address found", bool(re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", text))),
        ("Phone number may be present", bool(re.search(r"\+?\d[\d\s().-]{7,}\d", text))),
        ("Education section found", bool(re.search(r"\b(education|b\.?tech|bachelor|degree|university)\b", lower))),
        ("Projects section found", bool(re.search(r"\bprojects?\b", lower))),
        ("Experience / internship section found", bool(re.search(r"\b(experience|internship|employment)\b", lower))),
        ("GitHub or portfolio link found", bool(re.search(r"github\.com|portfolio|linkedin\.com", lower))),
        ("Measurable outcomes may be present", bool(re.search(r"\b\d+\s?%|\b\d+\+?\s?(users|customers|records|projects)\b", lower))),
        ("Resume contains at least 150 words", len(text.split()) >= 150),
        ("Resume is under 1000 words", len(text.split()) <= 1000),
    ]
    strength = round(sum(passed for _, passed in checks) / len(checks) * 60 + min(len(skills), 12) / 12 * 40)
    return {
        "skills": skills,
        "experience_years": detect_experience(text),
        "experience_source": "Estimated from resume text",
        "checks": [{"message": label, "passed": passed} for label, passed in checks],
        "resume_strength": strength,
        "suggested_query": target.strip() or " ".join(skills[:5]) or "software developer",
        "word_count": len(text.split()),
    }

def _experience_requirement(text: str):
    patterns = [
        r"(\d+(?:\.\d+)?)\s*\+?\s*(?:years|year|yrs|yr)\s+(?:of\s+)?experience",
        r"minimum\s+(?:of\s+)?(\d+(?:\.\d+)?)\s*(?:years|year|yrs|yr)"
    ]
    vals = []
    for p in patterns:
        vals.extend(re.findall(p, text.lower()))
    nums = [float(x) for x in vals if float(x) <= 30]
    return min(nums) if nums else None

def score_jobs(jobs: list[dict], profile: dict) -> list[dict]:
    resume_skills = set(profile["skills"])
    ranked = []
    target_tokens = [w for w in profile.get("suggested_query", "").lower().split() if len(w) > 2]
    for original in jobs:
        job = dict(original)
        full_text = (job.get("title", "") + " " + job.get("description", "")).lower()
        job_skills = set(extract_skills(full_text))
        matched = sorted(job_skills & resume_skills)
        missing = sorted(job_skills - resume_skills)
        # Skill overlap is not treated as meaningful when the provider gives no detectable skills.
        skill_score = len(matched) / len(job_skills) if job_skills else 0.0

        required_years = _experience_requirement(full_text)
        candidate_years = float(profile.get("experience_years", 0) or 0)
        if required_years is None:
            exp_score = 1.0
            exp_label = "Not stated in available description"
        else:
            exp_score = 1.0 if candidate_years >= required_years else (candidate_years / required_years if required_years else 1.0)
            exp_label = f"{required_years:g}+ years requested"

        title = job.get("title", "").lower()
        title_score = 1.0 if any(t in title for t in target_tokens) else (0.6 if any(t in full_text for t in target_tokens) else 0.25)
        score = round(100 * (0.70 * skill_score + 0.20 * exp_score + 0.10 * title_score))
        category = "Strong match" if score >= 70 else "Possible match" if score >= 45 else "Low match"
        job.update({
            "matched_skills": matched,
            "missing_skills": missing,
            "match_score": score,
            "match_category": category,
            "experience_requirement": exp_label,
            "experience_requirement_years": required_years,
        })
        ranked.append(job)
    return sorted(ranked, key=lambda x: x["match_score"], reverse=True)
