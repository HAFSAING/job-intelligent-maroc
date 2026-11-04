"""
Scraper LinkedIn - Mode Target (anti-doublon)
=============================================
- Scrape jusqu'à TARGET_NEW nouvelles offres par mot-clé
- Skip automatiquement les URLs déjà en base
- Continue à paginer pour compenser les skips
- Insère dans bronze.linkedin_raw
"""

import re
import time
import requests
import pandas as pd
from bs4 import BeautifulSoup
from datetime import datetime
from config import engine, get_existing_urls

KEYWORDS = [
    "data engineer", "data scientist", "data analyst",
    "business intelligence", "machine learning",
]
LOCATION   = "Morocco"
TARGET_NEW = 50   # Nouvelles offres souhaitées PAR mot-clé
MAX_PAGES  = 20   # Sécurité par mot-clé (20 × 25 = 500 offres max)

LIST_URL   = ("https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search"
              "?keywords={kw}&location={loc}&start={start}")
DETAIL_URL = "https://www.linkedin.com/jobs-guest/jobs/api/jobPosting/{job_id}"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                  "AppleWebKit/537.36 (KHTML, like Gecko) "
                  "Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "fr-FR,fr;q=0.9,en;q=0.8",
}

NIVEAUX_ETUDES = [
    ("Doctorat", r"\bDoctorat\b|\bPhD\b|\bDoctorate\b"),
    ("Bac+5",    r"\bBac\s*\+\s*5\b|\bMaster['s]?\b|\bing[ée]nieur\b|\bMSc\b"),
    ("Bac+4",    r"\bBac\s*\+\s*4\b"),
    ("Bac+3",    r"\bBac\s*\+\s*3\b|\bLicence\b|\bBachelor['s]?\b|\bBSc\b"),
    ("Bac+2",    r"\bBac\s*\+\s*2\b|\bBTS\b|\bDUT\b|\bAssociate\s+degree\b"),
]


def clean_text(s):
    return re.sub(r"\s+", " ", s).strip() if s else None

def extract_job_id(url):
    if not url: return None
    m = re.search(r"-(\d{8,})/?(?:\?|$)", url)
    return m.group(1) if m else None

def extract_education(text):
    if not text: return None
    for label, pattern in NIVEAUX_ETUDES:
        if re.search(pattern, text, flags=re.IGNORECASE):
            return label
    return None

def extract_experience_years(text):
    if not text: return None
    for pattern in [
        r"(\d+)\s*(?:to|à|-|–)\s*(\d+)\s*(?:years?|ans?)\s*(?:of\s+)?(?:experience|d['e ]+exp[ée]rience)",
        r"(?:minimum\s+|at\s+least\s+)?(\d+)\+?\s*(?:years?|ans?)\s*(?:of\s+)?(?:experience|d['e ]+exp[ée]rience)",
    ]:
        m = re.search(pattern, text, flags=re.IGNORECASE)
        if m:
            groups = [g for g in m.groups() if g]
            return f"{groups[0]}-{groups[1]} ans" if len(groups) == 2 else f"{groups[0]} ans"
    return None


def get_offer_details(offer_url):
    details = {"description": "", "experience_level": None,
               "contract_type": None, "function": None, "sector": None, "job_id": None}
    job_id = extract_job_id(offer_url)
    if not job_id:
        return details
    details["job_id"] = job_id
    try:
        r = requests.get(DETAIL_URL.format(job_id=job_id), headers=HEADERS, timeout=15)
        if r.status_code != 200:
            return details
        r.encoding = "utf-8"
        soup = BeautifulSoup(r.text, "lxml")
        desc = soup.find("div", class_="show-more-less-html__markup")
        if desc:
            details["description"] = clean_text(desc.get_text(separator=" "))
        criteria_list = soup.find("ul", class_="description__job-criteria-list")
        if criteria_list:
            for item in criteria_list.find_all("li", class_="description__job-criteria-item"):
                header = item.find("h3", class_="description__job-criteria-subheader")
                value  = item.find("span", class_="description__job-criteria-text")
                if not header or not value:
                    continue
                h = header.get_text(strip=True).lower()
                v = clean_text(value.get_text())
                if "niveau" in h or "seniority" in h: details["experience_level"] = v
                elif "type" in h or "employment" in h: details["contract_type"] = v
                elif "fonction" in h or "function" in h: details["function"] = v
                elif "secteur" in h or "industries" in h: details["sector"] = v
    except Exception as e:
        print(f"      ⚠️  Erreur détails : {e}")
    return details


def parse_card(card, keyword):
    try:
        title_tag   = card.find("h3", class_="base-search-card__title")
        company_tag = card.find("h4", class_="base-search-card__subtitle")
        loc_tag     = card.find("span", class_="job-search-card__location")
        link_tag    = card.find("a", class_="base-card__full-link")
        time_tag    = (card.find("time", class_="job-search-card__listdate") or
                       card.find("time", class_="job-search-card__listdate--new"))
        return {
            "title":       clean_text(title_tag.get_text()) if title_tag else None,
            "company":     clean_text(company_tag.get_text()) if company_tag else None,
            "location":    clean_text(loc_tag.get_text()) if loc_tag else None,
            "url":         link_tag["href"].split("?")[0] if link_tag and link_tag.has_attr("href") else None,
            "posted_date": time_tag.get("datetime") if time_tag else None,
            "keyword":     keyword,
        }
    except Exception:
        return None


