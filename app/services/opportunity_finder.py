
"""
AutoPilot AI — Opportunity Finder

Collects publicly available opportunities from RSS and Atom feeds.
Read-only: it does not apply for jobs, contact clients, or make payments.
"""

from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from html.parser import HTMLParser
from typing import Optional
from urllib.request import Request, urlopen
from urllib.parse import urlparse
import xml.etree.ElementTree as ET


MAX_FEED_SIZE = 2 * 1024 * 1024
REQUEST_TIMEOUT = 15


class HTMLTextExtractor(HTMLParser):
    """Converts HTML descriptions into readable plain text."""

    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_data(self, data):
        text = data.strip()
        if text:
            self.parts.append(text)

    def get_text(self):
        return " ".join(self.parts)


def clean_html(value: str) -> str:
    parser = HTMLTextExtractor()
    try:
        parser.feed(value or "")
        return parser.get_text()
    except Exception:
        return value or ""


def local_name(tag: str) -> str:
    """Removes an XML namespace from a tag name."""
    return tag.split("}")[-1].lower()


def find_child(element, *names) -> Optional[ET.Element]:
    for child in element.iter():
        if child is element:
            continue
        if local_name(child.tag) in names:
            return child
    return None


def get_text(element, *names) -> str:
    child = find_child(element, *names)
    if child is None:
        return ""

    # Atom links commonly store the URL in an href attribute.
    href = child.attrib.get("href")
    if href:
        return href.strip()

    return (child.text or "").strip()


@dataclass
class OpportunityListing:
    title: str
    url: str
    description: str
    published: str
    source_name: str
    source_url: str
    discovered_at: str

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class FeedError:
    source_name: str
    source_url: str
    error: str

    def to_dict(self) -> dict:
        return asdict(self)


class OpportunityFinder:
    """
    Reads public RSS/Atom feeds and extracts opportunity listings.

    Feed configuration example:

    [
        {
            "name": "Example opportunities",
            "url": "https://example.com/feed.xml"
        }
    ]
    """

    def __init__(self, timeout: int = REQUEST_TIMEOUT):
        self.timeout = timeout

    def _download_feed(self, url: str) -> bytes:
        parsed = urlparse(url)

        if parsed.scheme != "https" or not parsed.hostname:
            raise ValueError("Only valid HTTPS feed URLs are allowed.")

        if parsed.username or parsed.password:
            raise ValueError("Feed URLs must not contain credentials.")

        request = Request(
            url,
            headers={
                "User-Agent": "AutoPilotAI-OpportunityFinder/1.0",
                "Accept": (
                    "application/rss+xml, "
                    "application/atom+xml, "
                    "application/xml, text/xml"
                ),
            },
        )

        with urlopen(request, timeout=self.timeout) as response:
            content_length = response.headers.get("Content-Length")

            if content_length:
                if int(content_length) > MAX_FEED_SIZE:
                    raise ValueError("Feed exceeds the allowed size.")

            data = response.read(MAX_FEED_SIZE + 1)

        if len(data) > MAX_FEED_SIZE:
            raise ValueError("Feed exceeds the allowed size.")

        return data

    def _parse_feed(
        self,
        xml_data: bytes,
        source_name: str,
        source_url: str,
    ) -> list[OpportunityListing]:

        root = ET.fromstring(xml_data)

        entries = [
            element
            for element in list(root)
            if local_name(element.tag) in ("item", "entry")
        ]

        # Atom feeds commonly contain entries inside a feed element.
        if local_name(root.tag) == "feed":
            entries = [
                element
                for element in list(root)
                if local_name(element.tag) == "entry"
            ]

        discovered_at = datetime.now(
            timezone.utc
        ).isoformat()

        listings = []

        for entry in entries:
            title = get_text(entry, "title")
            url = get_text(entry, "link", "guid")

            description = get_text(
                entry,
                "description",
                "summary",
                "content",
                "encoded",
            )

            published = get_text(
                entry,
                "pubdate",
                "published",
                "updated",
                "date",
            )

            if not title or not url:
                continue

            parsed_url = urlparse(url)

            if parsed_url.scheme not in ("http", "https"):
                continue

            listings.append(
                OpportunityListing(
                    title=clean_html(title),
                    url=url,
                    description=clean_html(description),
                    published=published,
                    source_name=source_name,
                    source_url=source_url,
                    discovered_at=discovered_at,
                )
            )

        return listings

    def search_feeds(
        self,
        feeds: list[dict],
    ) -> dict:
        """
        Fetches configured feeds and returns discovered listings.

        Each feed must contain:
        - name
        - url
        """

        listings = []
        errors = []
        seen_urls = set()

        for feed in feeds:
            source_name = str(feed.get("name", "Unnamed source"))
            source_url = str(feed.get("url", "")).strip()

            if not source_url:
                errors.append(
                    FeedError(
                        source_name=source_name,
                        source_url="",
                        error="Missing feed URL.",
                    ).to_dict()
                )
                continue

            try:
                xml_data = self._download_feed(source_url)

                results = self._parse_feed(
                    xml_data=xml_data,
                    source_name=source_name,
                    source_url=source_url,
                )

                for listing in results:
                    if listing.url in seen_urls:
                        continue

                    seen_urls.add(listing.url)
                    listings.append(listing.to_dict())

            except Exception as exc:
                errors.append(
                    FeedError(
                        source_name=source_name,
                        source_url=source_url,
                        error=str(exc),
                    ).to_dict()
                )

        return {
            "success": len(errors) == 0,
            "total_found": len(listings),
            "listings": listings,
            "errors": errors,
            "checked_at": datetime.now(
                timezone.utc
            ).isoformat(),
        }
