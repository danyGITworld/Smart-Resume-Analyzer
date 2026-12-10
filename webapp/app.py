import re
import io
import string
import base64

import pdfplumber
import docx
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from flask import Flask, render_template, request, redirect, url_for, flash

app = Flask(__name__)
app.secret_key = "dev-secret-key"

ALLOWED_EXTENSIONS = {"pdf", "docx"}
MAX_FILE_SIZE_MB = 5
app.config["MAX_CONTENT_LENGTH"] = MAX_FILE_SIZE_MB * 1024 * 1024


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def extract_text_from_pdf(file_stream):
    text = ""
    with pdfplumber.open(file_stream) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"
    return text


def extract_text_from_docx(file_stream):
    document = docx.Document(file_stream)
    return "\n".join(p.text for p in document.paragraphs)


def parse_resume(file_storage):
    filename = file_storage.filename
    if not filename or not allowed_file(filename):
        raise ValueError("Please upload a PDF or DOCX file.")

    file_bytes = io.BytesIO(file_storage.read())

    if filename.lower().endswith(".pdf"):
        text = extract_text_from_pdf(file_bytes)
    else:
        text = extract_text_from_docx(file_bytes)

    if not text.strip():
        raise ValueError("Couldn't read any text from this file. Is it a scanned PDF?")

    return filename, text


def check_contact_info(text):
    email_pattern = r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+"
    phone_pattern = r"(\+?\d{1,3}[-.\s]?)?\(?\d{3,5}\)?[-.\s]?\d{3}[-.\s]?\d{3,4}"

    has_email = bool(re.search(email_pattern, text))
    has_phone = bool(re.search(phone_pattern, text))

    score = (8 if has_email else 0) + (7 if has_phone else 0)
    return score, {"email_found": has_email, "phone_found": has_phone}


def check_section_presence(text):
    text_lower = text.lower()
    sections = {
        "education": ["education", "academic", "qualification"],
        "skills": ["skills", "technical skills", "competencies"],
        "projects": ["projects", "project work"],
        "experience": ["experience", "internship", "work history"],
        "certifications": ["certification", "certifications", "courses"],
    }
    found = {s: any(kw in text_lower for kw in kws) for s, kws in sections.items()}
    weights = {"education": 15, "skills": 15, "projects": 15, "experience": 10, "certifications": 10}
    score = sum(weights[s] for s, present in found.items() if present)
    return score, found


def check_resume_completeness(text):
    word_count = len(text.split())
    if word_count < 100:
        return 3, word_count
    elif word_count < 250:
        return 9, word_count
    return 15, word_count


def analyze_resume_score(text):
    contact_score, contact_details = check_contact_info(text)
    section_score, section_details = check_section_presence(text)
    completeness_score, word_count = check_resume_completeness(text)

    completeness_scaled = round((completeness_score / 15) * 20)
    total = min(contact_score + section_score + completeness_scaled, 100)

    breakdown = {
        "Contact info (out of 15)": contact_score,
        "Sections (out of 65)": section_score,
        "Length (out of 20)": completeness_scaled,
    }
    details = {"contact": contact_details, "sections": section_details, "word_count": word_count}
    return total, breakdown, details


ROLE_KEYWORDS = {
    "Data Analyst": ["sql", "excel", "python", "power bi", "tableau", "data cleaning",
                     "statistics", "pandas", "numpy", "data visualization", "reporting"],
    "Web Developer": ["html", "css", "javascript", "react", "node.js", "rest api",
                      "git", "responsive design", "mongodb", "sql"],
    "AI Engineer": ["python", "machine learning", "deep learning", "tensorflow",
                    "pytorch", "nlp", "computer vision", "scikit-learn", "data preprocessing"],
    "Cloud Engineer": ["aws", "azure", "gcp", "docker", "kubernetes", "ci/cd",
                       "terraform", "linux", "networking", "cloud security"],
}


def preprocess_text(text):
    text = text.lower()
    return text.translate(str.maketrans("", "", string.punctuation))


