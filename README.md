<p align="center"><img src="docs/assets/banner.png" alt="emacs-doc: Japanese machine translation of the GNU Emacs manuals with PLaMo Translate" width="880"></p>
<p align="center"><strong>The GNU Emacs manuals in Japanese, translated with PLaMo Translate</strong></p>
<p align="center"><a href="https://github.com/conao3/emacs-doc/actions/workflows/ci.yml"><img src="https://github.com/conao3/emacs-doc/actions/workflows/ci.yml/badge.svg?branch=master" alt="CI"></a> <a href="https://github.com/conao3/emacs-doc/actions/workflows/update.yml"><img src="https://github.com/conao3/emacs-doc/actions/workflows/update.yml/badge.svg?branch=master" alt="Update"></a> <a href="https://emacs-doc.conao3.com"><img src="https://img.shields.io/badge/site-emacs--doc.conao3.com-blue" alt="Site: emacs-doc.conao3.com"></a> <a href="#license"><img src="https://img.shields.io/badge/license-GFDL--1.3%2B%20%2F%20Apache--2.0-green" alt="License: GFDL-1.3+ / Apache-2.0"></a> <a href="https://github.com/conao3/emacs-doc/stargazers"><img src="https://img.shields.io/github/stars/conao3/emacs-doc?style=flat" alt="GitHub stars"></a></p>
<p align="center"><a href="#manuals">Manuals</a> | <a href="#pipeline">Pipeline</a> | <a href="#license">License</a></p>
<h1>emacs-doc</h1>

Keeping Japanese translations of the GNU Emacs manuals aligned with upstream `master` is difficult to maintain by hand, and raw machine translation often corrupts Lisp snippets and keybindings. `emacs-doc` tracks GNU Emacs `master` (pinned in `EMACS_REVISION`), translates the three core manuals into Japanese with `plamo-tr-po` while preserving `<pre>`, `<code>`, and `<kbd>` blocks in English, and publishes the result at [emacs-doc.conao3.com](https://emacs-doc.conao3.com) with links back to the original gnu.org pages.

This is an unofficial personal project and is independent of the Free Software Foundation, GNU, and Preferred Networks.

## Manuals

Browse the published Japanese editions online at [emacs-doc.conao3.com](https://emacs-doc.conao3.com):

| Manual | Multi-page HTML | Single-page HTML |
| :--- | :--- | :--- |
| GNU Emacs Manual | [`/emacs/`](https://emacs-doc.conao3.com/emacs/) | [`/mono/emacs`](https://emacs-doc.conao3.com/mono/emacs) |
| Emacs Lisp Reference | [`/elisp/`](https://emacs-doc.conao3.com/elisp/) | [`/mono/elisp`](https://emacs-doc.conao3.com/mono/elisp) |
| Introduction to Programming in Emacs Lisp | [`/eintr/`](https://emacs-doc.conao3.com/eintr/) | [`/mono/eintr`](https://emacs-doc.conao3.com/mono/eintr) |

How technical markup is preserved during translation:

```html
<!-- Source (English) -->
<p>Type <kbd>C-x C-f</kbd> to invoke <code>find-file</code>.</p>

<!-- Output (Japanese prose, intact code and keybindings) -->
<p><kbd>C-x C-f</kbd> を入力すると <code>find-file</code> が呼び出されます。</p>
```

Every rendered page also includes a direct link to the corresponding English section on gnu.org.

## Pipeline

Enter the reproducible Nix development shell and run the `Makefile` targets:

```bash
nix develop
make fetch
make html
make pot
make translate
make site
make stats
```

| Target | Purpose |
| :--- | :--- |
| `make fetch` | Fetch the GNU Emacs source tree at the commit pinned in `EMACS_REVISION` |
| `make html` | Build the English HTML manuals from Texinfo sources |
| `make pot` | Extract translatable gettext `.pot` templates while keeping `<pre>`, `<code>`, and `<kbd>` intact |
| `make translate` | Translate `.po` catalogs into Japanese with `plamo-tr-po` |
| `make site` | Render the multi-page and `/mono/<manual>` Japanese HTML site |
| `make stats` | Report translation coverage and catalog statistics |

## License

This repository uses a dual license:

- **Manuals and Japanese translations** (`po/` and the generated site): GNU Free Documentation License, version 1.3 or any later version. See [COPYING.FDL](COPYING.FDL).
- **Build scripts and configuration**: Apache License 2.0. See [LICENSE](LICENSE).
