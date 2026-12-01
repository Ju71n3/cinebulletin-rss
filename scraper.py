
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
from datetime import datetime, timezone
from email.utils import format_datetime
from xml.etree.ElementTree import Element, SubElement, ElementTree
import os

BASE_URL = "https://cinebulletin.ch"
START_URL = "https://cinebulletin.ch/fr/article"
OUTPUT = "docs/feed.xml"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; CinebulletinRSS/1.0)"
}

def get_soup(url):
    response = requests.get(url, headers=HEADERS, timeout=30)
    response.raise_for_status()
    return BeautifulSoup(response.text, "html.parser")

def extract_articles(page_url):
    soup = get_soup(page_url)
    articles = []

    for a in soup.find_all("a", href=True):
        url = urljoin(BASE_URL, a["href"])
        path = urlparse(url).path

        if not path.startswith("/fr/article/"):
            continue

        title = a.get_text(" ", strip=True)
        if not title:
            continue

        articles.append({
            "title": title,
            "link": url,
            "description": title,
        })

    return articles

def main():
    soup = get_soup(START_URL)
    articles = extract_articles(START_URL)

    unique = {}
    for article in articles:
        unique[article["link"]] = article

    articles = list(unique.values())

    rss = Element("rss", version="2.0")
    channel = SubElement(rss, "channel")
    SubElement(channel, "title").text = "Cinébulletin – Articles"
    SubElement(channel, "link").text = START_URL
    SubElement(channel, "description").text = "Articles de Cinébulletin"
    SubElement(channel, "language").text = "fr-CH"
    SubElement(channel, "lastBuildDate").text = format_datetime(
        datetime.now(timezone.utc)
    )

    for article in articles:
        item = SubElement(channel, "item")
        SubElement(item, "title").text = article["title"]
        SubElement(item, "link").text = article["link"]
        SubElement(item, "guid", isPermaLink="true").text = article["link"]
        SubElement(item, "description").text = article["description"]

    os.makedirs("docs", exist_ok=True)
    ElementTree(rss).write(OUTPUT, encoding="utf-8", xml_declaration=True)
    print(f"RSS généré avec {len(articles)} articles")

if __name__ == "__main__":
    main()
