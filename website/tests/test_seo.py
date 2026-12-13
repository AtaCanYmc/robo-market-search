"""Offline SEO invariants for the GitHub Pages project site (stdlib only)."""

from html.parser import HTMLParser
import json
from pathlib import Path
import struct
import unittest
from urllib.parse import urljoin, urlsplit
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
# Verified through GET /repos/AtaCanYmc/robo-market-search/pages.
PUBLISHED_URL = "https://atacanymc.com.tr/robo-market-search/"


class Page(HTMLParser):
    def __init__(self, html: str):
        super().__init__(convert_charrefs=True)
        self.meta: dict[str, list[str]] = {}
        self.links: dict[str, list[str]] = {}
        self.ids: list[str] = []
        self.anchors: list[str] = []
        self.images: list[dict[str, str]] = []
        self.headings: list[int] = []
        self.title = ""
        self.lang = ""
        self.structured = ""
        self.in_title = False
        self.in_schema = False
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if "id" in attributes:
            self.ids.append(attributes["id"])
        if tag == "html":
            self.lang = attributes.get("lang", "")
        elif tag == "title":
            self.in_title = True
        elif tag == "meta":
            key = attributes.get("name") or attributes.get("property")
            if key:
                self.meta.setdefault(key, []).append(attributes.get("content", ""))
        elif tag == "link":
            self.links.setdefault(attributes.get("rel", ""), []).append(attributes.get("href", ""))
        elif tag == "a":
            self.anchors.append(attributes.get("href", ""))
        elif tag == "img":
            self.images.append(attributes)
        elif tag in {"h1", "h2", "h3", "h4", "h5", "h6"}:
            self.headings.append(int(tag[1]))
        elif tag == "script" and attributes.get("type") == "application/ld+json":
            self.in_schema = True

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False
        elif tag == "script":
            self.in_schema = False

    def handle_data(self, data):
        if self.in_title:
            self.title += data
        if self.in_schema:
            self.structured += data


