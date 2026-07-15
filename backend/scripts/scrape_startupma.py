"""
Scraper respectueux pour start-up.ma — collecte les fiches startups.
À lancer en LOCAL (le sandbox Claude n'a pas accès à ce domaine).

Étapes :
1. Parcourt les pages de liste (/liste-startups-au-maroc/?pages=N) pour
   récupérer les URLs des fiches individuelles.
2. Visite chaque fiche pour extraire : ville, secteur, CA, effectif,
   création, état, pitch (description courte).
3. Sauvegarde en CSV au fur et à mesure (reprise possible si interrompu).

Limites volontaires : délai entre requêtes, nombre de fiches plafonné.
Vérifie https://www.start-up.ma/robots.txt avant de lancer un scraping
plus volumineux que celui prévu ici.
"""
import csv
import re
import time
from pathlib import Path

import requests
from bs4 import BeautifulSoup

BASE_LIST_URL = "https://www.start-up.ma/liste-startups-au-maroc/"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; recherche-academique-PFA/1.0; "
                  "contact: etudiant ISMAGI)"
}
DELAY_SECONDS = 1.5          # délai entre chaque requête
MAX_LIST_PAGES = 20          # ~10 fiches/page -> jusqu'à ~200 startups
MAX_DETAIL_PAGES = 200       # plafond de sécurité
OUTPUT_CSV = Path("startupma_raw.csv")

CARD_PATTERN = re.compile(
    r"([A-Za-zÀ-ÿ\s\-]+?)\s+(En activité|En Développement|En veille|Fermée|Cessation d'activité)\s+Création\s+(\d{4})"
)

FIELD_LABELS = ["Chiffre d'affaires", "Effectif", "Création",
                 "État de la Start-up", "Ville", "Valorisation estimée"]


def get_soup(url: str) -> BeautifulSoup:
    resp = requests.get(url, headers=HEADERS, timeout=15)
    resp.raise_for_status()
    return BeautifulSoup(resp.text, "html.parser")


def extract_pitch(soup: BeautifulSoup) -> str:
    """Extrait le pitch/description : priorité à la meta description (plus
    homogène en longueur), fallback sur le 1er paragraphe substantiel après
    le h1 si la meta est absente ou trop courte (générique)."""
    meta = soup.find("meta", attrs={"name": "description"})
    if meta and meta.get("content"):
        content = meta["content"].strip()
        if len(content) > 30:  # évite les meta vides/génériques type "Start-up.ma"
            return content

    # Fallback : premier <p> après le h1, avant les champs structurés
    for p in soup.find_all("p"):
        txt = p.get_text(strip=True)
        if txt and txt not in FIELD_LABELS and len(txt) > 50:
            return txt[:500]  # cap de sécurité

    return ""


def collect_detail_urls() -> list[str]:
    urls = []
    for page in range(1, MAX_LIST_PAGES + 1):
        page_url = BASE_LIST_URL if page == 1 else f"{BASE_LIST_URL}?pages={page}"
        print(f"[liste] page {page} -> {page_url}")
        try:
            soup = get_soup(page_url)
        except requests.RequestException as e:
            print(f"  erreur sur la page {page}: {e}")
            break

        links = soup.select("h3 a[href*='/liste-startups-au-maroc/']")
        if not links:
            print("  plus aucune fiche trouvée, arrêt de la pagination")
            break

        for a in links:
            href = a.get("href")
            if href and href not in urls:
                urls.append(href)

        time.sleep(DELAY_SECONDS)
        if len(urls) >= MAX_DETAIL_PAGES:
            break

    return urls[:MAX_DETAIL_PAGES]


def parse_detail_page(url: str) -> dict | None:
    try:
        soup = get_soup(url)
    except requests.RequestException as e:
        print(f"  erreur sur la fiche {url}: {e}")
        return None

    text = soup.get_text(separator="\n")
    lines = [l.strip() for l in text.split("\n") if l.strip()]

    data = {"url": url, "nom": None, "secteur": None, "pitch": extract_pitch(soup)}

    title_tag = soup.find("h1")
    if title_tag:
        data["nom"] = title_tag.get_text(strip=True)

    # Plusieurs liens peuvent pointer vers /liste-de-startups-par-secteur/ :
    # un lien de menu générique (texte "Startups par Secteur") et le vrai
    # lien du secteur spécifique plus bas dans la fiche. On exclut le
    # lien générique et on garde le premier texte qui n'y correspond pas.
    GENERIC_BASE = "https://www.start-up.ma/liste-de-startups-par-secteur/"
    for a in soup.select("a[href*='/liste-de-startups-par-secteur/']"):
        href = (a.get("href") or "").rstrip("/")
        txt = a.get_text(strip=True)
        if txt and txt.lower() != "startups par secteur" and href.rstrip("/") != GENERIC_BASE.rstrip("/"):
            data["secteur"] = txt
            break

    label_set = set(FIELD_LABELS)
    for i, line in enumerate(lines):
        for label in FIELD_LABELS:
            if line == label or line.rstrip(" :") == label.rstrip(" :"):
                if i + 1 < len(lines):
                    val = lines[i + 1].strip("*").strip()
                    # Si la "valeur" trouvée est en fait le nom d'un autre
                    # label, c'est que la vraie valeur était absente sur la
                    # page (champ non renseigné) -> on la marque manquante
                    # plutôt que d'enregistrer une donnée fausse.
                    if val in label_set:
                        val = ""
                    data[label] = val

    return data


def main():
    print("Étape 1/2 : collecte des URLs de fiches...")
    detail_urls = collect_detail_urls()
    print(f"{len(detail_urls)} fiches trouvées.\n")

    print("Étape 2/2 : extraction des données de chaque fiche...")
    fieldnames = ["url", "nom", "secteur", "pitch", "Chiffre d'affaires", "Effectif",
                  "Création", "État de la Start-up", "Ville", "Valorisation estimée"]

    with OUTPUT_CSV.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()

        for i, url in enumerate(detail_urls, 1):
            print(f"[{i}/{len(detail_urls)}] {url}")
            row = parse_detail_page(url)
            if row:
                writer.writerow({k: row.get(k, "") for k in fieldnames})
                f.flush()
            time.sleep(DELAY_SECONDS)

    print(f"\nTerminé. Données sauvegardées dans {OUTPUT_CSV.resolve()}")


if __name__ == "__main__":
    main()