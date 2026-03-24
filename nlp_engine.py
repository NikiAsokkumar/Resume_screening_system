import pandas as pd
import re
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from config import BASE_DIR
import os

# -----------------------------
# 🔹 Load Datasets
# -----------------------------

SKILL_PATH = os.path.join(BASE_DIR, "data", "Skillset.csv")
JD_PATH = os.path.join(BASE_DIR, "data", "job_title_des.csv")

skills_df = pd.read_csv(SKILL_PATH)
jd_df = pd.read_csv(JD_PATH)

skills_df['Skill_name'] = skills_df['Skill_name'].str.lower().str.strip()
skills_df['Skill_category'] = skills_df['Skill_category'].str.strip()

jd_df = jd_df.dropna(subset=['Job Title', 'Job Description'])


# -----------------------------
# 🔹 Cleaning Functions
# -----------------------------

def clean_text(text):
    text = text.lower()
    text = re.sub(r'[^a-z\s]', ' ', text)
    text = re.sub(r'\s+', ' ', text).strip()
    return text


# -----------------------------
# 🔹 Skill Normalization
# -----------------------------

SKILL_SYNONYMS = {
    "cnn": "deep learning",
    "transfer learning": "deep learning",
    "resnet": "deep learning",
    "lstm": "deep learning",
    "gan": "deep learning",
    "bert": "nlp",
    "transformer": "nlp"
}

def normalize_skills(text):
    for key, value in SKILL_SYNONYMS.items():
        text = text.replace(key, value)
    return text


# -----------------------------
# 🔹 Skill Ontology
# -----------------------------

SKILL_ONTOLOGY = {
    "Data Science": {
        "machine learning": [
            "supervised learning",
            "unsupervised learning",
            "reinforcement learning"
        ],
        "deep learning": [
            "cnn",
            "rnn",
            "lstm",
            "gan"
        ]
    }
}


# -----------------------------
# 🔹 Semantic Similarity
# -----------------------------

def compute_semantic_score(resume_text, selected_domain):

    # Get JD rows that belong to that domain
    domain_skills = skills_df[
        skills_df['Skill_category'] == selected_domain
    ]['Skill_name'].tolist()

    # Filter JD where description contains domain skills
    filtered_jd = jd_df[
        jd_df['Job Description'].str.lower().apply(
            lambda x: any(skill in x for skill in domain_skills)
        )
    ]

    if filtered_jd.empty:
        return 0

    filtered_jd['Clean_Description'] = filtered_jd['Job Description'].apply(clean_text)
    filtered_jd['Clean_Description'] = filtered_jd['Clean_Description'].apply(normalize_skills)

    vectorizer = TfidfVectorizer(
        stop_words='english',
        ngram_range=(1, 2),
        max_features=5000
    )

    documents = [resume_text] + filtered_jd['Clean_Description'].tolist()
    tfidf_matrix = vectorizer.fit_transform(documents)

    similarity_scores = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:])[0]

    return max(similarity_scores)
# -----------------------------
# 🔹 Keyword Score
# -----------------------------

def compute_keyword_score(resume_text, selected_domain):

    domain_skills = skills_df[
        skills_df['Skill_category'] == selected_domain
    ]['Skill_name'].tolist()

    matched = [skill for skill in domain_skills if skill in resume_text]

    if len(domain_skills) == 0:
        return 0, []

    score = len(matched) / len(domain_skills)
    return score, matched


# -----------------------------
# 🔹 Missing Skills
# -----------------------------

def compute_missing_skills(resume_text, selected_domain):

    domain_skills = skills_df[
        skills_df['Skill_category'] == selected_domain
    ]['Skill_name'].tolist()

    matched = []
    missing = []

    ontology = SKILL_ONTOLOGY.get(selected_domain, {})

    for skill in domain_skills:

        if skill in resume_text:
            matched.append(skill)
        else:
            ignore = False
            for parent, children in ontology.items():
                if skill in children and parent in resume_text:
                    ignore = True
                    break

            if not ignore:
                missing.append(skill)

    return matched, missing


# -----------------------------
# 🔹 Final Evaluation
# -----------------------------

def evaluate_resume(resume_text, selected_domain):

    resume_text = clean_text(resume_text)
    resume_text = normalize_skills(resume_text)

    semantic_score = compute_semantic_score(resume_text, selected_domain)
    keyword_score, _ = compute_keyword_score(resume_text, selected_domain)

    hybrid_score = (0.6 * semantic_score) + (0.4 * keyword_score)
    fit_percentage = round(hybrid_score * 100, 2)

    matched_skills, missing_skills = compute_missing_skills(
        resume_text,
        selected_domain
    )

    # Decision
    if fit_percentage >= 50:
        decision = "Strong Match"
    elif fit_percentage >= 30:
        decision = "Moderate Match"
    else:
        decision = "Low Match"

    # Confidence
    if semantic_score >= 0.5:
        confidence = "High Confidence"
    elif semantic_score >= 0.3:
        confidence = "Medium Confidence"
    else:
        confidence = "Low Confidence"

    return {
        "semantic_score": round(semantic_score, 4),
        "keyword_score": round(keyword_score, 4),
        "hybrid_score": fit_percentage,
        "decision": decision,
        "confidence": confidence,
        "matched_skills": matched_skills,
        "missing_skills": missing_skills[:5]
    }

def recommend_domain(resume_text):

    resume_text = clean_text(resume_text)
    resume_text = normalize_skills(resume_text)

    domains = skills_df['Skill_category'].unique().tolist()

    if not domains:
        return "General"

    best_domain = domains[0]   # default fallback
    best_score = -1

    for domain in domains:
        score = compute_semantic_score(resume_text, domain)

        if score > best_score:
            best_score = score
            best_domain = domain

    return best_domain