"""Eligibility checking and TF-IDF recommendations for G Connect."""
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

STATES = ["Andhra Pradesh","Arunachal Pradesh","Assam","Bihar","Chhattisgarh","Goa","Gujarat","Haryana",
 "Himachal Pradesh","Jharkhand","Karnataka","Kerala","Madhya Pradesh","Maharashtra","Manipur","Meghalaya",
 "Mizoram","Nagaland","Odisha","Punjab","Rajasthan","Sikkim","Tamil Nadu","Telangana","Tripura",
 "Uttar Pradesh","Uttarakhand","West Bengal","Andaman and Nicobar Islands","Chandigarh",
 "Dadra and Nagar Haveli and Daman and Diu","Delhi","Jammu and Kashmir","Ladakh","Lakshadweep","Puducherry"]
LEVELS = ["Class 10", "Class 12", "Diploma", "Undergraduate", "Postgraduate", "PhD"]
TYPES = ["Exam", "Scholarship", "Scheme"]

STATUS_LABELS = {
    "eligible": "Meets listed criteria",
    "ineligible": "Does not meet listed criteria",
    "incomplete": "Profile incomplete",
    "open": "No criteria listed",
}


def check_eligibility(profile, criteria):
    """Compare a profile (dict or None) with criteria rows. Rule-based, no ML.
    Each check result is True (met), False (not met) or None (profile lacks the data)."""
    by = {}
    for c in criteria:
        by.setdefault(c["criterion"], []).append(c["value"])
    if not by:
        return {"status": "open", "label": STATUS_LABELS["open"], "checks": []}
    p = profile or {}
    checks = []

    for key, label, field in (("state", "State", "state"), ("education_level", "Education level", "education_level")):
        if key in by:
            have = p.get(field)
            ok = None if not have else have.strip().lower() in [v.lower() for v in by[key]]
            checks.append({"label": label, "required": ", ".join(by[key]), "yours": have or "—", "result": ok})

    if "course" in by:
        have = (p.get("course") or "").strip().lower()
        ok = None if not have else any(v.lower() in have or have in v.lower() for v in by["course"])
        checks.append({"label": "Course", "required": "Any of: " + ", ".join(by["course"]),
                       "yours": p.get("course") or "—", "result": ok})

    if "max_income" in by:
        limit = min(float(v) for v in by["max_income"])
        inc = p.get("family_income")
        ok = None if inc is None else float(inc) <= limit
        checks.append({"label": "Family income", "required": f"Up to ₹{limit:,.0f} per year",
                       "yours": "—" if inc is None else f"₹{float(inc):,.0f}", "result": ok})

    results = [c["result"] for c in checks]
    status = "ineligible" if False in results else "incomplete" if None in results else "eligible"
    return {"status": status, "label": STATUS_LABELS[status], "checks": checks}


def profile_text(p):
    return " ".join(str(p.get(k) or "") for k in ("education_level", "course", "institution", "state", "interests"))


def recommend(profile, opportunities):
    """Return {opportunity_id: relevance_percent} using TF-IDF + cosine similarity.
    This only measures wording overlap between profile text and descriptions."""
    query = profile_text(profile).strip()
    if not opportunities or not query:
        return {}
    docs = [f"{o['title']} {o['type']} {o['organization']} {o['description']}" for o in opportunities]
    vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), sublinear_tf=True)
    matrix = vec.fit_transform(docs)
    sims = cosine_similarity(vec.transform([query]), matrix).ravel()
    return {o["id"]: round(float(s) * 100) for o, s in zip(opportunities, sims) if s > 0}
