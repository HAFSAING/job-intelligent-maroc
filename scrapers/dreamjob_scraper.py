"""
Scraper Dreamjob.ma - Mode Target (anti-doublon)
=================================================
- Scrape jusqu'à TARGET_NEW nouvelles offres
- Skip automatiquement les URLs déjà en base
- Visite les pages détail UNIQUEMENT pour les nouvelles offres
- Insère dans bronze.dreamjob_raw
"""

import re
import time
import requests
import pandas as pd
from bs4 import BeautifulSoup
from datetime import datetime
from config import engine, get_existing_urls

BASE_URL   = "https://www.dreamjob.ma/"
KEYWORD    = "data"
TARGET_NEW = 100  # Nouvelles offres souhaitées
MAX_PAGES  = 50   # Sécurité
DELAY      = 1.0

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                  "AppleWebKit/537.36 (KHTML, like Gecko) "
                  "Chrome/120.0.0.0 Safari/537.36",
    "Accept-Language": "fr-FR,fr;q=0.9,en;q=0.8",
}

VILLES_MAROC = [
    "Casablanca","Rabat","Marrakech","Tanger","Fès","Fes","Agadir",
    "Meknès","Meknes","Oujda","Kénitra","Kenitra","Tétouan","Tetouan",
    "Salé","Sale","El Jadida","Mohammedia","Khouribga","Beni Mellal",
    "Nador","Settat","Berrechid","Laâyoune","Laayoune","Dakhla",
    "Témara","Temara","Safi","Essaouira","Ifrane","Ouarzazate","Maroc","Morocco"
]

CONTRATS = {
    "CDI": r"\bCDI\b", "CDD": r"\bCDD\b",
    "Stage": r"\bstage(?:s)?\b", "Freelance": r"\bfreelance\b",
    "Alternance": r"\balternance\b", "Intérim": r"\bint[ée]rim\b", "PFE": r"\bPFE\b",
}

NIVEAUX_ETUDES = [
    ("Bac+5", r"\bBac\s*\+\s*5\b|\bMaster\b|\bing[ée]nieur\b"),
    ("Bac+3", r"\bBac\s*\+\s*3\b|\bLicence\b"),
    ("Bac+2", r"\bBac\s*\+\s*2\b|\bBTS\b|\bDUT\b"),
    ("Doctorat", r"\bDoctorat\b|\bPhD\b"),
    ("Bac+4", r"\bBac\s*\+\s*4\b"),
]


def clean_text(s):
    return re.sub(r"\s+", " ", s).strip() if s else None

def extract_company_from_alt(alt):
    if not alt: return None
    cleaned = re.sub(r"\b(Emploi|Recrutement|Maroc|Morocco)\b", "", alt, flags=re.IGNORECASE)
    return re.sub(r"\s+", " ", cleaned).strip(" -–—") or None

def extract_company_from_title(title):
    if not title: return None
    patterns = [
        r"^(.+?)\s+(?:lance|recrute|recherche|ouvre|renforce)\b",
        r"\bchez\s+([A-ZÉÀÈ][\w\s&\-\.]+?)(?:\s+en|\s+pour|\s*$|,|\.|:)",
        r"^Recrutement\s+([A-ZÉÀÈ][\w\s&\-\.]+?)(?:\s*,|\s+postes|\s+pour|\s*:|\s*$)",
    ]
    for p in patterns:
        m = re.search(p, title, flags=re.IGNORECASE)
        if m:
            c = m.group(1).strip(" -–—,.:")
            if 2 < len(c) < 60:
                return c
    return None

def extract_location(text):
    if not text: return None
    for v in VILLES_MAROC:
        if re.search(rf"\b{re.escape(v)}\b", text, flags=re.IGNORECASE):
            return v
    return None

def extract_contract_type(text):
    if not text: return None
    found = [l for l, p in CONTRATS.items() if re.search(p, text, flags=re.IGNORECASE)]
    return " - ".join(found) if found else None

def extract_education(text):
    if not text: return None
    for label, pattern in NIVEAUX_ETUDES:
        if re.search(pattern, text, flags=re.IGNORECASE):
            return label
    return None

def extract_experience(text):
    if not text: return None
    for pattern in [
        r"(\d+)\s*(?:à|-|–)\s*(\d+)\s*ans?\s*d['e ]+exp[ée]rience",
        r"(?:minimum\s+)?(\d+)\s*ans?\s*(?:d['e ]+exp[ée]rience|minimum)",
    ]:
        m = re.search(pattern, text, flags=re.IGNORECASE)
        if m:
            groups = [g for g in m.groups() if g]
            return f"{groups[0]}-{groups[1]} ans" if len(groups) == 2 else f"{groups[0]} ans"
    if re.search(r"\bdébutant\b|\bjunior\b", text, flags=re.IGNORECASE):
        return "Débutant / Junior"
    if re.search(r"\bsenior\b|\bconfirm[ée]\b", text, flags=re.IGNORECASE):
        return "Senior / Confirmé"
    return None

def extract_function(title, text):
    sources = " ".join([t for t in [title, text] if t])
    metiers = ["Data Scientist","Data Engineer","Data Analyst","Machine Learning Engineer",
               "ML Engineer","BI Developer","Business Intelligence","Big Data Engineer",
               "DevOps","MLOps","Architect","Analyste","Développeur","Consultant"]
    found = [m for m in metiers if re.search(rf"\b{re.escape(m)}\b", sources, flags=re.IGNORECASE)]
    return " - ".join(found[:3]) if found else None


