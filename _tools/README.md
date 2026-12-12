# Building the site

The site is still plain static files on GitHub Pages. Two small scripts generate
the pages that used to be built only in the browser.

## After changing something

| You changed | Run |
| --- | --- |
| a blog post, `_blog/posts.json`, or the header/footer templates in `_blog/build.py` | `python _blog/build.py`, then `python _tools/prerender.py` |
| anything in `data/jsons/` (bio, publications, research, courses) | `python _tools/prerender.py` |
| a page skeleton in `_pages/` | `python _tools/prerender.py` |

Then commit and push as usual.

`prerender.py` needs Playwright once:

```
pip install playwright
python -m playwright install chromium
```

## What lives where

- `_pages/*.html`: the page skeletons (head, empty `<main>`, scripts). Edit these,
  not the generated copies at the site root, which are overwritten.
- `_blog/build.py`: the blog, and the single header and footer for the whole
  site. It writes `components/header.html` and `components/footer.html`.
- `_tools/prerender.py`: opens each page in a headless browser, lets the existing
  scripts build it, and saves the result into the root page. It also writes one
  static page per open course in `courses/`, the list `data/jsons/course-pages.json`
  that the course cards use, and the non-blog entries of `sitemap.xml`.

Visitors see no difference: every generated page keeps its empty skeleton in
`<template id="prerender-shell">`, and `js/pageRender.js` restores it right
before the page scripts run, so they build the page and wire up the tabs and
filters exactly as before. Search engines and link previews get the full HTML.

Courses that have a passkey are not given a static page; they stay on
`course-page.html?course_id=...` behind the passkey form.

## Libraries

jQuery 3.8.0 and Bootstrap 4.6.2 (JavaScript bundle, includes Popper) are served
from `js/vendor/`. Bootstrap 4 does not work with jQuery 4, so stay on jQuery 3.x
unless Bootstrap is upgraded too.
