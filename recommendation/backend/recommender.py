import pandas as pd
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def build_job_text(job):
    parts = []
    if job.get("job_title"):      parts.append(str(job["job_title"]) * 3)
    if job.get("skills"):         parts.append(str(job["skills"]) * 2)
    if job.get("description"):    parts.append(str(job["description"])[:800])
    if job.get("summary"):        parts.append(str(job["summary"]))
    if job.get("experience_category"): parts.append(str(job["experience_category"]))
    if job.get("city_name"):      parts.append(str(job["city_name"]))
    if job.get("contract_label"): parts.append(str(job["contract_label"]))
    if job.get("source_name"):    parts.append(str(job["source_name"]))
    return " ".join(parts).lower()


def build_candidate_text(profile):
    parts = []
    if profile.get("job_title"): parts.append(str(profile["job_title"]) * 4)
    if profile.get("skills"):    parts.append(str(profile["skills"]) * 3)
    if profile.get("keywords"):  parts.append(str(profile["keywords"]) * 2)
    if profile.get("experience"): parts.append(str(profile["experience"]))
    if profile.get("education"):  parts.append(str(profile["education"]))
    if profile.get("city"):       parts.append(str(profile["city"]))
    if profile.get("contract"):   parts.append(str(profile["contract"]))
    return " ".join(parts).lower()


def compute_bonus(job, profile):
    bonus = 0.0
    if profile.get("city") and job.get("city_name"):
        if profile["city"].lower() in str(job["city_name"]).lower():
            bonus += 0.15
    if profile.get("contract") and job.get("contract_label"):
        if profile["contract"].lower() in str(job["contract_label"]).lower():
            bonus += 0.10
    if profile.get("experience") and job.get("experience_category"):
        if profile["experience"].lower() in str(job["experience_category"]).lower():
            bonus += 0.10
    return bonus


def safe_float(val):
    try:
        f = float(val)
        if pd.isna(f) or np.isinf(f):
            return 0.0
        return round(f, 4)
    except:
        return 0.0


def get_recommendations(jobs, profile, top_n=10):
    if not jobs:
        return []

    df = pd.DataFrame(jobs)
    df = df.fillna("")

    df["job_text"] = df.apply(build_job_text, axis=1)
    candidate_text = build_candidate_text(profile)

    if not candidate_text.strip():
        return []

    all_texts = df["job_text"].tolist() + [candidate_text]

    vectorizer = TfidfVectorizer(
        ngram_range=(1, 2),
        max_features=8000,
        sublinear_tf=True,
        min_df=1
    )

    try:
        tfidf_matrix = vectorizer.fit_transform(all_texts)
        candidate_vec = tfidf_matrix[-1]
        job_vecs = tfidf_matrix[:-1]
        similarities = cosine_similarity(candidate_vec, job_vecs)[0]
    except Exception:
        similarities = np.zeros(len(df))

    similarities = np.nan_to_num(similarities, nan=0.0, posinf=1.0, neginf=0.0)
    bonuses = np.array([compute_bonus(row, profile) for _, row in df.iterrows()])
    bonuses = np.nan_to_num(bonuses, nan=0.0)

    final_scores = similarities + bonuses
    final_scores = np.clip(final_scores, 0.0, 1.0)
    final_scores = np.nan_to_num(final_scores, nan=0.0)

    df["score"] = final_scores
    top = df.nlargest(top_n, "score")

    results = []
    for _, row in top.iterrows():
        results.append({
            "job_id":      str(row.get("job_id", "")),
            "job_title":   str(row.get("job_title", "")),
            "company":     str(row.get("company_name", "N/A")),
            "city":        str(row.get("city_name", "N/A")),
            "contract":    str(row.get("contract_label", "N/A")),
            "experience":  str(row.get("experience_category", "N/A")),
            "education":   str(row.get("education_label", "N/A")),
            "source":      str(row.get("source_name", "N/A")),
            "skills":      str(row.get("skills", "")),
            "url":         str(row.get("url", "")),
            "posted_date": str(row.get("posted_date_raw", "")),
            "summary":     str(row.get("summary", ""))[:300],
            "score":       safe_float(row.get("score", 0)),
        })

    return results