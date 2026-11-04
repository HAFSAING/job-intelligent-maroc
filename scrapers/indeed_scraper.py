"""
Scraper Indeed.ma - Mode Target (anti-doublon)
==============================================
- Scrape jusqu'à TARGET_NEW nouvelles offres par mot-clé
- Skip automatiquement les URLs déjà en base
- Continue à paginer pour compenser les skips
- Insère dans bronze.indeed_raw
"""

import re
import time
import pandas as pd
from datetime import datetime
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from bs4 import BeautifulSoup
from config import engine, get_existing_urls

KEYWORDS = [
    "data engineer", "data scientist", "data analyst",
    "business intelligence", "machine learning", "big data", "power bi",
]

TARGET_NEW = 30   # Nouvelles offres souhaitées PAR mot-clé
MAX_PAGES  = 10   # Sécurité : max pages par mot-clé

CONTRATS = {
    "CDI": r"\bCDI\b|\bpermanent\b|\bfull[- ]time\b",
    "CDD": r"\bCDD\b|\bfixed[- ]term\b",
    "Stage": r"\bstage(?:s)?\b|\binternship\b|\bintern\b",
    "Freelance": r"\bfreelance\b|\bcontractor\b",
    "Alternance": r"\balternance\b|\bapprenticeship\b",
    "Intérim": r"\bint[ée]rim\b|\btemporary\b",
    "PFE": r"\bPFE\b",
}

NIVEAUX_ETUDES = [
    ("Doctorat", r"\bDoctorat\b|\bPhD\b|\bDoctorate\b"),
    ("Bac+5",    r"\bBac\s*\+\s*5\b|\bMaster['s]?\b|\bing[ée]nieur\b|\bMSc\b"),
    ("Bac+4",    r"\bBac\s*\+\s*4\b"),
    ("Bac+3",    r"\bBac\s*\+\s*3\b|\bLicence\b|\bBachelor['s]?\b|\bBSc\b"),
    ("Bac+2",    r"\bBac\s*\+\s*2\b|\bBTS\b|\bDUT\b|\bAssociate\s+degree\b"),
]

METIERS = [
    "Data Scientist","Data Engineer","Data Analyst","Machine Learning Engineer",
    "ML Engineer","BI Developer","Business Intelligence","Big Data Engineer",
    "DevOps","MLOps","Data Architect","Power BI Developer","ETL Developer",
]

SECTEURS = {
    "Banque/Finance": r"\bbanqu(?:e|aire)\b|\bbank(?:ing)?\b|\bfinanc\w+\b",
    "Telecom": r"\bt[ée]l[ée]com\w*\b",
    "Conseil/Consulting": r"\bconsulting\b|\bconseil\b|\bcabinet\b",
    "Tech/IT": r"\bSaaS\b|\bcloud\b|\bsoftware\b|\bdigital\b",
    "Santé": r"\bsant[ée]\b|\bhealthcare\b|\bm[ée]dical\b",
}


def clean_text(s):
    return re.sub(r"\s+", " ", s).strip() if s else None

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
        r"(\d+)\s*(?:to|à|-|–)\s*(\d+)\s*(?:years?|ans?)\s*(?:of\s+)?(?:experience|d['e ]+exp[ée]rience)",
        r"(?:minimum\s+|at\s+least\s+)?(\d+)\+?\s*(?:years?|ans?)\s*(?:of\s+)?(?:experience|d['e ]+exp[ée]rience)",
    ]:
        m = re.search(pattern, text, flags=re.IGNORECASE)
        if m:
            groups = [g for g in m.groups() if g]
            return f"{groups[0]}-{groups[1]} ans" if len(groups) == 2 else f"{groups[0]} ans"
    if re.search(r"\bd[ée]butant\b|\bjunior\b|\bentry[- ]level\b", text, flags=re.IGNORECASE):
        return "Débutant / Junior"
    if re.search(r"\bsenior\b|\bconfirm[ée]\b|\blead\b", text, flags=re.IGNORECASE):
        return "Senior / Confirmé"
    return None

def extract_function(title, text):
    sources = " ".join([t for t in [title, text] if t])
    found = [m for m in METIERS if re.search(rf"\b{re.escape(m)}\b", sources, flags=re.IGNORECASE)]
    return " - ".join(found[:3]) if found else None

def extract_sector(text):
    if not text: return None
    found = [l for l, p in SECTEURS.items() if re.search(p, text, flags=re.IGNORECASE)]
    return " - ".join(found[:2]) if found else None


def init_driver():
    options = uc.ChromeOptions()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1920,1080")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--disable-extensions")
    options.add_argument("--remote-debugging-port=9222")
    return uc.Chrome(options=options, version_main=148)


def get_offer_description(driver, offer_url):
    try:
        driver.get(offer_url)
        time.sleep(2)
        soup = BeautifulSoup(driver.page_source, "lxml")
        desc = soup.find("div", id="jobDescriptionText")
        return desc.get_text(separator=" ", strip=True) if desc else ""
    except Exception as e:
        print(f"   ⚠️  Erreur description : {e}")
        return ""


