import io
import csv
import streamlit as st
from dotenv import load_dotenv

from src.auth import init_db, register_user, authenticate_user
from src.resume_parser import extract_resume_text
from src.job_aggregator import fetch_all_jobs, build_manual_search_links
from src.matcher import analyse_resume, score_jobs
from src.report import build_report, report_to_json, report_to_csv

load_dotenv()
init_db()

st.set_page_config(page_title="CareerMatch | Resume & Job Finder", page_icon="🎯", layout="wide")

def show_login():
    st.title("🎯 CareerMatch")
    st.subheader("Sign in to your Resume & Job Matching System")
    login_tab, signup_tab = st.tabs(["Login", "Create account"])
    with login_tab:
        with st.form("login_form"):
            username = st.text_input("User ID")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Login", type="primary", use_container_width=True)
        if submitted:
            user = authenticate_user(username, password)
            if user:
                st.session_state["user"] = user
                st.rerun()
            else:
                st.error("Invalid user ID or password.")
    with signup_tab:
        st.caption("Create a local account for this application. This is not a LinkedIn/Naukri account.")
        with st.form("signup_form"):
            new_username = st.text_input("Choose a User ID")
            new_password = st.text_input("Create password", type="password")
            confirm_password = st.text_input("Confirm password", type="password")
            create = st.form_submit_button("Create account", use_container_width=True)
        if create:
            if new_password != confirm_password:
                st.error("Passwords do not match.")
            else:
                ok, message = register_user(new_username, new_password)
                (st.success if ok else st.error)(message)

if "user" not in st.session_state:
    show_login()
    st.stop()

user = st.session_state["user"]
with st.sidebar:
    st.success(f"Signed in as **{user['username']}**")
    if st.button("Log out", use_container_width=True):
        st.session_state.pop("user", None)
        st.session_state.pop("report", None)
        st.rerun()
    st.divider()
    st.header("Job search settings")
    target = st.text_input("Target job role", "Frontend Developer")
    location = st.text_input("Preferred location", "India")
    work_mode = st.selectbox("Work preference", ["Any", "Remote", "On-site", "Hybrid"])
    max_per_source = st.slider("Maximum jobs from each API", 5, 50, 20, 5)
    st.caption("API credentials are read from your .env file. Never enter your LinkedIn, Naukri, or Indeed password here.")

st.title("CareerMatch")
st.write("Upload your resume, discover available jobs from supported APIs, and compare each job with your skills and experience.")

uploaded = st.file_uploader("Upload your resume", type=["pdf", "docx", "txt"])
pasted = st.text_area("Or paste your resume text", height=160, placeholder="Paste the text of your resume here...")
experience_override = st.number_input("Your experience in years (optional correction)", min_value=0.0, max_value=40.0, value=0.0, step=0.5,
                                       help="Leave at 0 to estimate experience from your resume. Enter a value if the resume does not clearly state it.")

if st.button("Analyze resume and find jobs", type="primary", use_container_width=True):
    try:
        resume_text = extract_resume_text(uploaded.getvalue(), uploaded.name) if uploaded else pasted.strip()
        if len(resume_text.strip()) < 80:
            st.error("Please upload a readable resume or paste at least 80 characters.")
            st.stop()
        with st.spinner("Reading your resume and searching job providers..."):
            profile = analyse_resume(resume_text, target)
            if experience_override > 0:
                profile["experience_years"] = float(experience_override)
                profile["experience_source"] = "User provided"
            jobs, source_status = fetch_all_jobs(
                query=target or profile["suggested_query"],
                location=location,
                work_mode=work_mode,
                limit=max_per_source,
            )
            ranked = score_jobs(jobs, profile)
            report = build_report(resume_text, profile, ranked, source_status, target, location, work_mode)
            report["manual_search_links"] = build_manual_search_links(target, location)
        st.session_state["report"] = report
        st.success(f"Analysis finished. {len(ranked)} unique job listings were retrieved from configured APIs.")
    except Exception as exc:
        st.error(f"Analysis could not be completed: {exc}")

if "report" in st.session_state:
    report = st.session_state["report"]
    summary = report["summary"]
    st.divider()
    st.subheader("Your results")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Resume checklist", f'{summary["resume_strength"]}/100')
    c2.metric("Jobs found", summary["jobs_found"])
    c3.metric("Strong matches", summary["strong_matches"])
    c4.metric("Potential matches", summary["possible_matches"])

    with st.expander("Job API connection status", expanded=True):
        for source, status in report["source_status"].items():
            st.write(f"**{source}:** {status}")
        st.caption("A provider marked as skipped needs its API key configured. Search results depend on each provider's coverage, API access, and query.")

    st.subheader("Resume analysis")
    st.write(f"**Target role:** {report['search']['target_role']}")
    st.write(f"**Detected experience:** {report['profile']['experience_years']} years ({report['profile'].get('experience_source', 'estimated from resume')})")
    st.write(f"**Detected skills:** {', '.join(report['profile']['skills']) or 'No known skills detected'}")
    st.write(f"**Word count:** {report['profile']['word_count']}")
    st.write("**Resume checklist**")
    for check in report["resume_checks"]:
        st.write(("✅ " if check["passed"] else "⚠️ ") + check["message"])

    st.subheader("Matched jobs")
    if not report["jobs"]:
        st.warning("No API listings were found. Add API keys in .env, broaden the job title/location, or use the direct job-board search links below.")
    for i, job in enumerate(report["jobs"], 1):
        with st.expander(f'#{i} · {job["match_score"]}% · {job["title"]} — {job["company"]}'):
            st.write(f'**Match level:** {job["match_category"]}')
            st.write(f'**Location:** {job["location"] or "Not specified"}')
            st.write(f'**Source:** {job["source"]} | **Posted:** {job["posted_at"] or "Not provided"}')
            st.write(f'**Matched skills:** {", ".join(job["matched_skills"]) or "None detected"}')
            st.write(f'**Skills missing from your resume:** {", ".join(job["missing_skills"]) or "No detected skill gaps"}')
            st.write(f'**Experience requirement:** {job["experience_requirement"]}')
            if job["description"]:
                st.write(job["description"][:3000] + ("…" if len(job["description"]) > 3000 else ""))
            if job["url"]:
                st.link_button("Open original job listing", job["url"])

    st.subheader("Your skill-gap report")
    if report["skill_gaps"]:
        for gap in report["skill_gaps"]:
            st.write(f'• **{gap["skill"]}** — appears in {gap["frequency"]} retrieved job descriptions')
    else:
        st.write("No recurring skill gaps were detected in the retrieved descriptions.")

    st.subheader("Resume improvement suggestions")
    for item in report["recommendations"]:
        st.write("• " + item)

    st.subheader("Search directly on job platforms")
    st.caption("These links open the platforms' own search pages. This app does not log in to, scrape, or claim direct API access to LinkedIn, Naukri, or Indeed.")
    for item in report["manual_search_links"]:
        st.link_button(item["name"], item["url"])

    st.info("Match scores are transparent heuristic estimates based on detected skills, experience clues, and role keywords. They are not AI hiring predictions and do not guarantee selection. Job data may be incomplete or out of date; always verify the original listing.")
    st.download_button("Download full report (JSON)", report_to_json(report), "career_match_report.json", "application/json")
    st.download_button("Download job matches (CSV)", report_to_csv(report["jobs"]), "job_matches.csv", "text/csv")
