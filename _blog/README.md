# Blog sources

Every blog page on the site is generated from this folder. Don't edit
`blog/blog-post-*.html` or `blog.html` by hand: the next build overwrites them.

## Build

From the website root:

```
python _blog/build.py
```

Only the Python standard library is needed (Python 3.8+). The build writes:

- `blog/blog-post-<id>.html`: one full static page per post (header, article, Continue Reading, footer)
- `blog.html`: the blog list, newest first
- `sitemap.xml`: blog entries are regenerated, every other entry is kept as it is
- `blog/feed.xml`: RSS feed
- `data/jsons/blog-search.json`: the blog part of the site search (loaded by `js/search.js` only when someone searches)

## Add a new post

1. Write the article body in `_blog/posts/<id>.html`, using the next free number as `<id>`.
   Body only: paragraphs, `<h2>`/`<h3>` sections, images, references. No `<html>`, header or footer.
   Use `<h2>` for sections and `<h3>` for subsections (the page title is the `<h1>`).
2. Add an entry to `_blog/posts.json`:

```json
{
  "id": 56,
  "title": "Post title",
  "date": "2026-12-20",
  "description": "One or two sentences for Google and link previews (about 150 characters).",
  "keywords": "lazebnik, teddy lazebnik, topic, topic",
  "teaser": "The paragraph shown on the blog list page.",
  "image": "/blog/images/og/post-56.jpg",
  "math": false,
  "code": false,
  "related": []
}
```

3. Run `python _blog/build.py`.

Field notes:

- `image`: the link-preview image (1200×630 works best). Leave it out to use `/blog/images/og/default.jpg`.
- `math`: `true` loads MathJax (`$...$` inline, `\[...\]` display).
- `code`: `true` loads the code highlighter (Prism) for `<pre><code class="language-python">` blocks.
- `related`: optional list of post ids to force into Continue Reading. Otherwise the build picks the
  4 most similar posts while keeping every post recommended equally often.
- `summary`: optional short text for Continue Reading cards. Otherwise it is cut from `teaser`.
- `reading_minutes`, `date_modified`, `content_hash` are filled in by the build.
  `date_modified` moves to the build date whenever the title, description or body changes.

## Scheduling posts

Give a post a future `date` and it is scheduled. Build and push as usual: its page is
uploaded right away, but it stays hidden until 07:00 Israel time (UTC+2) on its date.

- On `blog.html` its card is hidden, and a small script shows it once the time has passed.
- Its own page shows "Coming soon" until then, and the post itself afterwards.
- Site search skips it until then.
- It is left out of the sitemap, the RSS feed and other posts' Continue Reading until the
  next time you run the build after its date. Running the build again whenever you add
  your next post is enough.

To use a different time for one post, add `"publish_at": "2027-07-04T07:00:00+03:00"` to its
entry (use `+03:00` in Israel summer time). To change the default, edit `PUBLISH_TIME` in
`build.py`. To see the site as it will look at another moment, run for example
`BLOG_NOW=2026-12-20T06:00:00+00:00 python _blog/build.py`, then run a normal build before
you push.

This is a display rule, not access control: the page and its text are public from the
moment you push, for anyone who has the address or reads the page source.

## Images

Put images in `blog/images/`. Prefer WebP or JPEG under about 200 KB. Write a real `alt` text.
The build adds lazy loading to every image except the first one in a post.

## Header and footer

`build.py` also writes `components/header.html` and `components/footer.html` from its
`HEADER` and `FOOTER` templates, so the blog and the rest of the site share one
header and one footer. After changing them, run `python _tools/prerender.py` too
(see `_tools/README.md`).
