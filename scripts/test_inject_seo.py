import importlib.util
import json
import re
import tempfile
import unittest
from html import unescape
from pathlib import Path


SPEC = importlib.util.spec_from_file_location(
    "inject_seo", Path(__file__).with_name("inject-seo.py")
)
seo = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(seo)

NOTICE = (
    '<div class="mt-notice" lang="ja" style="border:1px solid #c9c9c9">'
    "GNU Emacs 32.0.50 のマニュアルを PLaMo 翻訳で機械翻訳したものです。誤訳を含むことがあります。"
    '原文: <a href="https://www.gnu.org/software/emacs/manual/html_node/emacs/Init-File.html" lang="en">'
    "https://www.gnu.org/software/emacs/manual/html_node/emacs/Init-File.html</a></div>"
)
PAGES = {
    "emacs": {"index.html", "Init-File.html", "Easy-Customization.html"},
    "elisp": {"index.html", "Init-File.html"},
    "eintr": {"index.html"},
}
NAV = """<p class="nav-panel">
<span class="nav-button"><span class="nav-label">次へ: </span><span
class="nav-link"><a href="Authentication.html" accesskey="n"
rel="next">永続的な認証情報の保持</a></span></span>, <span class="nav-button">[<a
href="Concept-Index.html" title="索引" rel="index">索引</a>]</span></p>
<hr>"""


def page(title, description, body):
    return f"""<!DOCTYPE html>
<html lang="ja">
<!-- Created by GNU Texinfo 7.3, https://www.gnu.org/software/texinfo/ -->
<head>
<meta http-equiv="Content-Type" content="text/html; charset=utf-8">
<title>{title}</title>

<meta name="description" content="{description}">
<meta name="keywords" content="{description}">
<meta name="Generator" content="makeinfo">
<meta name="viewport" content="width=device-width,initial-scale=1">
<style type="text/css">
kbd.kbd {{font-style: oblique}}
</style>


</head>

<body lang="ja">
{NOTICE}
{body}
</body>
</html>
"""


SPLIT_BODY = f"""<div class="section-level-extent" id="Init-File">
{NAV}
<h3 class="section" id="The-Emacs-Initialization-File"><span>51.4 Emacsの初期化ファイル<a class="copiable-link"
href="#The-Emacs-Initialization-File"> &para;</a></span></h3>
<a class="index-entry-id" id="index-init-file"></a>

<p><!-- /@w -->
Emacsを起動すると、通常は<em class="dfn">初期化ファイル</em>（略して<em
class="dfn">initファイル</em>）からLispプログラムをロードしようとします。<kbd
class="kbd">M-x&nbsp;customize</kbd>（<a class="pxref"
href="Easy-Customization.html">簡単なカスタマイズインターフェース</a>を参照）で行ったカスタマイズもinitファイルに保存されます。
</p>
<div class="example">
<pre class="example-preformatted">(setq inhibit-startup-screen t)
</pre></div>
<p>Emacsの設定をすべて一つのディレクトリにまとめておくと便利な場合があります。その場合は、<samp
class="file">~/.emacs.d/init.el</samp> を使用してください。
</p>
<ul class="mini-toc">
<li><a href="Init-Syntax.html" accesskey="1">Initファイルの構文</a></li>
</ul>
</div>"""

INDEX_BODY = f"""<div class="appendix-level-extent" id="Command-Index">
{NAV}
<h2 class="appendix" id="Command-and-Function-Index"><span>付録 コマンド索引</span></h2>
<div class="printindex fn-printindex">
<table class="fn-entries-printindex" border="0">
<tr><td class="printindex-index-entry"><a href="Mark.html"><code>set-mark-command</code></a></td></tr>
</table>
</div>
</div>"""

