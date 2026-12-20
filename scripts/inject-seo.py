import argparse
import json
import re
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
DESCRIPTION_MIN = 100
DESCRIPTION_MAX = 130
SENTENCE_MIN = 40
KANA = re.compile(r"[\u3040-\u30ff]")
MANUAL_SUFFIX = re.compile(r"\s*[（(][^（）()]*[）)]$")
CROSS_REFERENCE = re.compile(r"[（(][^（）()]*を参照[^（）()]*[）)]")
SENTENCE_END = "。！？"
CLAUSE_END = "、，"
SKIPPED_ELEMENTS = {"pre", "script", "style", "blockquote", "table"}
SKIPPED_CLASSES = {
    "mt-notice",
    "footnotes-segment",
    "region-contents",
    "region-shortcontents",
    "contents",
    "shortcontents",
}
TABLE_CLASSES = {"table", "ftable", "vtable"}
CONTAINERS = SKIPPED_ELEMENTS | {"div", "dl"}
BLOCKS = CONTAINERS | {
    "p", "ul", "ol", "dt", "dd", "li", "hr", "h1", "h2", "h3", "h4", "h5", "h6",
}


class ManualHead(HTMLParser):
    def __init__(self, head):
        super().__init__()
        self.in_title = False
        self.title_parts = []
        self.descriptions = []
        self.redirect = False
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
            if (attrs.get("http-equiv") or "").lower() == "refresh":
                self.redirect = True
            if (attrs.get("name") or "").lower() == "description":
                line, column = self.getpos()
                start = self.line_offsets[line - 1] + column
                end = start + len(self.get_starttag_text())
                self.descriptions.append((start, end))

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False

    def handle_data(self, data):
        if self.in_title:
            self.title_parts.append(data)


class ManualBody(HTMLParser):
    def __init__(self, body):
        super().__init__()
        self.stack = []
        self.paragraph = None
        self.paragraphs = []
        self.superscript = 0
        self.feed(body)
        self.close()
        self.end_paragraph()

    def skipping(self):
        return any(skip for _, skip, _ in self.stack)

    def in_table(self):
        return any(table for _, _, table in self.stack)

    def end_paragraph(self):
        if self.paragraph is not None:
            text = " ".join("".join(self.paragraph).split())
            self.paragraphs.append((text, self.in_table()))
            self.paragraph = None

    def handle_starttag(self, tag, attrs):
        if tag in BLOCKS:
            self.end_paragraph()
        if tag in CONTAINERS:
            classes = set((dict(attrs).get("class") or "").split())
            skip = tag in SKIPPED_ELEMENTS or bool(classes & SKIPPED_CLASSES)
            table = tag == "dl" and bool(classes & TABLE_CLASSES)
            self.stack.append((tag, skip, table))
        elif tag == "p" and not dict(attrs).get("class") and not self.skipping():
            self.paragraph = []
        elif tag == "sup":
            self.superscript += 1

    def handle_endtag(self, tag):
        if tag in BLOCKS:
            self.end_paragraph()
        if tag in CONTAINERS:
            for index in range(len(self.stack) - 1, -1, -1):
                if self.stack[index][0] == tag:
                    del self.stack[index:]
                    break
        elif tag == "sup":
            self.superscript = max(self.superscript - 1, 0)

    def handle_data(self, data):
        if self.paragraph is not None and not self.superscript:
            self.paragraph.append(data)


def summary_paragraph(text):
    text = " ".join(CROSS_REFERENCE.sub("", text).split())
    if not KANA.search(text) or "Copyright" in text or "://" in text:
        return None
    return text


def truncate(text):
    if len(text) <= DESCRIPTION_MAX:
        return text
    head = text[:DESCRIPTION_MAX]
    cut = max(head.rfind(mark) for mark in SENTENCE_END)
    if cut + 1 >= SENTENCE_MIN:
        return head[: cut + 1]
    head = text[: DESCRIPTION_MAX - 1]
    cut = max(head.rfind(mark) for mark in CLAUSE_END + " ")
    if cut >= DESCRIPTION_MAX // 2:
        head = head[:cut]
    return head.rstrip(CLAUSE_END + " ") + "…"


def summarize(paragraphs):
    summary = ""
    for paragraph in paragraphs:
        text = summary_paragraph(paragraph)
        if not text:
            continue
        if summary and summary[-1] not in SENTENCE_END:
            summary += " "
        summary += text
        if len(summary) >= DESCRIPTION_MIN:
            break
    return truncate(summary) if summary else None


def body_description(body):
    paragraphs = ManualBody(body).paragraphs
    return summarize(text for text, in_table in paragraphs if not in_table) or summarize(
        text for text, _ in paragraphs
    )


def page_description(manual, title, body):
    node = MANUAL_SUFFIX.sub("", title) or title
    return body_description(body) or (
        f"{MANUALS[manual]}の「{node}」を PLaMo 翻訳で日本語に機械翻訳したページです。"
    )


def meta(key, value, attribute="name"):
    return f'<meta {attribute}="{key}" content="{escape(value)}">'


def manual_metadata(manual, title, description, canonical, redirect=False):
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
        *([meta("robots", "noindex, follow")] if redirect else []),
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
    """Add SEO metadata to PAGE and return whether it is a makeinfo redirect page."""
    head, end_tag, body = page.read_text(encoding="utf-8").partition("\n</head>")
    if not end_tag:
        raise ValueError(f"{page}: missing closing head tag")
    head = head.split(SEO_START, 1)[0]
    parsed = ManualHead(head)
    title = " ".join("".join(parsed.title_parts).split())
    if not title:
        raise ValueError(f"{page}: missing page title")

    descriptions = parsed.descriptions
    description = page_description(manual, title, body)
    description_tag = meta("description", description)
    if descriptions:
        for start, end in reversed(descriptions[1:]):
            head = head[:start] + head[end:]
        start, end = descriptions[0]
        head = head[:start] + description_tag + head[end:]
    else:
        head += f"\n{description_tag}"

    metadata = manual_metadata(manual, title, description, canonical, parsed.redirect)
    page.write_text(
        f"{head.rstrip()}\n{SEO_START}{metadata}{end_tag}{body}", encoding="utf-8"
    )
    return parsed.redirect


def inject_site(dist):
    urls = [HOME]
    for manual in MANUALS:
        manual_url = f"{HOME}{manual}/"
        for page in sorted((dist / manual).glob("*.html")):
            url = manual_url if page.name == "index.html" else manual_url + quote(page.stem)
            if not inject_page(page, manual, url):
                urls.append(url)
        url = f"{HOME}mono/{manual}"
        if not inject_page(dist / "mono" / f"{manual}.html", manual, url):
            urls.append(url)

    sitemap = ET.Element("urlset", xmlns="http://www.sitemaps.org/schemas/sitemap/0.9")
    for url in sorted(urls):
        ET.SubElement(ET.SubElement(sitemap, "url"), "loc").text = url
    ET.indent(sitemap)
    with (dist / "sitemap.xml").open("wb") as output:
        ET.ElementTree(sitemap).write(output, encoding="utf-8", xml_declaration=True)
        output.write(b"\n")


def main():
    parser = argparse.ArgumentParser(description="Add SEO metadata to translated manuals")
    parser.add_argument("dist", type=Path)
    inject_site(parser.parse_args().dist)


if __name__ == "__main__":
    main()