class SiteSEO(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = (ROOT / "index.html").read_text(encoding="utf-8")
        cls.page = Page(cls.html)

    def test_canonical_and_social_urls_agree_with_published_project_path(self):
        self.assertEqual(self.page.links["canonical"], [PUBLISHED_URL])
        self.assertEqual(self.page.meta["og:url"], [PUBLISHED_URL])
        parsed = urlsplit(PUBLISHED_URL)
        self.assertEqual(parsed.scheme, "https")
        self.assertEqual(parsed.path, "/robo-market-search/")
        self.assertFalse(parsed.query or parsed.fragment)

    def test_single_indexable_turkish_document_and_consistent_titles(self):
        self.assertEqual(self.page.lang, "tr")
        self.assertEqual(self.page.meta["og:locale"], ["tr_TR"])
        self.assertEqual(self.page.headings.count(1), 1)
        self.assertIn("Elektronik Parça", self.page.title)
        self.assertIn("Robo Market Search", self.page.title)
        for key in ("og:title", "twitter:title"):
            self.assertEqual(self.page.meta[key], [self.page.title])
        self.assertEqual(len(self.page.meta["description"]), 1)
        self.assertTrue(self.page.meta["description"][0].strip())
        self.assertEqual(len(self.page.meta["robots"]), 1)
        self.assertNotIn("noindex", self.page.meta["robots"][0])
        self.assertNotIn("nofollow", self.page.meta["robots"][0])
        self.assertNotIn('<meta name="keywords"', self.html)

    def test_share_image_is_deployed_asset_with_truthful_dimensions(self):
        self.assertEqual(self.page.meta["twitter:card"], ["summary_large_image"])
        self.assertEqual(self.page.meta["og:image"], self.page.meta["twitter:image"])
        image_url = self.page.meta["og:image"][0]
        self.assertTrue(image_url.startswith(PUBLISHED_URL))
        relative = image_url.removeprefix(PUBLISHED_URL)
        raw = (ROOT / relative).read_bytes()
        self.assertEqual(raw[:8], b"\x89PNG\r\n\x1a\n")
        width, height = struct.unpack(">II", raw[16:24])
        self.assertEqual(int(self.page.meta["og:image:width"][0]), width)
        self.assertEqual(int(self.page.meta["og:image:height"][0]), height)
        for key in ("og:image:alt", "twitter:image:alt"):
            self.assertTrue(self.page.meta[key][0].strip())

    def test_sitemap_contains_only_canonical_pages_not_section_fragments(self):
        self.assertEqual(self.page.links["sitemap"], ["sitemap.xml"])
        sitemap = ElementTree.parse(ROOT / "sitemap.xml")
        urls = [element.text for element in sitemap.findall(".//{http://www.sitemaps.org/schemas/sitemap/0.9}loc")]
        self.assertEqual(urls, [PUBLISHED_URL])
        self.assertEqual(sitemap.findall(".//{http://www.sitemaps.org/schemas/sitemap/0.9}lastmod"), [])

    def test_schema_graph_is_connected_and_matches_visible_project_facts(self):
        graph = json.loads(self.page.structured)
        self.assertEqual(graph["@context"], "https://schema.org")
        items = {item["@id"]: item for item in graph["@graph"]}
        self.assertEqual(len(items), len(graph["@graph"]))
        page = items[PUBLISHED_URL + "#webpage"]
        site = items[page["isPartOf"]["@id"]]
        source = items[page["mainEntity"]["@id"]]
        self.assertEqual(site["@type"], "WebSite")
        self.assertEqual(page["@type"], "WebPage")
        self.assertEqual(page["name"], self.page.title)
        self.assertEqual(page["description"], self.page.meta["description"][0])
        self.assertEqual(source["@type"], "SoftwareSourceCode")
        self.assertEqual(source["programmingLanguage"], "Python")
        self.assertIn("Python 3.10+", source["runtimePlatform"])
        self.assertIn(source["codeRepository"], self.page.anchors)
        # Fictional demo prices must never be indexed as real offers or reviews.
        for item in items.values():
            self.assertNotIn(item["@type"], {"Product", "Offer", "AggregateRating", "Review", "FAQPage"})
            self.assertNotIn("offers", item)
            self.assertNotIn("aggregateRating", item)

    def test_static_content_and_assets_are_available_to_non_js_crawlers(self):
        self.assertEqual(len(self.page.ids), len(set(self.page.ids)))
        for href in self.page.anchors:
            if href.startswith("#"):
                self.assertIn(href[1:], self.page.ids)
        for image in self.page.images:
            self.assertTrue(image.get("alt"))
            self.assertGreater(int(image["width"]), 0)
            self.assertGreater(int(image["height"]), 0)
            self.assertTrue((ROOT / image["src"]).is_file())
        self.assertIn('fetchpriority="high"', self.html)
        self.assertIn("Robolink", self.html)
        self.assertIn("Motorobit", self.html)
        self.assertNotIn('src="https://cdn.tailwindcss.com', self.html)
        self.assertTrue((ROOT / ".nojekyll").is_file())
        self.assertEqual(urljoin(PUBLISHED_URL, "sitemap.xml"), PUBLISHED_URL + "sitemap.xml")

    def test_plugin_documentation_is_static_and_links_to_real_source_files(self):
        self.assertIn("plugins", self.page.ids)
        self.assertIn("#plugins", self.page.anchors)
        for relative in ("docs/plugin-development.md", "examples/store-plugin", "app/README.md"):
            self.assertTrue((ROOT.parent / relative).exists())
            self.assertTrue(any(relative in href for href in self.page.anchors))
        for term in ("BaseStore", "robo_market_search.stores", "ROBO_STORE_PLUGINS", "--store-plugin"):
            self.assertIn(term, self.html)
        self.assertIn("sandbox içinde değildir", self.html)
        self.assertIn("test verisidir", self.html)

    def test_favicons_use_project_relative_paths_and_valid_existing_brand_assets(self):
        for href in self.page.links["icon"] + self.page.links["apple-touch-icon"]:
            self.assertTrue(href.startswith("assets/"), "Avoid the personal site's root favicon")
            self.assertTrue((ROOT / href).is_file())
        ico = (ROOT / "assets/favicon.ico").read_bytes()
        self.assertEqual(ico[:4], b"\x00\x00\x01\x00")
        for name, expected in (("favicon-96x96.png", (96, 96)), ("apple-touch-icon.png", (180, 180))):
            raw = (ROOT / "assets" / name).read_bytes()
            self.assertEqual(raw[:8], b"\x89PNG\r\n\x1a\n")
            self.assertEqual(struct.unpack(">II", raw[16:24]), expected)


if __name__ == "__main__":
    unittest.main()