MONO_BODY = """<div class="top-level-extent" id="Top">
<h1 class="top" id="An-Introduction"><span>Emacs Lispによるプログラミング入門</span></h1>
<p>これは、プログラマーではない方向けの<cite class="cite">Emacs Lispによるプログラミング入門</cite>です。
</p><br>
<p>Copyright &copy; 1990&ndash;2026 Free Software
Foundation, Inc.
</p><br>
<p>印刷版は<a class="uref"
href="https://shop.fsf.org/">https://shop.fsf.org/</a>にて入手可能です。
</p>
<p>ISBN 1-882114-43-4
</p>
<blockquote class="quotation">
<p>本ドキュメントは、GNU自由ドキュメントライセンスの条件に基づき、複製、頒布、および改変することが許可されています。
</p></blockquote>
<p>このマスターメニューでは、まず各章と索引が一覧表示され、次に各章内のすべてのノードが一覧表示されます。
</p>
<div class="region-contents" id="SEC_Contents">
<h2 class="contents-heading">目次</h2>
</div>
<div class="chapter-level-extent" id="List-Processing">
<p>プログラミングに馴染みのない者にとって、Lispは奇妙なプログラミング言語に見える。
</p>
</div>
</div>
<div class="footnotes-segment">
<h5 class="footnote-body-heading">脚注</h5>
<p>脚注の本文です。</p>
</div>"""


REDIRECT_HEAD = (
    '<meta name="Generator" content="makeinfo">\n\n'
    '<meta http-equiv="Refresh" content="0; url=Init-File.html#Find-Init">'
)
REDIRECT_BODY = """<p>お探しのノードは <a href="Init-File.html#Find-Init">initファイルの検索</a> にあります。</p>"""
ROBOTS = '<meta name="robots" content="noindex, follow">'


def redirect_page(title):
    return page(title, title, REDIRECT_BODY).replace(
        '<meta name="Generator" content="makeinfo">', REDIRECT_HEAD
    )


def extract(html):
    metas = {
        key: unescape(value)
        for key, value in re.findall(
            r'<meta (?:name|property)="((?:og:)?description)" content="([^"]*)">', html
        )
    }
    match = re.search(r'<script type="application/ld\+json">\n(.*?)\n</script>', html, re.S)
    data = json.loads(match.group(1).replace(r"<\/", "</"))
    metas["ld"] = data["@graph"][0]["description"]
    return metas


class InjectPageTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def inject(self, html, manual="emacs", url="https://emacs-doc.conao3.com/emacs/Init-File"):
        path = Path(self.tmp.name) / "page.html"
        path.write_text(html, encoding="utf-8")
        seo.inject_page(path, manual, url, PAGES)
        return path.read_text(encoding="utf-8")

    def description(self, html, **kwargs):
        out = self.inject(html, **kwargs)
        metas = extract(out)
        self.assertEqual(out.count('<meta name="description"'), 1)
        self.assertEqual(metas["description"], metas["og:description"])
        self.assertEqual(metas["description"], metas["ld"])
        return metas["description"]

    def test_split_page_uses_japanese_body(self):
        html = page("Initファイル (GNU Emacs マニュアル)", "Init File (GNU Emacs Manual)", SPLIT_BODY)
        description = self.description(html)
        self.assertNotIn("Init File (GNU Emacs Manual)", description)
        self.assertTrue(description.startswith("Emacsを起動すると、通常は初期化ファイル（略してinitファイル）から"))
        self.assertIn("M-x customizeで行ったカスタマイズ", description)
        for excluded in ("次へ", "索引", "setq", "/@w", "Initファイルの構文", "PLaMo", "を参照"):
            self.assertNotIn(excluded, description)
        self.assertNotRegex(description, r"\s{2,}")
        self.assertLessEqual(len(description), seo.DESCRIPTION_MAX)

    def test_menu_only_page_falls_back_to_template(self):
        html = page("コマンド索引 (GNU Emacs マニュアル)", "Command Index (GNU Emacs Manual)", INDEX_BODY)
        self.assertEqual(
            self.description(html),
            "GNU Emacs マニュアルの「コマンド索引 (Command Index)」を PLaMo 翻訳で日本語に機械翻訳したページです。",
        )

    def test_untranslated_page_falls_back_to_template(self):
        body = "<p>Emacs is the extensible, customizable, self-documenting editor.</p>"
        html = page("リスト処理（Emacs Lispによるプログラミング）", "List Processing", body)
        self.assertEqual(
            self.description(html, manual="eintr"),
            "Emacs Lisp プログラミング入門の「リスト処理 (List Processing)」を PLaMo 翻訳で日本語に機械翻訳したページです。",
        )

    def test_fallback_has_no_prohibited_symbols(self):
        html = page("コマンド索引 (GNU Emacs マニュアル)", "Command Index", INDEX_BODY)
        self.assertNotRegex(self.inject(html), "[\u00b7\u30fb\u2014]|&mdash;")

    def test_mono_page_skips_front_matter(self):
        html = page("Emacs Lispによるプログラミング", "Programming in Emacs Lisp", MONO_BODY)
        description = self.description(
            html, manual="eintr", url="https://emacs-doc.conao3.com/mono/eintr"
        )
        self.assertEqual(
            description,
            "これは、プログラマーではない方向けのEmacs Lispによるプログラミング入門です。"
            "このマスターメニューでは、まず各章と索引が一覧表示され、次に各章内のすべてのノードが一覧表示されます。",
        )

    def test_injection_is_idempotent(self):
        html = page("Initファイル (GNU Emacs マニュアル)", "Init File (GNU Emacs Manual)", SPLIT_BODY)
        once = self.inject(html)
        path = Path(self.tmp.name) / "page.html"
        seo.inject_page(path, "emacs", "https://emacs-doc.conao3.com/emacs/Init-File", PAGES)
        self.assertEqual(path.read_text(encoding="utf-8"), once)
        self.assertEqual(once.count(seo.SEO_START), 1)
        self.assertEqual(once.count('class="emacs-doc-ad-footer"'), 1)

    def test_indexable_chapter_has_adsense_and_footer_links(self):
        html = page("Initファイル (GNU Emacs マニュアル)", "Init File (GNU Emacs Manual)", SPLIT_BODY)
        out = self.inject(html)
        self.assertIn(
            '<meta name="google-adsense-account" content="ca-pub-6967466971667895">', out
        )
        self.assertIn(
            '<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-6967466971667895" crossorigin="anonymous"></script>',
            out,
        )
        self.assertIn('<aside class="emacs-doc-ad-footer" lang="ja">', out)
        self.assertIn(
            '<ins class="adsbygoogle" style="display:block" data-ad-client="ca-pub-6967466971667895" '
            'data-ad-slot="5067519337" data-ad-format="auto" data-full-width-responsive="true"></ins>',
            out,
        )
        self.assertIn('>広告</div>', out)
        self.assertIn('<a href="/">トップページ</a>', out)
        self.assertIn(
            '<a href="https://s.conao3.com/ja/privacy/" target="_blank" rel="noopener">プライバシーポリシー</a>',
            out,
        )
        self.assertIn("emacs-doc-ad-footer", seo.SKIPPED_CLASSES)

    def test_ad_footer_does_not_change_description(self):
        html = page("Initファイル (GNU Emacs マニュアル)", "Init File (GNU Emacs Manual)", SPLIT_BODY)
        once = self.inject(html)
        once_description = extract(once)["description"]
        self.assertNotIn("広告", once_description)
        self.assertNotIn("プライバシーポリシー", once_description)
        path = Path(self.tmp.name) / "page.html"
        seo.inject_page(path, "emacs", "https://emacs-doc.conao3.com/emacs/Init-File", PAGES)
        twice = path.read_text(encoding="utf-8")
        self.assertEqual(twice, once)
        self.assertEqual(twice.count('class="emacs-doc-ad-footer"'), 1)
        self.assertEqual(extract(twice)["description"], once_description)

    def test_mono_page_has_no_adsense(self):
        html = page("Emacs Lispによるプログラミング", "Programming in Emacs Lisp", MONO_BODY)
        out = self.inject(html, manual="eintr", url="https://emacs-doc.conao3.com/mono/eintr")
        self.assertNotIn("google-adsense-account", out)
        self.assertNotIn("adsbygoogle", out)
        self.assertNotIn("emacs-doc-ad-footer", out)
        self.assertIn(ROBOTS, out)

    def test_description_is_escaped(self):
        body = '<p>エレクトリック文字は、&lt;、&gt;、&amp;、&quot;、&lt;/script&gt; です。</p>'
        out = self.inject(page("Electric C (GNU Emacs マニュアル)", "Electric C", body))
        self.assertIn(
            '<meta name="description" content="エレクトリック文字は、&lt;、&gt;、&amp;、&quot;、&lt;/script&gt; です。">',
            out,
        )
        self.assertNotIn("</script> です", out)
        self.assertEqual(extract(out)["ld"], "エレクトリック文字は、<、>、&、\"、</script> です。")

    def test_long_text_is_cut_at_sentence_end(self):
        sentence = "これは説明のための十分に長い日本語の文で、検索結果に表示される要約の長さを確かめるためのものです。"
        description = self.description(page("長文 (GNU Emacs マニュアル)", "Long", f"<p>{sentence * 4}</p>"))
        self.assertLessEqual(len(description), seo.DESCRIPTION_MAX)
        self.assertTrue(description.endswith("。"))
        self.assertGreaterEqual(len(description), seo.SENTENCE_MIN)

    def test_text_without_sentence_end_is_cut_at_clause(self):
        clause = "これは句点を含まない長い日本語の節です、"
        description = self.description(page("長文 (GNU Emacs マニュアル)", "Long", f"<p>{clause * 10}</p>"))
        self.assertLessEqual(len(description), seo.DESCRIPTION_MAX)
        self.assertTrue(description.endswith("です…"))

    def test_footnote_markers_are_dropped(self):
        body = (
            '<p>これをポイントと呼びます<a class="footnote" id="DOCF2" href="#FOOT2"><sup>2</sup></a>。</p>'
            '<div class="footnotes-segment"><p><a class="footnote-body-heading" href="#DOCF2">(2)</a></p></div>'
        )
        self.assertEqual(
            self.description(page("ポイント (GNU Emacs マニュアル)", "Point", body)),
            "これをポイントと呼びます。",
        )

    def test_table_entries_are_used_only_without_prose(self):
        table = '<dl class="table"><dt><kbd>M-l</kbd></dt><dd><p>最後の単語を小文字に変換してください。</p></dd></dl>'
        prose = "<p>非常によくある間違いに、単語の大文字と小文字を打ち間違えることがあります。</p>"
        self.assertEqual(
            self.description(page("大文字 (GNU Emacs マニュアル)", "Case", table + prose)),
            "非常によくある間違いに、単語の大文字と小文字を打ち間違えることがあります。",
        )
        self.assertEqual(
            self.description(page("大文字 (GNU Emacs マニュアル)", "Case", table)),
            "最後の単語を小文字に変換してください。",
        )


class RedirectPageTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "page.html"

    def inject(self, html, url="https://emacs-doc.conao3.com/emacs/Find-Init"):
        self.path.write_text(html, encoding="utf-8")
        redirect = seo.inject_page(self.path, "emacs", url, PAGES)
        return redirect, self.path.read_text(encoding="utf-8")

    def test_redirect_page_is_detected_and_noindexed(self):
        redirect, out = self.inject(redirect_page("initファイルの検索 (GNU Emacs マニュアル)"))
        self.assertTrue(redirect)
        self.assertEqual(out.count(ROBOTS), 1)
        head = out.partition("</head>")[0]
        self.assertIn(ROBOTS, head.partition(seo.SEO_START)[2])
        self.assertIn('<link rel="canonical" href="https://emacs-doc.conao3.com/emacs/Find-Init">', out)
        self.assertIn('<meta http-equiv="Refresh" content="0; url=Init-File#Find-Init">', out)
        self.assertNotIn("google-adsense-account", out)
        self.assertNotIn("adsbygoogle", out)
        self.assertNotIn("emacs-doc-ad-footer", out)

    def test_redirect_injection_is_idempotent(self):
        _, once = self.inject(redirect_page("initファイルの検索 (GNU Emacs マニュアル)"))
        self.assertTrue(seo.inject_page(self.path, "emacs", "https://emacs-doc.conao3.com/emacs/Find-Init", PAGES))
        twice = self.path.read_text(encoding="utf-8")
        self.assertEqual(twice, once)
        self.assertEqual(twice.count(ROBOTS), 1)

    def test_content_page_is_not_noindexed(self):
        html = page("Initファイル (GNU Emacs マニュアル)", "Init File (GNU Emacs Manual)", SPLIT_BODY)
        redirect, out = self.inject(html, url="https://emacs-doc.conao3.com/emacs/Init-File")
        self.assertFalse(redirect)
        self.assertNotIn('name="robots"', out)

    def test_redirect_text_without_refresh_is_not_a_redirect(self):
        redirect, out = self.inject(page("検索 (GNU Emacs マニュアル)", "Find", REDIRECT_BODY))
        self.assertFalse(redirect)
        self.assertNotIn('name="robots"', out)