def scrape_page(driver, keyword, start):
    """Scrape une page Indeed et retourne les cartes brutes."""
    url = f"https://ma.indeed.com/jobs?q={keyword.replace(' ', '+')}&start={start}"
    driver.get(url)
    time.sleep(5)

    if "Just a moment" in driver.title or "Cloudflare" in driver.page_source[:2000]:
        print("   ⏳ Cloudflare, attente 10s...")
        time.sleep(10)

    try:
        WebDriverWait(driver, 15).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "li.css-1ac2h1w"))
        )
    except Exception:
        return []

    soup = BeautifulSoup(driver.page_source, "lxml")
    return soup.find_all("li", class_="css-1ac2h1w")


def parse_card(card, keyword):
    try:
        title_link = card.find("a", attrs={"data-jk": True})
        if not title_link: return None
        data_jk   = title_link.get("data-jk")
        title_span = card.find("span", id=lambda x: x and x.startswith("jobTitle"))
        title      = clean_text(title_span.get_text()) if title_span else None
        offer_url  = f"https://ma.indeed.com/viewjob?jk={data_jk}"
        company_tag  = card.find("span", attrs={"data-testid": "company-name"})
        location_tag = card.find("div", attrs={"data-testid": "text-location"})
        meta = card.find("div", class_="jobMetaDataGroup")
        return {
            "job_title":     title,
            "company":       clean_text(company_tag.get_text()) if company_tag else None,
            "location":      clean_text(location_tag.get_text()) if location_tag else None,
            "url":           offer_url,
            "contract_card": clean_text(meta.get_text(separator=" | ")) if meta else None,
            "keyword":       keyword,
        }
    except Exception:
        return None


def scrape_keyword(driver, keyword, existing_urls):
    """Scrape pour un mot-clé jusqu'à TARGET_NEW nouvelles offres."""
    print(f"\n🔍 Mot-clé : '{keyword}'")
    new_offers = []
    nb_skipped = 0
    page = 0

    while len(new_offers) < TARGET_NEW and page < MAX_PAGES:
        start = page * 10
        print(f"   📄 Page {page + 1} | ✅ {len(new_offers)}/{TARGET_NEW} | ♻️ {nb_skipped} skippées")
        cards = scrape_page(driver, keyword, start)

        if not cards:
            print(f"   ⏹️  Plus de résultats")
            break

        for card in cards:
            parsed = parse_card(card, keyword)
            if not parsed or not parsed["url"]:
                continue

            if parsed["url"] in existing_urls:
                nb_skipped += 1
                print(f"   ♻️  Skip : {(parsed.get('job_title') or '')[:55]}")
            else:
                new_offers.append(parsed)
                existing_urls.add(parsed["url"])
                print(f"   ✅ [{len(new_offers)}/{TARGET_NEW}] : {(parsed.get('job_title') or '')[:45]}")

            if len(new_offers) >= TARGET_NEW:
                print(f"   🎯 Objectif atteint pour '{keyword}'")
                break

        page += 1
        time.sleep(3)

    return new_offers, existing_urls


def main():
    print("=" * 60)
    print("🚀 SCRAPER INDEED - Mode Target")
    print(f"   Objectif : {TARGET_NEW} nouvelles/mot-clé | Mots-clés : {len(KEYWORDS)}")
    print("=" * 60)

    existing_urls = get_existing_urls("indeed_raw")
    driver = init_driver()
    all_new = []
    seen_urls = set()

    try:
        for keyword in KEYWORDS:
            new_offers, existing_urls = scrape_keyword(driver, keyword, existing_urls)
            for offer in new_offers:
                if offer["url"] not in seen_urls:
                    seen_urls.add(offer["url"])
                    all_new.append(offer)
            time.sleep(3)
    finally:
        try:
            driver.quit()
        except Exception:
            pass

    if not all_new:
        print("\n⚠️  Aucune nouvelle offre.")
        return

    print(f"\n⬇️  Enrichissement de {len(all_new)} nouvelles offres...")
    final_data = []
    for i, offer in enumerate(all_new, 1):
        title = offer["job_title"]
        description = ""  # description récupérée via requests (driver fermé)
        contract_type = extract_contract_type(description) or offer.get("contract_card")
        education  = extract_education(description)
        experience = extract_experience(description)
        function   = extract_function(title, description)
        sector     = extract_sector(description)
        print(f"   [{i}/{len(all_new)}] {(title or '')[:60]}")

        final_data.append({
            "job_title": title, "company": offer["company"],
            "location": offer["location"], "summary": None,
            "description": description, "sector": sector,
            "function": function, "experience": experience,
            "education": education, "contract_type": contract_type,
            "posted_date": None, "url": offer["url"],
            "source": "indeed", "search_keyword": offer["keyword"],
            "scraped_at": datetime.now()
        })

    df = pd.DataFrame(final_data)
    print(f"\n📊 RÉCAPITULATIF")
    print(f"   • Total nouvelles    : {len(df)}")
    print(f"   • Avec entreprise    : {df['company'].notna().sum()}")
    print(f"   • Avec localisation  : {df['location'].notna().sum()}")

    df.to_sql("indeed_raw", engine, schema="bronze", if_exists="append", index=False)
    print(f"\n✅ {len(df)} nouvelles offres insérées dans bronze.indeed_raw")
    print("=" * 60)


if __name__ == "__main__":
    main()