def get_search_url(page_num):
    return f"{BASE_URL}?s={KEYWORD}" if page_num == 1 else f"{BASE_URL}page/{page_num}/?s={KEYWORD}"


def parse_list_page(html):
    soup = BeautifulSoup(html, "lxml")
    results = []
    for art in soup.find_all("article", class_="jeg_post"):
        title_tag = art.select_one("h3.jeg_post_title a")
        if not title_tag:
            continue
        title = clean_text(title_tag.get_text())
        offer_url = title_tag.get("href", "").strip()

        date_tag = art.select_one(".jeg_meta_date a")
        posted_date = None
        if date_tag:
            m = re.search(r"\d{2}/\d{2}/\d{4}", date_tag.get_text(strip=True))
            if m:
                posted_date = m.group(0)

        img = art.select_one(".jeg_thumb img")
        company_from_alt = extract_company_from_alt(img.get("alt", "") or img.get("title", "")) if img else None

        excerpt_tag = art.select_one(".jeg_post_excerpt p")
        excerpt = clean_text(excerpt_tag.get_text()).strip('"').strip() if excerpt_tag else ""

        results.append({
            "title": title, "url": offer_url, "posted_date": posted_date,
            "company_from_alt": company_from_alt, "excerpt": excerpt,
        })
    return results


def fetch_offer_details(url):
    try:
        r = requests.get(url, headers=HEADERS, timeout=15)
        r.encoding = "utf-8"
        soup = BeautifulSoup(r.text, "lxml")
        content_div = (soup.select_one(".content-inner") or
                       soup.select_one(".entry-content") or
                       soup.select_one("article"))
        if not content_div:
            return ""
        for tag in content_div.find_all(["script", "style", "iframe", "noscript"]):
            tag.decompose()
        return clean_text(content_div.get_text(separator=" ", strip=True))
    except Exception as e:
        print(f"      ⚠️  Erreur fetch : {e}")
        return ""


def build_record(base, full_desc):
    title = base.get("title")
    excerpt = base.get("excerpt", "")
    combined = f"{excerpt} {full_desc}".strip()
    company = base.get("company_from_alt") or extract_company_from_title(title)
    location = extract_location(excerpt) or extract_location(full_desc)
    return {
        "job_title": title, "company": company, "location": location,
        "summary": excerpt, "description": full_desc[:5000] if full_desc else "",
        "sector": None, "function": extract_function(title, combined),
        "experience": extract_experience(combined), "education": extract_education(combined),
        "contract_type": extract_contract_type(combined),
        "posted_date": base.get("posted_date"), "url": base.get("url"),
        "source": "dreamjob", "scraped_at": datetime.now(),
    }


def main():
    print("=" * 60)
    print("🚀 SCRAPER DREAMJOB - Mode Target")
    print(f"   Objectif : {TARGET_NEW} nouvelles offres | Max : {MAX_PAGES} pages")
    print("=" * 60)

    existing_urls = get_existing_urls("dreamjob_raw")
    new_base_offers = []
    nb_skipped = 0
    page = 1

    # === Étape 1 : collecter les nouvelles URLs (sans visiter les détails) ===
    while len(new_base_offers) < TARGET_NEW and page <= MAX_PAGES:
        print(f"\n📄 Page {page} | ✅ {len(new_base_offers)}/{TARGET_NEW} | ♻️ {nb_skipped} skippées")
        url = get_search_url(page)
        try:
            r = requests.get(url, headers=HEADERS, timeout=15)
            r.encoding = "utf-8"
            offers = parse_list_page(r.text)
        except Exception as e:
            print(f"   ❌ Erreur : {e}")
            break

        if not offers:
            print("   ⏹️  Plus d'offres disponibles")
            break

        for offer in offers:
            offer_url = offer.get("url")
            if not offer_url:
                continue
            if offer_url in existing_urls:
                nb_skipped += 1
                print(f"   ♻️  Skip : {(offer.get('title') or '')[:55]}")
            else:
                new_base_offers.append(offer)
                existing_urls.add(offer_url)
                print(f"   ✅ Nouveau [{len(new_base_offers)}/{TARGET_NEW}] : {(offer.get('title') or '')[:45]}")

            if len(new_base_offers) >= TARGET_NEW:
                print(f"\n🎯 Objectif {TARGET_NEW} atteint !")
                break

        page += 1
        time.sleep(DELAY)

    if not new_base_offers:
        print("\n⚠️  Aucune nouvelle offre trouvée.")
        return

    # === Étape 2 : visiter les pages détail uniquement pour les nouvelles offres ===
    print(f"\n🔍 Enrichissement de {len(new_base_offers)} nouvelles offres...")
    enriched = []
    for i, base in enumerate(new_base_offers, 1):
        print(f"   [{i}/{len(new_base_offers)}] {(base.get('title') or '')[:60]}")
        full_desc = fetch_offer_details(base["url"]) if base.get("url") else ""
        enriched.append(build_record(base, full_desc))
        time.sleep(DELAY)

    df = pd.DataFrame(enriched)
    print(f"\n📊 RÉCAPITULATIF")
    print(f"   • Nouvelles offres   : {len(df)}")
    print(f"   • Offres skippées    : {nb_skipped}")
    print(f"   • Pages parcourues   : {page - 1}")
    print(f"   • Avec entreprise    : {df['company'].notna().sum()}")
    print(f"   • Avec localisation  : {df['location'].notna().sum()}")

    df.to_sql("dreamjob_raw", engine, schema="bronze", if_exists="append", index=False)
    print(f"\n✅ {len(df)} nouvelles offres insérées dans bronze.dreamjob_raw")
    print("=" * 60)


if __name__ == "__main__":
    main()