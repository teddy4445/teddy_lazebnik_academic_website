#!/usr/bin/env python3
"""Pre-render the site's JavaScript pages into full static HTML.

Why: the home, about, publications, research and courses pages are built in
the browser from the JSON files in data/jsons/. Search engines and link
previews that do not run JavaScript used to see empty pages. This script opens
every page in a headless browser, lets the existing scripts build it, and saves
the finished HTML, so the content is in the file itself.

Nothing changes for visitors: each generated page keeps its original empty
skeleton in <template id="prerender-shell">, and js/pageRender.js puts that
skeleton back right before the page scripts run. The scripts then build the page
and attach their buttons, filters and tabs exactly as before.

Sources and outputs:
  _pages/<name>.html        the hand-edited page skeletons (edit these, not the root copies)
  <name>.html               generated pages (index, about, publications, research, teaching)
  course-page.html, search.html, 404.html
                            generated with the header and footer filled in; their
                            content still depends on the URL, so it stays JavaScript-only
  courses/<slug>.html       one static page per course that has no passkey
  data/jsons/course-pages.json
                            course code -> static page, used by the course cards
  sitemap.xml               the non-blog entries are refreshed; blog entries are kept

Run it after changing anything in data/jsons/, components/ or _pages/:

    python _blog/build.py        # only if the blog, header or footer changed
    python _tools/prerender.py

Needs Playwright once:  pip install playwright  &&  python -m playwright install chromium
"""

import datetime
import functools
import html
import http.server
import json
import os
import re
import sys
import threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCES = os.path.join(ROOT, "_pages")
SITE = "https://teddylazebnik.com"
SITE_NAME = "Prof. Teddy Lazebnik"

# pages whose main content is built by JavaScript and saved into the HTML
RENDERED = ["index.html", "about.html", "publications.html", "research.html", "teaching.html"]
# pages that only get the header and footer filled in (their content depends on the URL)
SHELL_ONLY = ["course-page.html", "search.html", "404.html"]
# sitemap priority of each indexed page
SITEMAP_PAGES = {"index.html": ("/", "1.00"), "about.html": ("/about.html", "0.80"),
                 "publications.html": ("/publications.html", "0.80"),
                 "research.html": ("/research.html", "0.80"), "teaching.html": ("/teaching.html", "0.80")}
COURSE_DIR = "courses"
TODAY = datetime.date.today().isoformat()


def read(path):
    with open(os.path.join(ROOT, path), encoding="utf-8") as fh:
        return fh.read()


def write(path, content):
    """Write a file and say whether its content changed."""
    full = os.path.join(ROOT, path)
    old = open(full, encoding="utf-8").read() if os.path.exists(full) else None
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(content)
    return old != content


