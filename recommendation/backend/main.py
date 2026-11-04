from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
from database import get_all_jobs
from recommender import get_recommendations
from auth import (
    register_user, login_user, create_token,
    decode_token, save_profile, get_profile
)

app = FastAPI(title="Job Intelligent Maroc - API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class RegisterBody(BaseModel):
    email: str
    password: str
    full_name: str

class LoginBody(BaseModel):
    email: str
    password: str

class ProfileBody(BaseModel):
    job_title: Optional[str] = ""
    skills: Optional[str] = ""
    experience: Optional[str] = ""
    education: Optional[str] = ""
    city: Optional[str] = ""
    contract: Optional[str] = ""
    keywords: Optional[str] = ""

class RecommendBody(BaseModel):
    job_title: Optional[str] = ""
    skills: Optional[str] = ""
    experience: Optional[str] = ""
    education: Optional[str] = ""
    city: Optional[str] = ""
    contract: Optional[str] = ""
    keywords: Optional[str] = ""
    top_n: Optional[int] = 10

def get_current_user(authorization: str = None):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Token manquant")
    token = authorization.replace("Bearer ", "")
    payload = decode_token(token)
    if not payload:
        raise HTTPException(status_code=401, detail="Token invalide ou expiré")
    return payload

@app.get("/")
def root():
    return {"message": "Job Intelligent Maroc API"}

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/auth/register")
def register(body: RegisterBody):
    user, error = register_user(body.email, body.password, body.full_name)
    if error:
        raise HTTPException(status_code=400, detail=error)
    token = create_token({"user_id": user["id"], "email": user["email"]})
    return {"token": token, "user": {"id": user["id"], "email": user["email"], "full_name": user["full_name"]}}

@app.post("/auth/login")
def login(body: LoginBody):
    user, error = login_user(body.email, body.password)
    if error:
        raise HTTPException(status_code=401, detail=error)
    token = create_token({"user_id": user["id"], "email": user["email"]})
    return {"token": token, "user": {"id": user["id"], "email": user["email"], "full_name": user["full_name"]}}

@app.get("/profile")
def get_my_profile(authorization: str = Header(None)):
    user = get_current_user(authorization)
    profile = get_profile(user["user_id"])
    return {"profile": profile}

@app.post("/profile")
def save_my_profile(body: ProfileBody, authorization: str = Header(None)):
    user = get_current_user(authorization)
    save_profile(user["user_id"], body.model_dump())
    return {"message": "Profil sauvegardé"}

@app.post("/recommend")
def recommend(body: RecommendBody, authorization: str = Header(None)):
    user = get_current_user(authorization)
    try:
        jobs = get_all_jobs()
        if not jobs:
            return {"error": "Aucune offre trouvée", "recommendations": []}
        results = get_recommendations(jobs=jobs, profile=body.model_dump(), top_n=body.top_n)
        save_profile(user["user_id"], {k: v for k, v in body.model_dump().items() if k != "top_n"})
        return {"total_jobs_analyzed": len(jobs), "recommendations": results}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/recommend/from-profile")
def recommend_from_profile(authorization: str = Header(None)):
    user = get_current_user(authorization)
    profile = get_profile(user["user_id"])
    if not profile:
        raise HTTPException(status_code=400, detail="Aucun profil trouvé")
    try:
        jobs = get_all_jobs()
        results = get_recommendations(jobs=jobs, profile=profile, top_n=10)
        return {"total_jobs_analyzed": len(jobs), "recommendations": results}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/jobs/count")
def jobs_count():
    try:
        jobs = get_all_jobs()
        return {"total": len(jobs)}
    except Exception as e:
        return {"error": str(e)}



# Ajouter cet endpoint dans main.py

@app.get("/jobs/recent")
def jobs_recent(limit: int = 10):
    """Dernières offres par date de scraping"""
    try:
        jobs = get_all_jobs()
        # Trier par date décroissante
        def get_date(j):
            d = j.get("posted_date_raw") or ""
            return str(d)
        sorted_jobs = sorted(jobs, key=get_date, reverse=True)
        top = sorted_jobs[:limit]
        results = []
        for job in top:
            results.append({
                "job_id":      str(job.get("job_id", "")),
                "job_title":   str(job.get("job_title", "")),
                "company":     str(job.get("company_name", "N/A")),
                "city":        str(job.get("city_name", "N/A")),
                "contract":    str(job.get("contract_label", "N/A")),
                "experience":  str(job.get("experience_category", "N/A")),
                "source":      str(job.get("source_name", "N/A")),
                "skills":      str(job.get("skills", "")),
                "url":         str(job.get("url", "")),
                "posted_date": str(job.get("posted_date_raw", "")),
                "summary":     str(job.get("summary", ""))[:300],
            })
        return {"jobs": results}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))