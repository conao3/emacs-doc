import argparse
import json
import re
from html import escape, unescape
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
ADSENSE_CLIENT = "ca-pub-6967466971667895"
ADSENSE_SLOT = "5067519337"
PRIVACY_URL = "https://s.conao3.com/ja/privacy/"
AD_FOOTER_CLASS = "emacs-doc-ad-footer"
AD_FOOTER = re.compile(rf'\n?<aside class="{AD_FOOTER_CLASS}"[^>]*>.*?</aside>', re.S)
DESCRIPTION_MIN = 100
DESCRIPTION_MAX = 130
SENTENCE_MIN = 40
KANA = re.compile(r"[\u3040-\u30ff]")
MANUAL_NAME = re.compile(
    r"\s*[（(](?:GNU Emacs|Emacs Lisp ?による|Programming in Emacs Lisp)[^（）()]*[）)]"
)
KEYWORDS = re.compile(r'<meta name="keywords" content="([^"]*)">')
LINK = re.compile(r'(?<![\w-])(href="|content="0; url=)([^"]*)(?=")')
GNU_NODE = re.compile(
    r"https://www\.gnu\.org/software/emacs/manual/html_node/(emacs|elisp|eintr)/([^/#]*\.html)(#.*)?"
)
MARKUP = re.compile(r"(<!--.*?-->|<[^>]*>)", re.S)
SYMBOL = re.compile(r"\s*(?:&mdash;|\u2014)\s*|[\u00b7\u30fb]")
JAPANESE = re.compile(r"[\u3000-\u30ff\u4e00-\u9fff\uff00-\uffef]")
WORD = re.compile(r"[A-Za-z0-9\u30a1-\u30fa\u30fc]")
CROSS_REFERENCE = re.compile(r"[（(][^（）()]*を参照[^（）()]*[）)]")
SENTENCE_END = "。！？"
CLAUSE_END = "、，"
SKIPPED_ELEMENTS = {"pre", "script", "style", "blockquote", "table"}
SKIPPED_CLASSES = {
    AD_FOOTER_CLASS,
    "mt-notice",
    "footnotes-segment",
    "region-contents",
    "region-shortcontents",
    "contents",
    "shortcontents",
}
TABLE_CLASSES = {"table", "ftable", "vtable"}
CONTAINERS = SKIPPED_ELEMENTS | {"div", "dl", "aside"}
BLOCKS = CONTAINERS | {
    "p", "ul", "ol", "dt", "dd", "li", "hr", "h1", "h2", "h3", "h4", "h5", "h6",
}


def replace_symbols(html):
    """Replace middle dots and em dashes in the text and the attributes of HTML."""
    parts = MARKUP.split(html)
    texts = "".join(parts[::2])
    offset = 0

    def replace(match, text, start):
        before = text[: start + match.start()].rstrip()[-1:]
        after = text[start + match.end() :].lstrip()[:1]
        if match[0] in "\u00b7\u30fb":
            return " " if WORD.match(before) and WORD.match(after) else "、"
        return "、" if JAPANESE.match(before) or JAPANESE.match(after) else ", "

    for index, part in enumerate(parts):
        if index % 2:
            parts[index] = SYMBOL.sub(lambda match: replace(match, part, 0), part)
        else:
            parts[index] = SYMBOL.sub(lambda match: replace(match, texts, offset), part)
            offset += len(part)
    return "".join(parts)


def clean_url(url, pages):
    """Return the URL that serves the page of the site without a redirect.

    PAGES maps each manual to its file names. The GNU copies of the manuals are
    used by the cross references between them."""
    gnu = GNU_NODE.fullmatch(url)
    if gnu and gnu[2] in pages[gnu[1]]:
        url = f"/{gnu[1]}/{gnu[2]}{gnu[3] or ''}"
    elif re.match(r"[\w+.-]+:|//", url):
        return url
    path, mark, fragment = url.partition("#")
    if path == "index.html":
        path = "./"
    elif path.endswith("/index.html"):
        path = path.removesuffix("index.html")
    else:
        path = path.removesuffix(".html")
    return path + mark + fragment


def clean_links(html, pages):
    def lines():
        for line in html.split("\n"):
            # The notice links to the original of this page.
            if line.startswith('<div class="mt-notice"'):
                yield line
            else:
                yield LINK.sub(lambda match: match[1] + clean_url(match[2], pages), line)

    return "\n".join(lines())


def page_titles(manual, title, html, is_index):
    """Return the name of the node and the page title with its English name."""
    name = MANUALS[manual]
    if title.endswith(f" | {name}"):
        return title.removesuffix(f" | {name}"), title
    keywords = KEYWORDS.search(html)
    english = " ".join(unescape(keywords[1]).split()) if keywords else ""
    if is_index:
        original = re.search(r"\(([^()]*)\)$", english)
        return name, f"{name} ({original[1]})" if original else name
    node = " ".join(MANUAL_NAME.sub("", title).split()) or title
    english = MANUAL_NAME.sub("", english).strip()
    if english and english.casefold() != node.casefold():
        node = f"{node} ({english})"
    return node, f"{node} | {name}"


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


def page_description(manual, node, body):
    return body_description(body) or (
        f"{MANUALS[manual]}の「{node}」を PLaMo 翻訳で日本語に機械翻訳したページです。"
    )