def slugify(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def strip_tags(fragment):
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", fragment or ""))).strip()


def shorten(text, limit=155):
    if len(text) <= limit:
        return text
    cut = text[:limit].rsplit(" ", 1)[0].rstrip(",;:.-")
    return cut + "…"


def attr(text):
    return html.escape(text, quote=True)


# ---------------------------------------------------------------- page assembly

def fill_header_footer(source):
    """Put components/header.html and components/footer.html into the empty containers."""
    header = re.sub(r"^<!--.*?-->\n", "", read("components/header.html"), count=1, flags=re.S)
    footer = re.sub(r"^<!--.*?-->\n", "", read("components/footer.html"), count=1, flags=re.S)
    source, n1 = re.subn(r'(<header\b[^>]*\bid="header"[^>]*>)\s*(</header>)',
                         lambda m: m.group(1) + "\n" + header.strip() + "\n" + m.group(2), source, count=1)
    source, n2 = re.subn(r'(<footer\b[^>]*\bid="footer"[^>]*>)\s*(</footer>)',
                         lambda m: m.group(1) + "\n" + footer.strip() + "\n" + m.group(2), source, count=1)
    if (n1, n2) != (1, 1):
        sys.exit("a page source is missing its empty <header id=\"header\"> or <footer id=\"footer\">")
    return source


def split_main(source):
    match = re.search(r"(<main\b[^>]*>)(.*)(</main>)", source, flags=re.S)
    if not match:
        sys.exit("a page source has no <main> element")
    return source[:match.start()], match.group(1), match.group(2), match.group(3), source[match.end():]


def set_head(source, title, description, path, noindex=False, extra=""):
    """Replace the <!-- seo --> block of a page (used for the generated course pages)."""
    lines = [f"<title>{attr(title)}</title>",
             f'<meta content="{attr(description)}" name="description"/>',
             '<meta content="Teddy Lazebnik" name="author"/>']
    if noindex:
        lines.append('<meta content="noindex, follow" name="robots"/>')
    else:
        lines += [f'<link href="{SITE}{path}" rel="canonical"/>',
                  '<meta content="website" property="og:type"/>',
                  '<meta content="Teddy Lazebnik" property="og:site_name"/>',
                  f'<meta content="{attr(title)}" property="og:title"/>',
                  f'<meta content="{attr(description)}" property="og:description"/>',
                  f'<meta content="{SITE}{path}" property="og:url"/>',
                  f'<meta content="{SITE}/blog/images/og/default.jpg" property="og:image"/>',
                  '<meta content="1200" property="og:image:width"/>',
                  '<meta content="630" property="og:image:height"/>',
                  '<meta content="summary_large_image" name="twitter:card"/>']
    lines.append('<link href="/img/favicon.ico" rel="icon" type="image/x-icon"/>')
    block = "<!-- seo -->\n\t\t" + "\n\t\t".join(lines) + extra + "\n\t\t<!-- end - seo -->"
    source, n = re.subn(r"<!-- seo -->.*?<!-- end - seo -->", lambda m: block, source, count=1, flags=re.S)
    if n != 1:
        sys.exit("a page source has no <!-- seo --> ... <!-- end - seo --> block")
    return source


# ---------------------------------------------------------------- local server + browser

class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def start_server():
    handler = functools.partial(QuietHandler, directory=ROOT)
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_address[1]}"


class Renderer:
    def __init__(self, base):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            sys.exit("Playwright is missing: pip install playwright && python -m playwright install chromium")
        self.base = base
        self.pw = sync_playwright().start()
        self.browser = self.pw.chromium.launch()
        self.js = self.browser.new_context(viewport={"width": 1280, "height": 900})
        self.nojs = self.browser.new_context(java_script_enabled=False)
        for context in (self.js, self.nojs):
            # only the site itself: CDN fonts, styles and the carousel are not needed to build the DOM,
            # and leaving the carousel script out keeps its runtime markup out of the saved HTML
            context.route("**/*", lambda route: route.continue_()
                          if route.request.url.startswith(self.base) else route.abort())

    def main_html(self, path, with_js=True):
        page = (self.js if with_js else self.nojs).new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(self.base + path, wait_until="load")
        if with_js:
            page.wait_for_timeout(300)
        content = page.evaluate("() => document.getElementById('main_section').innerHTML")
        page.close()
        for error in errors:
            print(f"  warning: script error on {path}: {error}")
        return content

    def close(self):
        self.browser.close()
        self.pw.stop()


def render_page(renderer, source, out_path):
    """Write the page with its header/footer, render it, and save the finished HTML."""
    prepared = fill_header_footer(source)
    write(out_path, prepared)  # the browser needs the page at its real URL
    rendered = renderer.main_html("/" + out_path)
    shell = renderer.main_html("/" + out_path, with_js=False)
    before, open_tag, _, close_tag, after = split_main(prepared)
    final = (before + open_tag + rendered + close_tag
             + '\n\t<template id="prerender-shell" data-target="main_section">' + shell + "</template>"
             + after)
    return write(out_path, final)


# ---------------------------------------------------------------- course pages

def open_courses():
    courses = json.loads(read("data/jsons/teaching.json"))["courses"]
    pages, seen = {}, {}
    for course in courses:
        if course.get("passkey"):
            continue  # protected courses stay on the passkey form in course-page.html
        code = str(course["code"])
        if code in pages:
            continue  # the course pages use the first course with a given code
        slug = slugify(f'{course["name"]} {course.get("year", "")}') or slugify(code) or "course"
        if slug in seen:
            slug = f"{slug}-{slugify(code) or len(seen)}"
        seen[slug] = code
        pages[code] = (f"/{COURSE_DIR}/{slug}.html", course)
    return pages


