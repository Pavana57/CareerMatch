import json
from collections import Counter
from datetime import datetime, timezone

def build_report(resume_text, profile, jobs, source_status, target_role="", location="", work_mode="Any"):
    gap_counts = Counter(skill for job in jobs for skill in job.get("missing_skills", []))
    gaps = [{"skill": skill, "frequency": count} for skill, count in gap_counts.most_common(15)]
    recommendations = []
    if not profile["skills"]:
        recommendations.append("Add a clearly labelled Skills section using the exact names of technologies you know.")
    if not any(c["message"] == "Projects section found" and c["passed"] for c in profile["checks"]):
        recommendations.append("Add 2–3 relevant projects. Explain the problem, technologies used, and what you personally built.")
    if not any(c["message"] == "GitHub or portfolio link found" and c["passed"] for c in profile["checks"]):
        recommendations.append("Add a GitHub profile or portfolio link with working project repositories.")
    if not any(c["message"] == "Measurable outcomes may be present" and c["passed"] for c in profile["checks"]):
        recommendations.append("Add measurable results where truthful, such as load time improvements, users served, or test coverage.")
    if gaps:
        recommendations.append("Prioritise the recurring missing skills shown below, but learn them only if they are relevant to your target roles.")
    if not recommendations:
        recommendations.append("Keep the resume tailored to each role and verify that all links, dates, and claims are accurate.")

    strong = sum(1 for j in jobs if j["match_score"] >= 70)
    possible = sum(1 for j in jobs if 45 <= j["match_score"] < 70)
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "search": {"target_role": target_role, "location": location, "work_mode": work_mode},
        "summary": {"resume_strength": profile["resume_strength"], "jobs_found": len(jobs),
                    "strong_matches": strong, "possible_matches": possible},
        "profile": profile,
        "resume_checks": profile["checks"],
        "jobs": jobs,
        "skill_gaps": gaps,
        "recommendations": recommendations,
        "source_status": source_status,
        "disclaimer": "Heuristic resume/job comparison only. Not an AI hiring decision or a guarantee of suitability or employment."
    }

def report_to_json(report):
    return json.dumps(report, indent=2, ensure_ascii=False)

def report_to_csv(jobs):
    import csv
    import io
    buffer = io.StringIO()
    fields = ["title", "company", "location", "source", "posted_at", "match_score", "match_category",
              "matched_skills", "missing_skills", "experience_requirement", "url"]
    writer = csv.DictWriter(buffer, fieldnames=fields, extrasaction="ignore")
    writer.writeheader()
    for job in jobs:
        row = dict(job)
        row["matched_skills"] = ", ".join(job.get("matched_skills", []))
        row["missing_skills"] = ", ".join(job.get("missing_skills", []))
        writer.writerow(row)
    return buffer.getvalue()