def meta(key, value, attribute="name"):
    return f'<meta {attribute}="{key}" content="{escape(value)}">'


def ad_footer():
    return (
        f'<aside class="{AD_FOOTER_CLASS}" lang="ja">\n'
        '<div class="emacs-doc-ad" style="min-height:250px;overflow:hidden;margin:2em 0 1em;'
        'padding:.75em;border:1px solid #dcdcdc;border-radius:6px;background:#fafaf5;box-sizing:border-box">\n'
        '<div class="emacs-doc-ad-label" style="font-size:.8em;color:#666;margin-bottom:.5em">広告</div>\n'
        f'<ins class="adsbygoogle" style="display:block" data-ad-client="{ADSENSE_CLIENT}" '
        f'data-ad-slot="{ADSENSE_SLOT}" data-ad-format="auto" data-full-width-responsive="true"></ins>\n'
        '<script>(window.adsbygoogle = window.adsbygoogle || []).push({});</script>\n'
        '</div>\n'
        '<nav class="emacs-doc-ad-links" aria-label="サイト情報" '
        'style="display:flex;flex-wrap:wrap;gap:1em;margin:1em 0;font-size:.9em">\n'
        '<a href="/">トップページ</a>\n'
        f'<a href="{PRIVACY_URL}" target="_blank" rel="noopener">プライバシーポリシー</a>\n'
        '</nav>\n'
        '</aside>'
    )


def manual_metadata(manual, title, node, description, canonical, noindex=False):
    manual_url = f"{HOME}{manual}/"
    crumbs = [(SITE_NAME, HOME), (MANUALS[manual], manual_url)]
    if canonical != manual_url:
        label = node
        if canonical.startswith(f"{HOME}mono/"):
            label = f"{node} (1 ページ版)"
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
    adsense = [] if noindex else [
        f'<meta name="google-adsense-account" content="{ADSENSE_CLIENT}">',
        f'<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={ADSENSE_CLIENT}" crossorigin="anonymous"></script>',
    ]
    return "\n".join([
        *([meta("robots", "noindex, follow")] if noindex else []),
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
        *adsense,
        '<script type="application/ld+json">',
        json.dumps(structured_data, ensure_ascii=False, indent=2).replace("</", r"<\/"),
        "</script>",
    ])


def inject_page(page, manual, canonical, pages):
    """Finish PAGE and return whether it is excluded from the search index."""
    html = clean_links(replace_symbols(page.read_text(encoding="utf-8")), pages)
    head, end_tag, body = html.partition("\n</head>")
    if not end_tag:
        raise ValueError(f"{page}: missing closing head tag")
    body = AD_FOOTER.sub("", body)
    head = head.split(SEO_START, 1)[0]
    parsed = ManualHead(head)
    title = " ".join("".join(parsed.title_parts).split())
    if not title:
        raise ValueError(f"{page}: missing page title")
    # The one-page manuals repeat the text of the pages for each node.
    mono = canonical.startswith(f"{HOME}mono/")
    noindex = parsed.redirect or mono
    node = title
    if not mono:
        node, title = page_titles(manual, title, head, canonical == f"{HOME}{manual}/")

    descriptions = parsed.descriptions
    description = page_description(manual, node, body)
    description_tag = meta("description", description)
    if descriptions:
        for start, end in reversed(descriptions[1:]):
            head = head[:start] + head[end:]
        start, end = descriptions[0]
        head = head[:start] + description_tag + head[end:]
    else:
        head += f"\n{description_tag}"

    title_tag = f"<title>{escape(title, quote=False)}</title>"
    head = re.sub(r"(?s)<title>.*?</title>", lambda _: title_tag, head, count=1)
    metadata = manual_metadata(manual, title, node, description, canonical, noindex)
    if not noindex:
        if "</body>" not in body:
            raise ValueError(f"{page}: missing closing body tag")
        body = body.replace("</body>", f"{ad_footer()}\n</body>", 1)
    page.write_text(
        f"{head.rstrip()}\n{SEO_START}{metadata}{end_tag}{body}", encoding="utf-8"
    )
    return noindex


def inject_site(dist):
    urls = [HOME]
    pages = {manual: {page.name for page in (dist / manual).glob("*.html")} for manual in MANUALS}
    for manual in MANUALS:
        manual_url = f"{HOME}{manual}/"
        for page in sorted((dist / manual).glob("*.html")):
            url = manual_url if page.name == "index.html" else manual_url + quote(page.stem)
            if not inject_page(page, manual, url, pages):
                urls.append(url)
        inject_page(dist / "mono" / f"{manual}.html", manual, f"{HOME}mono/{manual}", pages)

    sitemap = ET.Element("urlset", xmlns="http://www.sitemaps.org/schemas/sitemap/0.9")
    for url in sorted(urls):
        ET.SubElement(ET.SubElement(sitemap, "url"), "loc").text = url
    ET.indent(sitemap)
    with (dist / "sitemap.xml").open("wb") as output:
        ET.ElementTree(sitemap).write(output, encoding="utf-8", xml_declaration=True)
        output.write(b"\n")


def main():
    parser = argparse.ArgumentParser(description="Finish the links, titles, and metadata of the site")
    parser.add_argument("dist", type=Path)
    inject_site(parser.parse_args().dist)


if __name__ == "__main__":
    main()