def check_ats_keywords(text, role):
    processed = preprocess_text(text)
    required = ROLE_KEYWORDS[role]
    matched = [kw for kw in required if kw in processed]
    missing = [kw for kw in required if kw not in processed]
    pct = round((len(matched) / len(required)) * 100)
    return matched, missing, pct


def generate_feedback(score_details, missing_keywords, ats_score):
    suggestions = []
    contact = score_details["contact"]
    sections = score_details["sections"]

    if not contact["email_found"]:
        suggestions.append("Add an email address to your contact details.")
    if not contact["phone_found"]:
        suggestions.append("Add a phone number so recruiters can reach you.")
    if not sections["education"]:
        suggestions.append("Add an Education section with your degree and college.")
    if not sections["skills"]:
        suggestions.append("Add a Skills section that lists your technical skills.")
    if not sections["projects"]:
        suggestions.append("Add a Projects section. Recruiters look for this first.")
    if not sections["experience"]:
        suggestions.append("Add an Internship/Experience section if you have one.")
    if not sections["certifications"]:
        suggestions.append("List any certifications or online courses you've done.")
    if score_details["word_count"] < 250:
        suggestions.append("Your resume is on the short side. Add more detail to your projects and skills.")
    if missing_keywords:
        suggestions.append(f"Try working in these keywords for the role: {', '.join(missing_keywords[:5])}.")
    if ats_score < 50:
        suggestions.append("Not many keywords match this role. Tailor the resume to the job description.")
    if not suggestions:
        suggestions.append("Nothing major to fix. Your resume covers all the sections we check.")
    return suggestions


def make_score_chart(breakdown):
    labels = list(breakdown.keys())
    values = list(breakdown.values())
    max_values = [15, 65, 20]

    fig, ax = plt.subplots(figsize=(5, 4))
    ax.bar(labels, values, color="#6C5CE7")
    ax.bar(labels, [m - v for m, v in zip(max_values, values)], bottom=values, color="#DFE6E9")
    ax.set_ylabel("Points")
    ax.set_title("Score breakdown")
    plt.xticks(rotation=20, ha="right")
    plt.tight_layout()
    return fig_to_base64(fig)


def make_ats_chart(matched, missing, role, ats_score):
    fig, ax = plt.subplots(figsize=(4, 4))
    ax.pie([len(matched), len(missing)], labels=["Matched", "Missing"],
           autopct="%1.0f%%", colors=["#00B894", "#D63031"], startangle=90)
    ax.set_title(f"{role} keywords ({ats_score}%)")
    plt.tight_layout()
    return fig_to_base64(fig)


def fig_to_base64(fig):
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=100)
    plt.close(fig)
    buf.seek(0)
    return base64.b64encode(buf.read()).decode("utf-8")


@app.route("/", methods=["GET"])
def index():
    return render_template("index.html", roles=list(ROLE_KEYWORDS.keys()))


@app.route("/analyze", methods=["POST"])
def analyze():
    file = request.files.get("resume")
    role = request.form.get("role")

    if not file or file.filename == "":
        flash("Choose a resume file first.")
        return redirect(url_for("index"))

    if role not in ROLE_KEYWORDS:
        flash("Pick a role from the list.")
        return redirect(url_for("index"))

    try:
        filename, text = parse_resume(file)
    except ValueError as e:
        flash(str(e))
        return redirect(url_for("index"))

    score, breakdown, details = analyze_resume_score(text)
    matched, missing, ats_score = check_ats_keywords(text, role)
    feedback = generate_feedback(details, missing, ats_score)

    score_chart = make_score_chart(breakdown)
    ats_chart = make_ats_chart(matched, missing, role, ats_score)

    return render_template(
        "result.html",
        filename=filename,
        role=role,
        score=score,
        breakdown=breakdown,
        matched=matched,
        missing=missing,
        ats_score=ats_score,
        feedback=feedback,
        score_chart=score_chart,
        ats_chart=ats_chart,
    )


if __name__ == "__main__":
    app.run(debug=True)
