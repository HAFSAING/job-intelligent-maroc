import os
from sqlalchemy import create_engine, text
from dotenv import load_dotenv

load_dotenv()

DB_HOST     = os.getenv("DB_HOST")
DB_PORT     = os.getenv("DB_PORT")
DB_NAME     = os.getenv("DB_NAME")
DB_USER     = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")

DATABASE_URL = f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
engine = create_engine(DATABASE_URL)


def get_existing_urls(table_name, schema="bronze"):
    """
    Retourne un SET des URLs déjà présentes en base.
    Utilisé pour skip les offres déjà scrapées.
    """
    try:
        with engine.connect() as conn:
            result = conn.execute(
                text(f"SELECT url FROM {schema}.{table_name} WHERE url IS NOT NULL")
            )
            urls = set(row[0] for row in result.fetchall())
            print(f"   📦 {len(urls)} URLs déjà en base ({schema}.{table_name})")
            return urls
    except Exception:
        print(f"   📦 Table {schema}.{table_name} vide ou inexistante → première exécution")
        return set()


if __name__ == "__main__":
    try:
        with engine.connect() as conn:
            result = conn.execute(text("SELECT version();"))
            print("✅ Connexion réussie !")
            print(result.fetchone()[0])
    except Exception as e:
        print(f"❌ Erreur : {e}")