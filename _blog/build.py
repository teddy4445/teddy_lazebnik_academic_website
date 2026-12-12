#!/usr/bin/env python3
"""Build the blog: every post page, the blog index, the sitemap, the RSS feed
and the blog search index, all from the files in this folder.

Usage (from the website root or from this folder):

    python _blog/build.py

Needs only the Python standard library (3.8+).

Inputs
  _blog/posts.json        one entry per post (title, date, description, ...)
  _blog/posts/<id>.html   the article body of each post (plain HTML, no header/footer)

Outputs (overwritten on every run)
  blog/blog-post-<id>.html, blog.html, sitemap.xml, blog/feed.xml,
  data/jsons/blog-search.json

To add a post: write _blog/posts/<id>.html, add an entry to posts.json
(see README.md in this folder), and run this script.

Scheduling: a post whose "date" is in the future is built and uploaded like any
other, but stays hidden until its publish time (PUBLISH_TIME on its date, or its
own "publish_at"). A small script in the page shows its card on blog.html and its
content on its own page only once that time has passed, and js/search.js skips it
until then. Scheduled posts are left out of the sitemap, the RSS feed and other
posts' Continue Reading until the first build after their publish time.
"""
import datetime
import hashlib
import html
import json
import math
import os
import re
import sys
from collections import Counter
from email.utils import format_datetime
from xml.sax.saxutils import escape as xml_escape

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SITE = "https://teddylazebnik.com"
AUTHOR = "Teddy Lazebnik"
RELATED_COUNT = 4          # cards in "Continue Reading" (they lay out 2 per row)
SEARCH_BODY_WORDS = 1500   # words of each post kept in the search index
# Posts appear at this time of day on their date (07:00 Israel winter time).
# A post can override it with its own "publish_at", e.g. "2027-07-04T07:00:00+03:00".
PUBLISH_TIME = "07:00:00+02:00"
# Set BLOG_NOW (ISO date-time with offset) to build the site as it would be at another moment.
NOW = (datetime.datetime.fromisoformat(os.environ["BLOG_NOW"]) if os.environ.get("BLOG_NOW")
       else datetime.datetime.now(datetime.timezone.utc))
TODAY = NOW.date().isoformat()

FONTS_URL = ("https://fonts.googleapis.com/css?family=Noto+Serif:400,400italic,700|Open+Sans:400,600,700|"
             "Roboto:100,200,300,400,500,600,700|Playfair+Display:100,200,300,400,500,600,700&display=swap")


# --------------------------------------------------------------------------- helpers

def esc(text):
    return html.escape(text or "", quote=True)