class CleanUrlTest(unittest.TestCase):
    def test_urls(self):
        gnu = "https://www.gnu.org/software/emacs/manual/html_node/"
        for url, expected in {
            "Mark.html": "Mark",
            "Mark.html#Mark-1": "Mark#Mark-1",
            "insert_002dbuffer.html": "insert_002dbuffer",
            "index.html": "./",
            "index.html#Top": "./#Top",
            "#Point": "#Point",
            "/": "/",
            "cons-1.png": "cons-1.png",
            f"{gnu}elisp/Init-File.html#Init-File": "/elisp/Init-File#Init-File",
            f"{gnu}emacs/index.html#Top": "/emacs/#Top",
            f"{gnu}elisp/Removed.html": f"{gnu}elisp/Removed.html",
            f"{gnu}org/index.html#Top": f"{gnu}org/index.html#Top",
            "https://www.gnu.org/doc/doc.html": "https://www.gnu.org/doc/doc.html",
            "mailto:a@example.com": "mailto:a@example.com",
        }.items():
            with self.subTest(url):
                self.assertEqual(seo.clean_url(url, PAGES), expected)
                self.assertEqual(seo.clean_url(expected, PAGES), expected)

    def test_only_the_notice_keeps_the_gnu_link(self):
        original = "https://www.gnu.org/software/emacs/manual/html_node/emacs/Init-File.html"
        html = f'{NOTICE}\n<p><a\nhref="{original}">Init</a></p>'
        out = seo.clean_links(html, PAGES)
        self.assertEqual(out.count(f'href="{original}"'), 1)
        self.assertIn('href="/emacs/Init-File"', out)

    def test_text_that_looks_like_a_link_is_kept(self):
        html = "<pre>href=&quot;a.html&quot; index.html</pre>"
        self.assertEqual(seo.clean_links(html, PAGES), html)


class SymbolTest(unittest.TestCase):
    def test_replacements(self):
        for html, expected in {
            "マーク・リング": "マーク リング",
            "S・T・ウー": "S T ウー",
            "<b>ジョン</b>・<i>マッカーシー</i>": "<b>ジョン</b> <i>マッカーシー</i>",
            "大文字・小文字": "大文字、小文字",
            "コマンド・関数索引": "コマンド、関数索引",
            '<a title="作成・削除">': '<a title="作成、削除">',
            "空行&mdash;空である行": "空行、空である行",
            "a list &mdash; or nil": "a list, or nil",
            "<code>%</code>\u2014これは": "<code>%</code>、これは",
        }.items():
            with self.subTest(html):
                self.assertEqual(seo.replace_symbols(html), expected)


class TitleTest(unittest.TestCase):
    def title(self, title, english, manual="emacs", is_index=False):
        head = f'<meta name="keywords" content="{english}">'
        node, full = seo.page_titles(manual, title, head, is_index)
        self.assertEqual(seo.page_titles(manual, full, head, is_index), (node, full))
        return full

    def test_titles(self):
        self.assertEqual(
            self.title("Initファイル (GNU Emacs マニュアル)", "Init File (GNU Emacs Manual)"),
            "Initファイル (Init File) | GNU Emacs マニュアル",
        )
        self.assertEqual(
            self.title("GUD (GNU Emacs Manual) のコマンド", "Commands of GUD (GNU Emacs Manual)"),
            "GUD のコマンド (Commands of GUD) | GNU Emacs マニュアル",
        )
        self.assertEqual(
            self.title("defun (Programming in Emacs Lisp)", "defun (Programming in Emacs Lisp)", "eintr"),
            "defun | Emacs Lisp プログラミング入門",
        )
        self.assertEqual(
            self.title("トップ (GNU Emacs マニュアル)", "Top (GNU Emacs Manual)", is_index=True),
            "GNU Emacs マニュアル (GNU Emacs Manual)",
        )


