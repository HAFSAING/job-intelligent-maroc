"""
Scraper ReKrute.com - Mode Target (anti-doublon)
=================================================
- Scrape jusqu'à TARGET_NEW nouvelles offres
- Skip automatiquement les URLs déjà en base
- Continue à paginer pour compenser les skips
- Insère dans bronze.rekrute_raw
"""

import time
import requests
import pandas as pd
from bs4 import BeautifulSoup
from datetime import datetime
from config import engine, get_existing_urls

BASE_URL   = "https://www.rekrute.com/offres.html"
KEYWORD    = "data"
TARGET_NEW = 100  # Nouvelles offres souhaitées
MAX_PAGES  = 50   # Sécurité : max pages à scraper

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                  "AppleWebKit/537.36 (KHTML, like Gecko) "
                  "Chrome/120.0.0.0 Safari/537.36",
    "Accept-Language": "fr-FR,fr;q=0.9,en;q=0.8",
}


def extract_field_from_li(li, label):
    text = li.get_text(separator=" ", strip=True)
    if label in text:
        values = [a.get_text(strip=True) for a in li.find_all("a")]
        if values:
            return " - ".join(values)
        return text.replace(label, "").strip(" :-")
    return None


def parse_offer(li_offer):
    company = None
    logo = li_offer.find("img", class_="photo")
    if logo:
        if logo.has_attr("alt") and logo["alt"].strip():
            company = logo["alt"].strip()
        elif logo.has_attr("title") and logo["title"].strip():
            company = logo["title"].strip()

    title_tag = li_offer.find("a", class_="titreJob")
    title = title_tag.get_text(strip=True) if title_tag else None

    offer_url = None
    if title_tag and title_tag.has_attr("href"):
        href = title_tag["href"]
        offer_url = href if href.startswith("http") else "https://www.rekrute.com" + href

    location = None
    if title and "|" in title:
        location = title.split("|")[-1].strip()
        title = title.split("|")[0].strip()

    info_divs = li_offer.find_all("div", class_="info")
    description, summary = "", ""
    if len(info_divs) >= 1:
        spans = info_divs[0].find_all("span")
        if spans:
            summary = " ".join(s.get_text(strip=True) for s in spans)
    if len(info_divs) >= 2:
        spans = info_divs[1].find_all("span")
        if spans:
            description = spans[-1].get_text(separator=" ", strip=True)

    date_tag = li_offer.find("em", class_="date")
    posted_date = None
    if date_tag:
        date_spans = date_tag.find_all("span")
        if len(date_spans) >= 2:
            posted_date = f"du {date_spans[0].get_text(strip=True)} au {date_spans[1].get_text(strip=True)}"

    sector = function = experience = education = contract_type = None
    for ul in li_offer.find_all("ul"):
        for li in ul.find_all("li"):
            txt = li.get_text(separator=" ", strip=True)
            if "Secteur d'activité" in txt:
                sector = extract_field_from_li(li, "Secteur d'activité :")
            elif "Fonction" in txt and "Fonctions" not in txt:
                function = extract_field_from_li(li, "Fonction :")
            elif "Expérience requise" in txt:
                experience = extract_field_from_li(li, "Expérience requise :")
            elif "Niveau d'étude" in txt:
                education = extract_field_from_li(li, "Niveau d'étude demandé :")
            elif "Type de contrat" in txt:
                a_tags = li.find_all("a")
                ct = a_tags[0].get_text(strip=True) if a_tags else None
                if "Télétravail" in txt:
                    if "Hybride" in txt:
                        ct = f"{ct} - Hybride" if ct else "Hybride"
                    elif "Oui" in txt:
                        ct = f"{ct} - Télétravail Oui" if ct else "Télétravail Oui"
                    elif "Non" in txt:
                        ct = f"{ct} - Télétravail Non" if ct else "Télétravail Non"
                contract_type = ct

    return {
        "job_title": title, "company": company, "location": location,
        "summary": summary, "description": description, "sector": sector,
        "function": function, "experience": experience, "education": education,
        "contract_type": contract_type, "posted_date": posted_date,
        "url": offer_url, "source": "rekrute", "scraped_at": datetime.now()
    }


def scrape_page(page_num):
    url = f"{BASE_URL}?keyword={KEYWORD}&p={page_num}"
    try:
        r = requests.get(url, headers=HEADERS, timeout=15)
        r.encoding = "utf-8"
        soup = BeautifulSoup(r.text, "lxml")
        job_list = soup.find("ul", id="post-data")
        if not job_list:
            return []
        return [parse_offer(o) for o in job_list.find_all("li", class_="post-id")]
    except Exception as e:
        print(f"   ❌ Erreur page {page_num} : {e}")
        return []


def main():
    print("=" * 60)
    print("🚀 SCRAPER REKRUTE - Mode Target")
    print(f"   Objectif : {TARGET_NEW} nouvelles offres | Max : {MAX_PAGES} pages")
    print("=" * 60)

    # Chargement unique des URLs existantes
    existing_urls = get_existing_urls("rekrute_raw")

    new_offers = []
    nb_skipped = 0
    page = 1

    while len(new_offers) < TARGET_NEW and page <= MAX_PAGES:
        print(f"\n📄 Page {page} | ✅ {len(new_offers)}/{TARGET_NEW} nouvelles | ♻️ {nb_skipped} skippées")
        offers = scrape_page(page)

        if not offers:
            print("   ⏹️  Plus d'offres disponibles")
            break

        for offer in offers:
            url = offer.get("url")
            if not url:
                continue

            if url in existing_urls:
                nb_skipped += 1
                print(f"   ♻️  Skip : {(offer.get('job_title') or '')[:55]}")
            else:
                new_offers.append(offer)
                existing_urls.add(url)  # évite doublons intra-run
                print(f"   ✅ Nouveau [{len(new_offers)}/{TARGET_NEW}] : {(offer.get('job_title') or '')[:45]}")

            if len(new_offers) >= TARGET_NEW:
                print(f"\n🎯 Objectif {TARGET_NEW} atteint !")
                break

        page += 1
        time.sleep(1)

    if not new_offers:
        print("\n⚠️  Aucune nouvelle offre trouvée.")
        return

    df = pd.DataFrame(new_offers)
    print(f"\n📊 RÉCAPITULATIF")
    print(f"   • Nouvelles offres   : {len(df)}")
    print(f"   • Offres skippées    : {nb_skipped}")
    print(f"   • Pages parcourues   : {page - 1}")
    print(f"   • Avec entreprise    : {df['company'].notna().sum()}")
    print(f"   • Avec localisation  : {df['location'].notna().sum()}")
    print(f"   • Avec secteur       : {df['sector'].notna().sum()}")
    print(f"   • Avec contrat       : {df['contract_type'].notna().sum()}")

    df.to_sql("rekrute_raw", engine, schema="bronze", if_exists="append", index=False)
    print(f"\n✅ {len(df)} nouvelles offres insérées dans bronze.rekrute_raw")
    print("=" * 60)


if __name__ == "__main__":
    main()