def scrape_keyword(keyword, existing_urls):
    """Scrape pour un mot-clé jusqu'à TARGET_NEW nouvelles offres."""
    print(f"\n🔍 Mot-clé : '{keyword}'")
    new_offers = []
    nb_skipped = 0
    page = 0

    while len(new_offers) < TARGET_NEW and page < MAX_PAGES:
        start = page * 25
        url = LIST_URL.format(kw=keyword.replace(" ", "%20"), loc=LOCATION, start=start)
        try:
            r = requests.get(url, headers=HEADERS, timeout=15)
            if r.status_code != 200:
                break
            r.encoding = "utf-8"
            cards = BeautifulSoup(r.text, "lxml").find_all("div", class_="base-card")
        except Exception as e:
            print(f"   ⚠️  Erreur : {e}")
            break

        if not cards:
            print(f"   ⏹️  Plus de résultats à la page {page + 1}")
            break

        for card in cards:
            parsed = parse_card(card, keyword)
            if not parsed or not parsed["url"]:
                continue
            if parsed["url"] in existing_urls:
                nb_skipped += 1
                print(f"   ♻️  Skip : {(parsed.get('title') or '')[:55]}")
            else:
                new_offers.append(parsed)
                existing_urls.add(parsed["url"])
                print(f"   ✅ [{len(new_offers)}/{TARGET_NEW}] : {(parsed.get('title') or '')[:45]}")

            if len(new_offers) >= TARGET_NEW:
                print(f"   🎯 Objectif {TARGET_NEW} atteint pour '{keyword}'")
                break

        page += 1
        time.sleep(2)

    print(f"   📊 {len(new_offers)} nouvelles | {nb_skipped} skippées | {page} pages")
    return new_offers, existing_urls


def main():
    print("=" * 60)
    print("🚀 SCRAPER LINKEDIN - Mode Target")
    print(f"   Objectif : {TARGET_NEW} nouvelles/mot-clé | Mots-clés : {len(KEYWORDS)}")
    print("=" * 60)

    # Chargement unique des URLs existantes
    existing_urls = get_existing_urls("linkedin_raw")

    all_new_offers = []
    seen_urls = set()

    for keyword in KEYWORDS:
        new_offers, existing_urls = scrape_keyword(keyword, existing_urls)
        for offer in new_offers:
            if offer["url"] not in seen_urls:
                seen_urls.add(offer["url"])
                all_new_offers.append(offer)

    if not all_new_offers:
        print("\n⚠️  Aucune nouvelle offre.")
        return

    print(f"\n⬇️  Enrichissement de {len(all_new_offers)} nouvelles offres...")
    final_data = []
    for i, offer in enumerate(all_new_offers, 1):
        title_short = (offer["title"] or "?")[:50]
        details = get_offer_details(offer["url"])
        education = extract_education(details["description"])
        exp_fallback = extract_experience_years(details["description"])

        tags = []
        if details["function"]:    tags.append(f"F:{details['function'][:18]}")
        if details["contract_type"]: tags.append(f"C:{details['contract_type'][:12]}")
        if details["sector"]:      tags.append(f"S:{details['sector'][:18]}")
        print(f"   [{i}/{len(all_new_offers)}] {title_short} → {' | '.join(tags) or '⚪'}")

        final_data.append({
            "job_title": offer["title"], "company": offer["company"],
            "location": offer["location"], "summary": None,
            "description": details["description"][:5000] if details["description"] else "",
            "sector": details["sector"], "function": details["function"],
            "experience": details["experience_level"] or exp_fallback,
            "education": education, "contract_type": details["contract_type"],
            "posted_date": offer["posted_date"], "url": offer["url"],
            "job_id": details["job_id"], "source": "linkedin",
            "search_keyword": offer["keyword"], "scraped_at": datetime.now()
        })
        time.sleep(0.5)

    df = pd.DataFrame(final_data)
    print(f"\n📊 RÉCAPITULATIF")
    print(f"   • Total nouvelles    : {len(df)}")
    print(f"   • Avec entreprise    : {df['company'].notna().sum()}")
    print(f"   • Avec localisation  : {df['location'].notna().sum()}")
    print(f"   • Avec fonction      : {df['function'].notna().sum()}")
    print(f"   • Avec contrat       : {df['contract_type'].notna().sum()}")

    df.to_sql("linkedin_raw", engine, schema="bronze", if_exists="append", index=False)
    print(f"\n✅ {len(df)} nouvelles offres insérées dans bronze.linkedin_raw")
    print("=" * 60)


if __name__ == "__main__":
    main()