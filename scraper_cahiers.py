
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
from datetime import datetime, timezone
from email.utils import format_datetime
from xml.etree.ElementTree import Element, SubElement, ElementTree
import os

BASE_URL = "https://cahiersducinema.com"
START_URL = "https://cahiersducinema.com/fr-fr/cahier-critique"
OUTPUT = "docs/cahiers.xml"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; CahiersRSS/1.0)"
}

def main():
    response = requests.get(
        START_URL, headers=HEADERS, timeout=30
    )
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")

    articles = {}

    for a in soup.find_all("a", href=True):
        url = urljoin(BASE_URL, a["href"])
        path = urlparse(url).path

        if not path.startswith("/fr-fr/article/"):
            continue

        title = a.get_text(" ", strip=True)

        if not title:
            continue

        articles[url] = {
            "title": title,
            "link": url
        }

    rss = Element("rss", version="2.0")
    channel = SubElement(rss, "channel")
    SubElement(channel, "title").text = "Les Cahiers du cinéma – Cahier critique"
    SubElement(channel, "link").text = START_URL
    SubElement(channel, "description").text = "Articles du Cahier critique"
    SubElement(channel, "language").text = "fr-FR"
    SubElement(channel, "lastBuildDate").text = format_datetime(
        datetime.now(timezone.utc)
    )

    for article in articles.values():
        item = SubElement(channel, "item")
        SubElement(item, "title").text = article["title"]
        SubElement(item, "link").text = article["link"]
        SubElement(item, "guid", isPermaLink="true").text = article["link"]

    os.makedirs("docs", exist_ok=True)
    ElementTree(rss).write(
        OUTPUT, encoding="utf-8", xml_declaration=True
    )

    print(f"Flux Cahiers généré avec {len(articles)} articles")

if __name__ == "__main__":
    main()