def strip_tags(fragment):
    text = re.sub(r"<(script|style|pre|code)\b.*?</\1>", " ", fragment or "", flags=re.S | re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", html.unescape(text)).strip()


def display_date(iso):
    y, m, d = (int(x) for x in iso.split("-"))
    return f"{d}/{m}/{y}"


def shorten(text, limit):
    text = strip_tags(text)
    if len(text) <= limit:
        return text
    cut = text[:limit].rsplit(" ", 1)[0].rstrip(",;:-–— ")
    return cut + "…"


def page_url(post):
    return f"/blog/blog-post-{post['id']}.html"


def write(path, content):
    full = os.path.join(ROOT, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(content)


def fill(template, **values):
    def repl(match):
        key = match.group(1)
        if key not in values:
            raise KeyError(f"template value missing: {key}")
        return str(values[key])
    return re.sub(r"\{\{(\w+)\}\}", repl, template)


# --------------------------------------------------------------------------- shared page parts

HEAD_COMMON = """<meta charset="utf-8"/>
<meta content="width=device-width, initial-scale=1.0" name="viewport"/>
<link href="/img/favicon.ico" rel="icon" type="image/x-icon"/>
<link href="/blog/feed.xml" rel="alternate" title="Teddy Lazebnik - Blog" type="application/rss+xml"/>
<link href="https://fonts.googleapis.com" rel="preconnect"/>
<link crossorigin="" href="https://fonts.gstatic.com" rel="preconnect"/>
<link href="{fonts}" rel="stylesheet"/>
<link href="https://maxcdn.bootstrapcdn.com/font-awesome/4.4.0/css/font-awesome.min.css" rel="stylesheet"/>
<link crossorigin="anonymous" href="https://stackpath.bootstrapcdn.com/bootstrap/4.5.0/css/bootstrap.min.css" integrity="sha384-9aIt2nRpC12Uk9gS9baDl411NQApFmC26EwAOH8WgZl5MYYxFfc+NcPb1dKGj7Sk" rel="stylesheet"/>
<link href="/css/main.css" rel="stylesheet"/>
<link href="/css/blog.css" rel="stylesheet"/>""".format(fonts=esc(FONTS_URL))

HEADER = """<header class="header" id="header">
<a class="skip-link" href="#main_section">Skip to main content</a>
<div class="mobile-menu-bg" id="mobile-menu-bg"></div>
<!-- start of mobile menu-->
<div aria-label="Site menu" class="mobile-menu" id="mobile-menu" role="dialog">
<div class="personal-coloum">
<div class="mobile-menu-name" id="lecturer-name-template">Teddy Lazebnik</div>
<div class="input-group input-group-mobile">
<input aria-label="Search the website" class="form-control py-2 border-left-0 border" id="search_input" placeholder="Search" type="search"/>
<span class="input-group-append">
<button aria-label="Search" class="btn btn-outline-secondary border-left-0 border search-menu-btn" id="header-search-btn" onclick="searchPage();" type="button">
<i aria-hidden="true" class="fa fa-search"></i>
</button>
</span>
</div>
<a class="mobile-menu-link-home" href="/">Home</a>
<div class="mobile-menu-link collapsible"><a class="mobile-menu-link" href="/about.html">About</a></div>
<div class="mobile-menu-link collapsible"><a class="mobile-menu-link" href="/publications.html">Publications</a></div>
<div class="mobile-menu-link collapsible"><a class="mobile-menu-link" href="/research.html">Research</a></div>
<div class="mobile-menu-link collapsible"><a class="mobile-menu-link" href="/teaching.html">Courses</a></div>
<div class="mobile-menu-link collapsible"><a class="mobile-menu-link" href="https://acml.teddylazebnik.com/index.html">Lab</a></div>
<div class="mobile-menu-link collapsible"><a class="mobile-menu-link" href="/blog.html">Blog</a></div>
</div>
</div>
<!-- end of mobile menu-->
<!-- start of navigation bar-->
<nav aria-label="Main" class="navbar navbar-expand-md main-nav">
<div class="spacer"></div>
<div class="logo navbar-brand order-first order-md-0 mx-0">
<button aria-controls="mobile-menu" aria-expanded="false" aria-label="Open menu" class="hamburger hamburger--collapse" id="hamburger-btn" type="button">
<span class="hamburger-box">
<span class="hamburger-inner"></span>
</span>
</button><a class="logo-link" href="/">Teddy Lazebnik</a></div>
<div class="collapse navbar-collapse w-100">
<ul class="nav navbar-nav w-100 nowrap">
<li class="nav-item menu-main-link active"><a class="nav-link collapsible" href="/about.html">About</a></li>
<li class="nav-item menu-main-link active"><a class="nav-link collapsible" href="/publications.html">Publications</a></li>
<li class="nav-item menu-main-link active"><a class="nav-link collapsible" href="/research.html">Research</a></li>
<li class="nav-item menu-main-link"><a class="nav-link collapsible" href="/teaching.html">Courses</a></li>
<li class="nav-item menu-main-link"><a class="nav-link collapsible" href="https://acml.teddylazebnik.com/index.html">Lab</a></li>
<li class="nav-item menu-main-link"><a aria-current="page" class="nav-link collapsible" href="/blog.html">Blog</a></li>
</ul>
</div>
<div class="collapse navbar-collapse w-100">
<ul class="nav navbar-nav ml-auto nowrap">
<li class="nav-item">
<div class="input-group">
<input aria-label="Search the website" class="form-control py-2 border-left-0 border" id="search_input_mobile" placeholder="Search" type="search"/>
<span class="input-group-append">
<button aria-label="Search" class="btn btn-outline-secondary border-left-0 border search-menu-btn" id="header-search-btn-desktop" onclick="searchPage();" type="button">
<i aria-hidden="true" class="fa fa-search"></i>
</button>
</span>
</div>
</li>
</ul>
</div>
<div class="spacer"></div>
</nav>
<!-- end of navigation bar-->
</header>"""

FOOTER = """<footer class="footer" id="footer">
<div class="footer-container">
<div class="footer-section">
<div class="personal-row-col-footer">
<div class="footer-menu w-100" style="align-content: space-evenly;">
<div class="footer-name" id="lecturer-name-id">Teddy Lazebnik</div>
<div class="footer-position" id="position">Applied Computational Mathematics &amp; AI</div>
<p class="footer-description">
Assistant Professor at the University of Haifa (Information Systems) and Jönköping University (Computing). I build mathematical models, simulations and machine-learning methods for medicine, epidemiology, economics and the study of science.
</p>
<div class="personal-row footer-details-icons">
<img alt="" src="/img/footer/email.png" title="email"/>
<p id="email-address">lazebnik.teddy (at) gmail.com</p>
</div>
<div class="personal-row">
<p>Find me on:</p><br/>
</div>
<div class="personal-row footer-social">
<a class="footer-social-icons footer-find-me-mail-and-phone" href="mailto:lazebnik.teddy@gmail.com" id="footer-email" title="email"><img alt="Email" src="/img/footer/email.png"/></a>
<a class="footer-social-icons" href="https://scholar.google.com/citations?user=7Kl5lGYAAAAJ&amp;hl=en" id="footer-google" title="Google Scholar profile"><img alt="Google Scholar" src="/img/footer/google.png"/></a>
<a class="footer-social-icons" href="https://www.linkedin.com/in/teddy-lazebnik/" id="footer-linkedin" title="LinkedIn profile"><img alt="LinkedIn" src="/img/footer/linkedin.png"/></a>
<a class="footer-social-icons" href="https://github.com/teddy4445" id="footer-github" title="GitHub profile"><img alt="GitHub" src="/img/footer/github.png"/></a>
</div>
</div>
<div class="personal-coloum w-100" id="footer-menu-row" style="align-content: space-evenly;">
<div class="footer-bottom-links w-100" style="align-content: space-evenly;">
<div class="footer-menu w-100">
<a class="footer-menu-title" href="/about.html">About</a>
<a class="footer-menu-item" href="/about.html?section=Biography">Biography</a>
<a class="footer-menu-item" href="/about.html?section=Personal-projects">Personal Projects</a>
<a class="footer-menu-item" href="/about.html?section=Recommended-resources">Recommended resources</a>
</div>
<div class="footer-menu w-100">
<a class="footer-menu-title" href="/research.html">Research</a>
<a class="footer-menu-item" href="/research.html?section=Ongoing-Projects">Ongoing projects</a>
<a class="footer-menu-item" href="/research.html?section=Previous-Projects">Previous projects</a>
<a class="footer-menu-item" href="/research.html?section=Work-with-me">Work with me</a>
</div>
</div>
<div class="footer-bottom-links w-100" style="align-content: space-evenly;">
<div class="footer-menu w-100">
<a class="footer-menu-title" href="/publications.html">Publications</a>
<a class="footer-menu-item" href="/files/sir_review.pdf">Computational Applications of Extended SIR Models: A Review Focused on Airborne Pandemics</a>
<a class="footer-menu-item" href="/files/autoencoder.pdf">Knowledge-integrated autoencoder model</a>
</div>
<div class="footer-menu w-100">
<a class="footer-menu-title" href="/teaching.html">Courses</a>
<a class="footer-menu-item" href="/course-page.html?course_id=2143704">Introduction to Reinforcement Learning</a>
<a class="footer-menu-item" href="/courses/mathematical-aspects-and-applications-of-modern-cyber-2023.html">Mathematical aspects and applications of modern cyber</a>
</div>
</div>
</div>
</div>
</div>
</div>
<div class="footer-section">
<div class="personal-row center brand-footer">
<span class="brand-footer-text" title="An academic website generator">Powered by <img alt="sphera" src="/img/logo.png"/></span>
</div>
<div class="year-logo">
<span>© {{year}}</span>
</div>
</div>
<div class="alert" id="alert-panel-1">
<span class="closebtn" id="alert-close-btn" onclick="this.parentElement.style.opacity=0;"></span>
<div id="cite-alert"></div>
</div>
<div class="alert" id="alert-panel-2">
<span class="closebtn" id="search-close-btn" onclick="this.parentElement.style.opacity=0;"></span>
<div id="search-alert"></div>
</div>
</footer>"""

MENU_SCRIPT = """<script>
(function () {
  var background = document.getElementById("mobile-menu-bg");
  var menu = document.getElementById("mobile-menu");
  var hamburger = document.getElementById("hamburger-btn");
  if (!background || !menu) { return; }
  function setOpen(open, moveFocus) {
    menu.style.marginLeft = open ? "0px" : "-320px";
    background.style.marginLeft = open ? "0px" : "100%";
    menu.inert = !open;  // a closed menu sits off-screen; keep it out of the keyboard order
    if (hamburger) { hamburger.setAttribute("aria-expanded", open ? "true" : "false"); }
    if (open && moveFocus) {
      var first = menu.querySelector("input, a[href], button");
      if (first) { first.focus(); }
    } else if (hamburger && menu.contains(document.activeElement)) {
      hamburger.focus();
    }
  }
  menu.inert = true;
  if (hamburger) {
    hamburger.addEventListener("click", function (event) {
      event.preventDefault();
      event.stopPropagation();
      setOpen(true, event.detail === 0);  // detail 0: opened from the keyboard
    });
  }
  background.onclick = function () { setOpen(false); };
  menu.onclick = function (event) { event.stopPropagation(); };
  document.addEventListener("keydown", function (event) {
    if (event.key === "Escape" && !menu.inert) { setOpen(false); }
  });
})();
</script>"""

MATHJAX = """<script>
MathJax = { tex: { inlineMath: [['$', '$'], ['\\\\(', '\\\\)']] } };
</script>
<script async="" src="https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-chtml.js"></script>"""

# --------------------------------------------------------------------------- templates

POST_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
{{head_common}}
<title>{{title}} | Teddy Lazebnik</title>
<meta content="{{description}}" name="description"/>
<meta content="{{keywords}}" name="keywords"/>
<meta content="Teddy Lazebnik" name="author"/>
<link href="{{canonical}}" rel="canonical"/>
<meta content="article" property="og:type"/>
<meta content="Teddy Lazebnik" property="og:site_name"/>
<meta content="{{title}}" property="og:title"/>
<meta content="{{social_description}}" property="og:description"/>
<meta content="{{canonical}}" property="og:url"/>
<meta content="{{image}}" property="og:image"/>
<meta content="1200" property="og:image:width"/>
<meta content="630" property="og:image:height"/>
<meta content="{{title}}" property="og:image:alt"/>
<meta content="{{date}}" property="article:published_time"/>
<meta content="{{date_modified}}" property="article:modified_time"/>
<meta content="Teddy Lazebnik" property="article:author"/>
<meta content="summary_large_image" name="twitter:card"/>
<meta content="{{title}}" name="twitter:title"/>
<meta content="{{social_description}}" name="twitter:description"/>
<meta content="{{image}}" name="twitter:image"/>
{{extra_head}}
<script type="application/ld+json">
{{json_ld}}
</script>
</head>
<body{{body_class}}>
{{header}}
<main class="content" id="main_section">
{{sched_notice}}
<div class="blog-post-title-background"{{sched_attr}}>
<div class="blog-post-title-container">
<div class="blog-post-title-section">
<div class="blog-post-title" id="title">
<h1>{{title}}</h1>
<div class="meta-blog-post-title"><time datetime="{{date}}">{{display_date}}</time> ● {{minutes}} minutes to read</div>
</div>
</div>
</div>
</div>
<div class="academic-papers-container" style="margin-top: 0px;"{{sched_attr}}>
<div class="academic-papers-header-section">
<article class="blog-post" id="content">
{{body}}
</article>
</div>
</div>
<aside aria-labelledby="next_blogs_heading" class="blog-post-next-blogs-background" id="next_read_all"{{sched_attr}}>
<div class="blog-post-title-container">
<div class="blog-post-next-blogs-section">
<div class="continue_reading" id="next_blogs_title">
<h2 class="hl hl-3" id="next_blogs_heading">Continue Reading</h2>
</div>
</div>
<div class="blog-post-next-blogs-section next-blog-card-wrapper" id="next_papers">
{{related}}
</div>
</div>
</aside>
</main>
{{schedule_script}}
{{footer}}
<script defer="" src="/js/search.js"></script>
{{extra_scripts}}
{{menu_script}}
</body>
</html>
"""

RELATED_CARD = """<div class="academic-papers-panel next-blog-card-size">
<div class="personal-col w-100 next-post-box-title">
<h3><a class="card-title-link" href="{{url}}">{{title}}</a></h3>
<div class="meta-blog-next-post-time-element meta-blog-post-title"><time datetime="{{date}}">{{display_date}}</time> ● {{minutes}} minutes to read</div>
<div class="next-post-summary">{{summary}}</div>
<div class="w-100 flex-end align-items-center mobile-row-spacer">
<a aria-label="Read more: {{title}}" class="download-btn" href="{{url}}">Read More</a>
</div>
</div>
</div>"""

INDEX_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
{{head_common}}
<title>Blog | Teddy Lazebnik</title>
<meta content="{{description}}" name="description"/>
<meta content="lazebnik, teddy lazebnik, applied computational mathematics, academic blog" name="keywords"/>
<meta content="Teddy Lazebnik" name="author"/>
<link href="{{canonical}}" rel="canonical"/>
<meta content="website" property="og:type"/>
<meta content="Teddy Lazebnik" property="og:site_name"/>
<meta content="Blog | Teddy Lazebnik" property="og:title"/>
<meta content="{{description}}" property="og:description"/>
<meta content="{{canonical}}" property="og:url"/>
<meta content="{{image}}" property="og:image"/>
<meta content="1200" property="og:image:width"/>
<meta content="630" property="og:image:height"/>
<meta content="summary_large_image" name="twitter:card"/>
<meta content="Blog | Teddy Lazebnik" name="twitter:title"/>
<meta content="{{description}}" name="twitter:description"/>
<meta content="{{image}}" name="twitter:image"/>
<script type="application/ld+json">
{{json_ld}}
</script>
</head>
<body>
{{header}}
<main class="content" id="main_section">
<div class="academic-papers-container">
<div class="academic-papers-header-section">
<h1>Blog</h1>
<p>Published non-academic papers, presentations, and blog posts.</p>
</div>
<hr class="publications-hr"/>
<div class="academic-papers-body-section" id="publications-body">
<h2 class="sr-only">All posts</h2>
{{cards}}
</div>
</div>
</main>
{{schedule_script}}
{{footer}}
<script defer="" src="/js/search.js"></script>
{{menu_script}}
</body>
</html>
"""

INDEX_CARD = """<div class="academic-papers-panel"{{sched_attr}}>
<h3 class="blog-title"><a class="card-title-link" href="{{url}}">{{title}}</a></h3>
<p>{{teaser}}</p>
<div class="personal-row space-between align-items-center mobile-row-breaker">
<div class="w-100">
<time class="blog-data" datetime="{{date}}">{{display_date}}</time>
</div>
<div class="w-100 flex-end align-items-center mobile-row-spacer">
<a aria-label="Read more: {{title}}" class="download-btn" href="{{url}}">Read More</a>
</div>
</div>
</div>"""


# --------------------------------------------------------------------------- body post-processing

def prepare_body(body):
    """Lazy-load every image except the first one, and decode images off the main thread."""
    count = [0]

    def fix_img(match):
        tag = match.group(0)
        count[0] += 1
        if "decoding=" not in tag:
            tag = tag.replace("<img", '<img decoding="async"', 1)
        if count[0] > 1 and "loading=" not in tag:
            tag = tag.replace("<img", '<img loading="lazy"', 1)
        return tag
    return re.sub(r"<img\b[^>]*>", fix_img, body)


# --------------------------------------------------------------------------- related posts

STOP = set("""a about above after again against all also am an and any are as at be because been before being below
between both but by can could did do does doing down during each few for from further had has have having he her here
hers him his how i if in into is it its itself just me more most my no nor not now of off on once only or other our
ours out over own same she should so some such than that the their theirs them then there these they this those through
to too under until up very was we were what when where which while who whom why will with would you your yours one two
three also may might many much use used using new like get make well way even still since however thus therefore etc
blog post posts teddy lazebnik""".split())


def tokens(text):
    return [w for w in re.findall(r"[a-z][a-z\-]{2,}", text.lower()) if w not in STOP]


def compute_related(posts, bodies, targets=None):
    """Pick RELATED_COUNT similar posts for every post, while keeping the number of
    times each post is recommended as even as possible (no post is linked from
    everywhere, no post is left out)."""
    docs = {}
    for p in posts:
        words = tokens(" ".join([p["title"]] * 3 + [p.get("keywords", ""), strip_tags(p["description"]), strip_tags(bodies[p["id"]])]))
        docs[p["id"]] = Counter(words)
    n = len(docs)
    df = Counter()
    for c in docs.values():
        df.update(c.keys())
    vecs = {}
    for pid, c in docs.items():
        v = {w: (1 + math.log(tf)) * math.log(n / df[w]) for w, tf in c.items() if df[w] < n}
        norm = math.sqrt(sum(x * x for x in v.values())) or 1.0
        vecs[pid] = {w: x / norm for w, x in v.items()}

    def sim(a, b):
        va, vb = vecs[a], vecs[b]
        if len(va) > len(vb):
            va, vb = vb, va
        return sum(x * vb.get(w, 0.0) for w, x in va.items())

    ids = [p["id"] for p in posts]
    targets = set(ids if targets is None else targets)
    pairs = sorted(((sim(a, b), a, b) for a in ids for b in ids if a != b and b in targets), reverse=True)
    manual = {p["id"]: [r for r in p.get("related", []) if r in docs and r in targets and r != p["id"]] for p in posts}
    out = {pid: list(manual[pid])[:RELATED_COUNT] for pid in ids}
    indeg = Counter(r for lst in out.values() for r in lst)
    cap = RELATED_COUNT
    while any(len(out[p]) < RELATED_COUNT for p in ids):
        for s, a, b in pairs:
            if len(out[a]) < RELATED_COUNT and b not in out[a] and indeg[b] < cap:
                out[a].append(b)
                indeg[b] += 1
        cap += 1
    # even out: move recommendations from over-linked posts to under-linked ones,
    # choosing the swap that costs the least similarity each time
    indeg = Counter(r for lst in out.values() for r in lst)
    for _ in range(10 * len(ids)):
        low = [b for b in ids if b in targets and indeg[b] < RELATED_COUNT]
        high = {c for c in ids if c in targets and indeg[c] > RELATED_COUNT}
        if not low or not high:
            break
        best = None
        for b in low:
            for a in ids:
                if a == b or b in out[a]:
                    continue
                for c in out[a]:
                    if c in high and c not in manual[a]:
                        loss = sim(a, c) - sim(a, b)
                        if best is None or loss < best[0]:
                            best = (loss, a, b, c)
        if best is None:
            break
        _, a, b, c = best
        out[a][out[a].index(c)] = b
        indeg[b] += 1
        indeg[c] -= 1
    for a in ids:
        out[a].sort(key=lambda r: -sim(a, r))
    return out


# --------------------------------------------------------------------------- scheduling

SCHEDULE_SCRIPT = """<script>
/* Scheduled posts: show elements once their publish time has passed, hide notices then. */
(function () {
  var now = Date.now();
  var show = document.querySelectorAll("[data-publish-at]");
  for (var i = 0; i < show.length; i++) {
    if (Date.parse(show[i].getAttribute("data-publish-at")) <= now) { show[i].hidden = false; }
  }
  var hide = document.querySelectorAll("[data-hide-at]");
  for (var j = 0; j < hide.length; j++) {
    if (Date.parse(hide[j].getAttribute("data-hide-at")) <= now) { hide[j].hidden = true; }
  }
})();
</script>"""


def sched_attr(post):
    if not post["_scheduled"]:
        return ""
    return f' data-publish-at="{post["_publish_at"]}" hidden=""'


def sched_notice(post):
    if not post["_scheduled"]:
        return ""
    return (f'<div class="academic-papers-container scheduled-notice" data-hide-at="{post["_publish_at"]}">\n'
            f'<div class="academic-papers-header-section">\n'
            f'<h1>Coming soon</h1>\n'
            f'<p>This post will be published on {display_date(post["date"])}.</p>\n'
            f'<p><a href="/blog.html">Read the other posts on the blog</a></p>\n'
            f'</div>\n</div>')


# --------------------------------------------------------------------------- main build

def main():
    posts = json.load(open(os.path.join(HERE, "posts.json"), encoding="utf-8"))
    ids = [p["id"] for p in posts]
    if len(ids) != len(set(ids)):
        sys.exit("posts.json has duplicate ids")
    bodies = {}
    for p in posts:
        path = os.path.join(HERE, "posts", f"{p['id']}.html")
        bodies[p["id"]] = open(path, encoding="utf-8").read().strip()
        for key in ("title", "date", "description", "teaser"):
            if not p.get(key):
                sys.exit(f"post {p['id']} is missing '{key}' in posts.json")
        datetime.date.fromisoformat(p["date"])

    # dateModified: moves to today whenever the title, description or body changes
    for p in posts:
        digest = hashlib.sha1((p["title"] + p["description"] + bodies[p["id"]]).encode("utf-8")).hexdigest()
        if p.get("content_hash") != digest:
            p["date_modified"] = max(TODAY, p["date"]) if p.get("content_hash") else p["date"]
            p["content_hash"] = digest
        p.setdefault("date_modified", p["date"])
        if not p.get("reading_minutes"):
            p["reading_minutes"] = max(1, round(len(strip_tags(bodies[p["id"]]).split()) / 230))
        if not p.get("image"):
            p["image"] = "/blog/images/og/default.jpg"
        p["_summary"] = p.get("summary") or shorten(p["teaser"], 150)

    # ---- scheduling: every post gets a page, but posts whose publish time is still
    # in the future are hidden in the browser until then (see SCHEDULE_SCRIPT)
    for p in posts:
        p["_publish_at"] = p.get("publish_at") or f"{p['date']}T{PUBLISH_TIME}"
        p["_scheduled"] = datetime.datetime.fromisoformat(p["_publish_at"]) > NOW
    all_posts = posts
    posts = sorted(all_posts, key=lambda p: (p["date"], p["id"]), reverse=True)
    published = [p for p in posts if not p["_scheduled"]]
    scheduled = sorted((p for p in posts if p["_scheduled"]), key=lambda p: p["_publish_at"])
    by_id = {p["id"]: p for p in posts}
    related = compute_related(posts, bodies, targets=[p["id"] for p in published])
    year = str(datetime.date.today().year)
    footer = fill(FOOTER, year=year)

    # ---- the shared header and footer that main.js and _tools/prerender.py put on every
    # other page come from the same templates, so the whole site says the same thing
    shared_header = HEADER.replace('<header class="header" id="header">\n', "", 1)
    shared_header = shared_header.rsplit("</header>", 1)[0].replace(' aria-current="page"', "")
    shared_footer = footer.replace('<footer class="footer" id="footer">\n', "", 1).rsplit("</footer>", 1)[0]
    write("components/header.html", "<!-- generated by _blog/build.py from its HEADER template; edit it there -->\n" + shared_header)
    write("components/footer.html", "<!-- generated by _blog/build.py from its FOOTER template; edit it there -->\n" + shared_footer)

    # ---- post pages
    for p in posts:
        url = SITE + page_url(p)
        cards = []
        for rid in related[p["id"]]:
            r = by_id[rid]
            cards.append(fill(RELATED_CARD, url=page_url(r), title=esc(r["title"]), date=r["date"],
                              display_date=display_date(r["date"]), minutes=r["reading_minutes"], summary=esc(r["_summary"])))
        extra_head, extra_scripts = [], []
        if p.get("code"):
            extra_head.append('<link href="/css/prism.css" rel="stylesheet"/>')
            extra_scripts.append('<script defer="" src="/js/prism.js"></script>')
        if p.get("math"):
            extra_head.append(MATHJAX)
        json_ld = {
            "@context": "https://schema.org",
            "@type": "BlogPosting",
            "headline": p["title"],
            "description": strip_tags(p["description"]),
            "datePublished": p["date"],
            "dateModified": p["date_modified"],
            "author": {"@type": "Person", "@id": SITE + "/#person", "name": AUTHOR, "url": SITE + "/"},
            "publisher": {"@type": "Person", "name": AUTHOR, "url": SITE + "/"},
            "mainEntityOfPage": url,
            "url": url,
            "image": SITE + p["image"],
            "inLanguage": "en",
        }
        if p.get("keywords"):
            json_ld["keywords"] = p["keywords"]
        page = fill(POST_TEMPLATE,
                    head_common=HEAD_COMMON, title=esc(p["title"]), description=esc(strip_tags(p["description"])),
                    social_description=esc(shorten(p["description"], 200)), keywords=esc(p.get("keywords", "")),
                    canonical=url, image=SITE + p["image"], date=p["date"], date_modified=p["date_modified"],
                    extra_head="\n".join(extra_head), json_ld=json.dumps(json_ld, ensure_ascii=False, indent=2).replace("</", "<\\/"),
                    body_class=' class="line-numbers"' if p.get("code") else "", header=HEADER,
                    display_date=display_date(p["date"]), minutes=p["reading_minutes"], body=prepare_body(bodies[p["id"]]),
                    related="\n".join(cards), footer=footer, extra_scripts="\n".join(extra_scripts), menu_script=MENU_SCRIPT,
                    sched_attr=sched_attr(p), sched_notice=sched_notice(p), schedule_script=SCHEDULE_SCRIPT)
        write(page_url(p).lstrip("/"), page)

    # ---- blog index
    index_cards = [fill(INDEX_CARD, url=page_url(p), title=esc(p["title"]), teaser=p["teaser"], date=p["date"],
                        display_date=display_date(p["date"]), sched_attr=sched_attr(p)) for p in posts]
    blog_ld = {
        "@context": "https://schema.org",
        "@type": "Blog",
        "name": "Teddy Lazebnik Blog",
        "url": SITE + "/blog.html",
        "description": "Published non-academic papers, presentations, and blog posts by Teddy Lazebnik.",
        "author": {"@type": "Person", "@id": SITE + "/#person", "name": AUTHOR, "url": SITE + "/"},
        "blogPost": [{"@type": "BlogPosting", "headline": p["title"], "url": SITE + page_url(p),
                      "datePublished": p["date"]} for p in published],
    }
    write("blog.html", fill(INDEX_TEMPLATE, head_common=HEAD_COMMON,
                            description="Published non-academic papers, presentations, and blog posts by Teddy Lazebnik.",
                            canonical=SITE + "/blog.html", image=SITE + "/blog/images/og/default.jpg",
                            json_ld=json.dumps(blog_ld, ensure_ascii=False, indent=2).replace("</", "<\\/"),
                            header=HEADER, cards="\n".join(index_cards), footer=footer, menu_script=MENU_SCRIPT,
                            schedule_script=SCHEDULE_SCRIPT))

    # ---- sitemap: keep every non-blog entry as it is, regenerate the blog entries
    sitemap_path = os.path.join(ROOT, "sitemap.xml")
    old = open(sitemap_path, encoding="utf-8").read() if os.path.exists(sitemap_path) else ""
    keep = []
    for block in re.findall(r"<url>.*?</url>", old, flags=re.S):
        loc = re.search(r"<loc>(.*?)</loc>", block).group(1).strip()
        if "/blog/blog-post-" in loc:
            continue
        if loc.endswith("/blog.html"):
            block = re.sub(r"<lastmod>.*?</lastmod>", f"<lastmod>{max(p['date_modified'] for p in published)}</lastmod>", block)
        keep.append(block.strip())
    entries = keep + [f"<url>\n    <loc>{SITE}{page_url(p)}</loc>\n    <lastmod>{p['date_modified']}</lastmod>\n  </url>" for p in published]
    write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n  '
          + "\n  ".join(entries) + "\n</urlset>\n")

    # ---- RSS feed
    items = []
    for p in published:
        y, m, d = (int(x) for x in p["date"].split("-"))
        pub = format_datetime(datetime.datetime(y, m, d, 9, 0, tzinfo=datetime.timezone.utc))
        items.append(f"""  <item>
    <title>{xml_escape(p['title'])}</title>
    <link>{SITE}{page_url(p)}</link>
    <guid isPermaLink="true">{SITE}{page_url(p)}</guid>
    <pubDate>{pub}</pubDate>
    <description>{xml_escape(strip_tags(p['teaser']))}</description>
  </item>""")
    write("blog/feed.xml", f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">
<channel>
  <title>Teddy Lazebnik - Blog</title>
  <link>{SITE}/blog.html</link>
  <atom:link href="{SITE}/blog/feed.xml" rel="self" type="application/rss+xml"/>
  <description>Published non-academic papers, presentations, and blog posts by Teddy Lazebnik.</description>
  <language>en</language>
{chr(10).join(items)}
</channel>
</rss>
""")

    # ---- search index (loaded by js/search.js only when someone searches)
    search = [{"id": f"blog-{p['id']}", "title": p["title"],
               "body": " ".join(strip_tags(bodies[p["id"]]).split()[:SEARCH_BODY_WORDS]) + " " + strip_tags(p["description"]) + " " + p.get("keywords", ""),
               "shortBody": p["_summary"], "url": page_url(p), "date": p["date"], "publishAt": p["_publish_at"]} for p in posts]
    write("data/jsons/blog-search.json", json.dumps(search, ensure_ascii=False))

    # ---- store computed fields back (dates, hashes), in the original order by id
    all_posts.sort(key=lambda p: p["id"])
    for p in all_posts:
        for key in ("_summary", "_publish_at", "_scheduled"):
            p.pop(key, None)
    with open(os.path.join(HERE, "posts.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(all_posts, fh, ensure_ascii=False, indent=2)
        fh.write("\n")

    indeg = Counter(r for lst in related.values() for r in lst)
    print(f"Built {len(posts)} posts ({len(scheduled)} scheduled), blog.html, sitemap.xml, blog/feed.xml, data/jsons/blog-search.json")
    print(f"Continue Reading: each post is recommended between {min(indeg.values())} and {max(indeg.values())} times")
    for p in scheduled:
        print(f"Scheduled (hidden until {p['date']} at {(p.get('publish_at') or PUBLISH_TIME)}): post {p['id']}: {p['title']}")


if __name__ == "__main__":
    main()