class InjectSiteTest(unittest.TestCase):
    def test_sitemap_excludes_redirect_and_one_page_manuals(self):
        with tempfile.TemporaryDirectory() as tmp:
            dist = Path(tmp)
            (dist / "mono").mkdir()
            for manual in seo.MANUALS:
                (dist / manual).mkdir()
                (dist / manual / "index.html").write_text(
                    page("トップ (GNU Emacs マニュアル)", "Top", SPLIT_BODY), encoding="utf-8"
                )
                (dist / "mono" / f"{manual}.html").write_text(
                    page("全体 (GNU Emacs マニュアル)", "Mono", SPLIT_BODY), encoding="utf-8"
                )
            (dist / "emacs" / "Init-File.html").write_text(
                page("Initファイル (GNU Emacs マニュアル)", "Init File", SPLIT_BODY), encoding="utf-8"
            )
            (dist / "emacs" / "Find-Init.html").write_text(
                redirect_page("initファイルの検索 (GNU Emacs マニュアル)"), encoding="utf-8"
            )

            for _ in range(2):
                seo.inject_site(dist)
                ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
                locs = [
                    loc.text
                    for loc in seo.ET.parse(dist / "sitemap.xml").getroot().iterfind("s:url/s:loc", ns)
                ]
                self.assertIn(f"{seo.HOME}emacs/Init-File", locs)
                self.assertNotIn(f"{seo.HOME}emacs/Find-Init", locs)
                self.assertEqual(len(locs), 1 + len(seo.MANUALS) + 1)
                self.assertFalse([loc for loc in locs if "/mono/" in loc])
                for manual in seo.MANUALS:
                    mono = (dist / "mono" / f"{manual}.html").read_text(encoding="utf-8")
                    self.assertEqual(mono.count(ROBOTS), 1)
                redirect = (dist / "emacs" / "Find-Init.html").read_text(encoding="utf-8")
                self.assertEqual(redirect.count(ROBOTS), 1)
                content = (dist / "emacs" / "Init-File.html").read_text(encoding="utf-8")
                self.assertNotIn('name="robots"', content)
                self.assertEqual(content.count("google-adsense-account"), 1)
                self.assertEqual(content.count('class="emacs-doc-ad-footer"'), 1)
                self.assertEqual(redirect.count("google-adsense-account"), 0)
                self.assertEqual(redirect.count("adsbygoogle"), 0)
                for manual in seo.MANUALS:
                    mono = (dist / "mono" / f"{manual}.html").read_text(encoding="utf-8")
                    self.assertEqual(mono.count("google-adsense-account"), 0)
                    self.assertEqual(mono.count("adsbygoogle"), 0)


class StaticSiteTest(unittest.TestCase):
    def test_ads_txt_and_headers(self):
        site = Path(__file__).resolve().parent.parent / "site"
        self.assertEqual(
            (site / "ads.txt").read_text(encoding="utf-8"),
            "google.com, pub-6967466971667895, DIRECT, f08c47fec0942fa0\n",
        )
        self.assertIn(
            "/ads.txt\n  Content-Type: text/plain; charset=utf-8",
            (site / "_headers").read_text(encoding="utf-8"),
        )

    def test_index_has_adsense_and_privacy_link(self):
        index = (Path(__file__).resolve().parent.parent / "site" / "index.html").read_text(
            encoding="utf-8"
        )
        self.assertIn('<meta name="google-adsense-account" content="ca-pub-6967466971667895">', index)
        self.assertIn(
            'https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-6967466971667895',
            index,
        )
        self.assertIn('data-ad-slot="5067519337"', index)
        self.assertIn('>広告</div>', index)
        self.assertIn(
            '<a class="source" href="https://s.conao3.com/ja/privacy/" target="_blank" rel="noopener">プライバシーポリシー</a>',
            index,
        )

    def test_404_has_no_adsense(self):
        not_found = (Path(__file__).resolve().parent.parent / "site" / "404.html").read_text(
            encoding="utf-8"
        )
        self.assertNotIn("google-adsense-account", not_found)
        self.assertNotIn("adsbygoogle", not_found)


if __name__ == "__main__":
    unittest.main()
