import argparse
import json
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote
from xml.etree import ElementTree as ET


HOME = "https://emacs-doc.conao3.com/"
SITE_NAME = "GNU Emacs マニュアル (機械翻訳)"
MANUALS = {
    "emacs": "GNU Emacs マニュアル",
    "elisp": "GNU Emacs Lisp リファレンスマニュアル",
    "eintr": "Emacs Lisp プログラミング入門",
}
SEO_START = "<!-- Manual SEO -->\n"


class ManualHead(HTMLParser):
    def __init__(self, head):
        super().__init__()
        self.in_title = False
        self.title_parts = []
        self.descriptions = []
        self.line_offsets = [0]
        for line in head.split("\n"):
            self.line_offsets.append(self.line_offsets[-1] + len(line) + 1)
        self.feed(head)
        self.close()

    def handle_starttag(self, tag, attrs):
        if tag == "title":
            self.in_title = True
        if tag == "meta":
            attrs = dict(attrs)
            if (attrs.get("name") or "").lower() == "description":
                line, column = self.getpos()
                start = self.line_offsets[line - 1] + column
                end = start + len(self.get_starttag_text())
                self.descriptions.append((start, end, attrs.get("content") or ""))

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False

    def handle_data(self, data):
        if self.in_title:
            self.title_parts.append(data)


def meta(key, value, attribute="name"):
    return f'<meta {attribute}="{key}" content="{escape(value)}">'


def manual_metadata(manual, title, description, canonical):
    manual_url = f"{HOME}{manual}/"
    crumbs = [(SITE_NAME, HOME), (MANUALS[manual], manual_url)]
    if canonical != manual_url:
        label = title
        if canonical.startswith(f"{HOME}mono/"):
            label = f"{title} (1 ページ版)"
        crumbs.append((label, canonical))
    structured_data = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "TechArticle",
                "headline": title,
                "description": description,
                "url": canonical,
                "image": f"{HOME}og/{manual}.png",
                "inLanguage": "ja",
                "isPartOf": {"@id": f"{HOME}#website"},
            },
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {
                        "@type": "ListItem",
                        "position": position,
                        "name": name,
                        "item": url,
                    }
                    for position, (name, url) in enumerate(crumbs, 1)
                ],
            },
        ],
    }
    og = {
        "title": title,
        "type": "article",
        "url": canonical,
        "image": f"{HOME}og/{manual}.png",
        "image:width": "1200",
        "image:height": "630",
        "image:alt": title,
        "site_name": SITE_NAME,
        "locale": "ja_JP",
        "description": description,
    }
    return "\n".join([
        meta("author", "conao3"),
        meta("theme-color", "#ffffff"),
        '<link rel="icon" href="/favicon.svg" type="image/svg+xml">',
        '<link rel="icon" href="/favicon.ico" sizes="32x32">',
        '<link rel="apple-touch-icon" href="/apple-touch-icon.png">',
        f'<link rel="canonical" href="{escape(canonical)}">',
        *(meta(f"og:{key}", value, "property") for key, value in og.items()),
        meta("twitter:card", "summary_large_image"),
        meta("twitter:site", "@conao_3"),
        meta("twitter:creator", "@conao_3"),
        '<script type="application/ld+json">',
        json.dumps(structured_data, ensure_ascii=False, indent=2).replace("</", r"<\/"),
        "</script>",
    ])


def inject_page(page, manual, canonical):
    head, end_tag, body = page.read_text(encoding="utf-8").partition("\n</head>")
    if not end_tag:
        raise ValueError(f"{page}: missing closing head tag")
    head = head.split(SEO_START, 1)[0]
    parsed = ManualHead(head)
    title = " ".join("".join(parsed.title_parts).split())
    if not title:
        raise ValueError(f"{page}: missing page title")

    descriptions = parsed.descriptions
    description = next(
        (" ".join(value.split()) for _, _, value in descriptions if value.strip()),
        f"{MANUALS[manual]}の「{title}」を PLaMo 翻訳で日本語に機械翻訳したページです。",
    )
    description_tag = meta("description", description)
    if descriptions:
        for start, end, _ in reversed(descriptions[1:]):
            head = head[:start] + head[end:]
        start, end, _ = descriptions[0]
        head = head[:start] + description_tag + head[end:]
    else:
        head += f"\n{description_tag}"

    metadata = manual_metadata(manual, title, description, canonical)
    page.write_text(
        f"{head.rstrip()}\n{SEO_START}{metadata}{end_tag}{body}", encoding="utf-8"
    )


def main():
    parser = argparse.ArgumentParser(description="Add SEO metadata to translated manuals")
    parser.add_argument("dist", type=Path)
    dist = parser.parse_args().dist

    urls = [HOME]
    for manual in MANUALS:
        manual_url = f"{HOME}{manual}/"
        for page in sorted((dist / manual).glob("*.html")):
            url = manual_url if page.name == "index.html" else manual_url + quote(page.stem)
            inject_page(page, manual, url)
            urls.append(url)
        url = f"{HOME}mono/{manual}"
        inject_page(dist / "mono" / f"{manual}.html", manual, url)
        urls.append(url)

    sitemap = ET.Element("urlset", xmlns="http://www.sitemaps.org/schemas/sitemap/0.9")
    for url in sorted(urls):
        ET.SubElement(ET.SubElement(sitemap, "url"), "loc").text = url
    ET.indent(sitemap)
    with (dist / "sitemap.xml").open("wb") as output:
        ET.ElementTree(sitemap).write(output, encoding="utf-8", xml_declaration=True)
        output.write(b"\n")


if __name__ == "__main__":
    main()
