from datetime import datetime, timedelta
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy import text
from database import engine

SECRET_KEY = "job_intelligent_maroc_secret_2024"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_HOURS = 24

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto", bcrypt__rounds=12)


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def create_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(hours=ACCESS_TOKEN_EXPIRE_HOURS)
    to_encode["exp"] = expire
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def decode_token(token: str):
    try:
        return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except JWTError:
        return None


def register_user(email: str, password: str, full_name: str):
    with engine.connect() as conn:
        existing = conn.execute(
            text("SELECT id FROM public.users WHERE email = :email"),
            {"email": email}
        ).fetchone()
        if existing:
            return None, "Email déjà utilisé"
        conn.execute(
            text("INSERT INTO public.users (email, password_hash, full_name) VALUES (:email, :pw, :name)"),
            {"email": email, "pw": hash_password(password), "name": full_name}
        )
        conn.commit()
        user = conn.execute(
            text("SELECT id, email, full_name FROM public.users WHERE email = :email"),
            {"email": email}
        ).fetchone()
        return dict(user._mapping), None


def login_user(email: str, password: str):
    with engine.connect() as conn:
        user = conn.execute(
            text("SELECT id, email, full_name, password_hash FROM public.users WHERE email = :email"),
            {"email": email}
        ).fetchone()
        if not user:
            return None, "Email introuvable"
        if not verify_password(password, user.password_hash):
            return None, "Mot de passe incorrect"
        return dict(user._mapping), None


def save_profile(user_id: int, profile: dict):
    with engine.connect() as conn:
        existing = conn.execute(
            text("SELECT id FROM public.user_profiles WHERE user_id = :uid"),
            {"uid": user_id}
        ).fetchone()
        if existing:
            conn.execute(text("""
                UPDATE public.user_profiles SET
                    job_title=:job_title, skills=:skills, experience=:experience,
                    education=:education, city=:city, contract=:contract,
                    keywords=:keywords, updated_at=NOW()
                WHERE user_id=:uid
            """), {**profile, "uid": user_id})
        else:
            conn.execute(text("""
                INSERT INTO public.user_profiles
                    (user_id, job_title, skills, experience, education, city, contract, keywords)
                VALUES (:uid, :job_title, :skills, :experience, :education, :city, :contract, :keywords)
            """), {**profile, "uid": user_id})
        conn.commit()


def get_profile(user_id: int):
    with engine.connect() as conn:
        row = conn.execute(
            text("SELECT * FROM public.user_profiles WHERE user_id = :uid"),
            {"uid": user_id}
        ).fetchone()
        if row:
            return dict(row._mapping)
        return {}
