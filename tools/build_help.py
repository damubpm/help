#!/usr/bin/env python3
"""Сборка страниц help из markdown навыка и общего поискового индекса.

Использование:
    pip install markdown
    python3 tools/build_help.py --skills ../skills/references        # собрать страницы и индекс
    python3 tools/build_help.py --skills ../skills/references --check # только проверить, что HTML не отстал от md

Страницы и группы перечислены в tools/pages.json. Индекс search-index.js
строится по всем *.html в корне help, поэтому поиск в шапке собранных
страниц ищет по всему сайту.
"""
import argparse
import html
import json
import os
import re
import sys

import markdown
from markdown.extensions.toc import slugify_unicode

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = os.path.join(ROOT, "tools")
SKIP_INDEX = {"google9efe591e4af83417.html", "index.html", "damubpm_mobile_restapi_guide.html"}


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def write(path, text):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


ALIASES = {
    "lua_api_quotes.md": "lua_api.html",
    "lua_modules_api.md": "lua_modules_api.html",
    "damubpm_grants_guide.md": "damubpm_grants.html",
    "damubpm_pkg_yaml.md": "pkg-yaml.html",
    "damubpm_environment_variables.md": "damu_environment_variables.html",
    "damubpm_gost_kz_guide.md": "gost-kz.html",
    "lua_pkg_tigerbeetle.md": "lua_pkg_tigerbeetle.html",
}


def link_md_mentions(body, md_to_page):
    """`name.md` в тексте превращается в ссылку на HTML-страницу help, если она есть."""
    def repl(m):
        name = m.group(1)
        target = md_to_page.get(name) or ALIASES.get(name) or name[:-3] + ".html"
        if not os.path.exists(os.path.join(ROOT, target)) and target not in md_to_page.values():
            return m.group(0)
        return '<a href="%s"><code>%s</code></a>' % (target, name)
    return re.sub(r"(?<!\">)<code>([A-Za-z0-9_.-]+\.md)</code>", repl, body)


def md_to_html(text, md_to_page):
    text = re.sub(r"\]\(([A-Za-z0-9_.-]+)\.md(#[^)]*)?\)",
                  lambda m: "](" + md_to_page.get(m.group(1) + ".md", m.group(1) + ".md") + (m.group(2) or "") + ")",
                  text)
    conv = markdown.Markdown(
        extensions=["tables", "fenced_code", "sane_lists", "toc"],
        extension_configs={"toc": {"slugify": slugify_unicode, "toc_depth": "2-2"}},
    )
    body = link_md_mentions(conv.convert(text), md_to_page)
    return body, conv.toc_tokens


def flat_toc(tokens):
    out = []
    for t in tokens:
        out.append((t["id"], html.unescape(re.sub("<[^>]+>", "", t["name"]))))
        out.extend(flat_toc(t.get("children", [])))
    return out


def page_html(page, body, toc, groups, pages_by_html, style, script):
    title_m = re.search(r"<h1[^>]*>(.*?)</h1>", body, re.S)
    title = html.unescape(re.sub("<[^>]+>", "", title_m.group(1))).strip() if title_m else page["short"]
    group = groups.get(page.get("group") or "")
    brand = group["title"] if group else "DamuBPM: документация"
    nav = ""
    if group:
        nav = "".join(
            '<a href="%s"%s>%s</a>' % (h, " class=on" if h == page["html"] else "",
                                         html.escape(pages_by_html[h]["short"]))
            for h in group["pages"])
    toc_html = "".join('<a href="#%s">%s</a>' % (i, html.escape(n)) for i, n in toc)
    return (
        '<!doctype html><html lang="ru"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        "<title>%s</title>%s</head>" % (html.escape(title), style)
        + '<body><header class="top"><a class="home" href="index.html"><i>D</i>%s</a><nav>%s</nav>'
        % (html.escape(brand), nav)
        + '<div class="search"><input id="q" type="search" placeholder="Поиск по всем разделам ( / )" autocomplete="off">'
        '<div class="results" id="res"></div></div></header>'
        + '<div class="wrap"><aside class="toc"><b>Содержание</b>%s</aside><article>'
        '<div class="pagehits" id="pagehits"></div>%s</article></div>%s</body></html>\n'
        % (toc_html, body, script)
    )


