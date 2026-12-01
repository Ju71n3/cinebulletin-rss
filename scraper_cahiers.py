
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
from datetime import datetime, timezone
from email.utils import format_datetime, parsedate_to_datetime
from xml.etree.ElementTree import Element, SubElement, ElementTree
import os

BASE_URL = "https://cahiersducinema.com"
START_URL = BASE_URL + "/fr-fr/cahier-critique"
OUTPUT = "docs/cahiers.xml"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; CahiersRSS/1.0)"
}

session = requests.Session()
session.headers.update(HEADERS)


def get_soup(url):
    response = session.get(url, timeout=30)
    response.raise_for_status()
    return BeautifulSoup(response.text, "html.parser")


def get_meta(soup, *names):
    for name in names:
        tag = soup.find("meta", attrs={"property": name})
        if not tag:
            tag = soup.find("meta", attrs={"name": name})
        if tag and tag.get("content"):
            return tag["content"].strip()
    return ""


def extract_article(url):
    soup = get_soup(url)

    title = get_meta(soup, "og:title", "twitter:title")

    if not title and soup.find("h1"):
        title = soup.find("h1").get_text(" ", strip=True)

    if not title and soup.title:
        title = soup.title.get_text(" ", strip=True)

    description = get_meta(
        soup, "og:description", "description",
        "twitter:description"
    )

    date_text = get_meta(
        soup, "article:published_time", "datePublished"
    )

    published = None
    if date_text:
        try:
            published = datetime.fromisoformat(
                date_text.replace("Z", "+00:00")
            )
            if published.tzinfo is None:
                published = published.replace(tzinfo=timezone.utc)
        except ValueError:
            try:
                published = parsedate_to_datetime(date_text)
            except (ValueError, TypeError):
                published = None

    return {
        "title": title,
        "description": description,
        "link": url,
        "published": published
    }


def main():
    soup = get_soup(START_URL)
    links = set()

    for a in soup.find_all("a", href=True):
        url = urljoin(BASE_URL, a["href"])
        parsed = urlparse(url)

        if (
            parsed.netloc == urlparse(BASE_URL).netloc
            and parsed.path.startswith("/fr-fr/article/")
        ):
            links.add(url.split("#")[0].split("?")[0])

    articles = []

    for url in sorted(links):
        try:
            article = extract_article(url)
            if article["title"]:
                articles.append(article)
                print("Article récupéré :", article["title"])
        except Exception as e:
            print(f"Erreur sur {url} : {e}")

    rss = Element("rss", version="2.0")
    channel = SubElement(rss, "channel")
    SubElement(channel, "title").text = (
        "Les Cahiers du cinéma – Cahier critique"
    )
    SubElement(channel, "link").text = START_URL
    SubElement(channel, "description").text = (
        "Articles de la rubrique Cahier critique"
    )
    SubElement(channel, "language").text = "fr-FR"
    SubElement(channel, "lastBuildDate").text = format_datetime(
        datetime.now(timezone.utc)
    )

    for article in articles:
        item = SubElement(channel, "item")
        SubElement(item, "title").text = article["title"]
        SubElement(item, "link").text = article["link"]
        SubElement(item, "guid", isPermaLink="true").text = article["link"]

        if article["description"]:
            SubElement(item, "description").text = article["description"]

        if article["published"]:
            SubElement(item, "pubDate").text = format_datetime(
                article["published"]
            )

    os.makedirs("docs", exist_ok=True)
    ElementTree(rss).write(
        OUTPUT, encoding="utf-8", xml_declaration=True
    )

    print(f"Flux Cahiers généré avec {len(articles)} articles")


if __name__ == "__main__":
    main()