def course_source(course_source_html, code, path, course):
    name = re.sub(r"\s+", " ", course["name"]).strip()
    year = str(course.get("year", "")).strip()
    university = str(course.get("university", "")).strip()
    title = f"{name} ({year}) | {SITE_NAME}" if year else f"{name} | {SITE_NAME}"
    summary = strip_tags(course.get("description", ""))
    lead = f"{name}, taught by Teddy Lazebnik" + (f" at {university}" if university else "") + (f" ({year})" if year else "") + "."
    description = shorten(lead + (" " + summary if summary else " Syllabus, lecture materials, homework and updates."))
    structured = {"@context": "https://schema.org", "@type": "Course", "name": name, "url": SITE + path,
                  "description": shorten(summary or lead, 300), "courseCode": code,
                  "inLanguage": "en", "instructor": {"@type": "Person", "@id": SITE + "/#person", "name": "Teddy Lazebnik"}}
    if university:
        structured["provider"] = {"@type": "CollegeOrUniversity", "name": university}
    extra = ("\n\t\t" + f'<meta content="{attr(code)}" name="course-id"/>'
             + "\n\t\t<script type=\"application/ld+json\">" + json.dumps(structured, ensure_ascii=False) + "</script>")
    return set_head(course_source_html, title, description, path, extra=extra)


# ---------------------------------------------------------------- sitemap

def update_sitemap(changed, course_pages):
    path = os.path.join(ROOT, "sitemap.xml")
    old = open(path, encoding="utf-8").read() if os.path.exists(path) else ""
    previous = {}
    blog = []
    for block in re.findall(r"<url>.*?</url>", old, flags=re.S):
        loc = re.search(r"<loc>(.*?)</loc>", block).group(1).strip()
        lastmod = re.search(r"<lastmod>(.*?)</lastmod>", block)
        previous[loc] = lastmod.group(1).strip() if lastmod else TODAY
        if loc.startswith(SITE + "/blog"):
            blog.append(block.strip())
    entries = []

    def entry(loc, is_changed, priority):
        lastmod = TODAY if is_changed or loc not in previous else previous[loc]
        entries.append(f"<url>\n    <loc>{loc}</loc>\n    <lastmod>{lastmod}</lastmod>\n    <priority>{priority}</priority>\n  </url>")

    for name, (url, priority) in SITEMAP_PAGES.items():
        entry(SITE + url, changed.get(name, False), priority)
    for code, (url, _) in sorted(course_pages.items(), key=lambda item: item[1][0]):
        entry(SITE + url, changed.get(url.lstrip("/"), False), "0.60")
    write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n  '
          + "\n  ".join(entries + blog) + "\n</urlset>\n")


# ---------------------------------------------------------------- main

def main():
    sources = {name: open(os.path.join(SOURCES, name), encoding="utf-8").read()
               for name in RENDERED + SHELL_ONLY}

    # the course cards on the teaching page link to these, so write the list first
    course_pages = open_courses()
    write("data/jsons/course-pages.json",
          json.dumps({code: url for code, (url, _) in course_pages.items()}, indent=1, ensure_ascii=False) + "\n")

    for name in SHELL_ONLY:
        write(name, fill_header_footer(sources[name]))

    server, base = start_server()
    renderer = Renderer(base)
    changed = {}
    try:
        for name in RENDERED:
            changed[name] = render_page(renderer, sources[name], name)
            print(f"rendered {name}{'' if changed[name] else ' (unchanged)'}")
        wanted = set()
        for code, (url, course) in course_pages.items():
            out = url.lstrip("/")
            wanted.add(os.path.basename(out))
            changed[out] = render_page(renderer, course_source(sources["course-page.html"], code, url, course), out)
            print(f"rendered {out}{'' if changed[out] else ' (unchanged)'}")
    finally:
        renderer.close()
        server.shutdown()

    stale = sorted(set(os.listdir(os.path.join(ROOT, COURSE_DIR))) - wanted)
    for name in stale:
        print(f"note: {COURSE_DIR}/{name} is no longer generated (its course now has a passkey or was removed); delete it")
    update_sitemap(changed, course_pages)
    print(f"done: {len(RENDERED)} pages, {len(course_pages)} course pages, sitemap.xml updated")


if __name__ == "__main__":
    main()