def text_of(fragment):
    fragment = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", fragment, flags=re.S)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", fragment))).strip()


def build_index(labels):
    entries = []
    for name in sorted(os.listdir(ROOT)):
        if not name.endswith(".html") or name in SKIP_INDEX:
            continue
        s = read(os.path.join(ROOT, name))
        s = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", s, flags=re.S)
        title_m = re.search(r"<title>(.*?)</title>", s, re.S)
        doc = labels.get(name) or (html.unescape(title_m.group(1)).strip() if title_m else name)
        body = s[s.find("<body"):] if "<body" in s else s
        marks = []
        for m in re.finditer(r'<(h[1-3])\b[^>]*\bid="([^"]+)"[^>]*>(.*?)</\1>', body, re.S):
            marks.append((m.start(), m.end(), m.group(2), text_of(m.group(3))))
        for m in re.finditer(r'<article\b(?:[^>"\']|"[^"]*"|\'[^\']*\')*?\bid="([^"]+)"(?:[^>"\']|"[^"]*"|\'[^\']*\')*>', body):
            h = re.search(r"<h[2-4][^>]*>(.*?)</h[2-4]>", body[m.end():m.end() + 3000], re.S)
            marks.append((m.start(), m.end(), m.group(1), text_of(h.group(1)) if h else m.group(1)))
        marks.sort()
        if not marks:
            entries.append({"doc": doc, "url": name, "id": "", "title": doc, "text": text_of(body)[:300]})
            continue
        for k, (start, end, mid, title) in enumerate(marks):
            nxt = marks[k + 1][0] if k + 1 < len(marks) else min(len(body), end + 4000)
            entries.append({"doc": doc, "url": name, "id": mid, "title": title or doc,
                            "text": text_of(body[end:nxt])[:240]})
    return "window.SEARCH_INDEX=" + json.dumps(entries, ensure_ascii=False, separators=(",", ":")) + ";\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skills", default=os.path.join(ROOT, "..", "skills", "references"))
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()

    cfg = json.loads(read(os.path.join(TOOLS, "pages.json")))
    pages, groups = cfg["pages"], cfg["groups"]
    pages_by_html = {p["html"]: p for p in pages}
    md_to_page = {p["md"]: p["html"] for p in pages}
    style = read(os.path.join(TOOLS, "template_style.html"))
    script = read(os.path.join(TOOLS, "template_script.html"))

    stale = []
    for p in pages:
        src = os.path.join(args.skills, p["md"])
        body, tokens = md_to_html(read(src), md_to_page)
        out = page_html(p, body, flat_toc(tokens), groups, pages_by_html, style, script)
        dst = os.path.join(ROOT, p["html"])
        if args.check:
            if not os.path.exists(dst) or read(dst) != out:
                stale.append(p["html"])
        else:
            write(dst, out)

    labels = {p["html"]: p["short"] for p in pages}
    labels.update({"lua_api.html": "Lua API", "lua_modules_api.html": "Lua-модули",
                   "damu_environment_variables.html": "Переменные окружения"})
    index = build_index(labels)
    idx_path = os.path.join(ROOT, "search-index.js")
    if args.check:
        if not os.path.exists(idx_path) or read(idx_path) != index:
            stale.append("search-index.js")
        if stale:
            print("Устарели, запустите tools/build_help.py:", ", ".join(stale))
            sys.exit(1)
        print("OK")
    else:
        write(idx_path, index)
        print("Собрано страниц: %d, записей индекса: %d" % (len(pages), index.count('"url":')))


if __name__ == "__main__":
    main()
