# Teddy Lazebnik · GitHub Pages

Extract the ZIP and open [index.html](index.html). The site runs as static HTML, JavaScript and CSS. For a local server, run `python -m http.server 8000` in this folder and open [localhost](http://localhost:8000/).

## Publishing

1. Extract this archive, then put its contents at the root of your GitHub Pages publishing branch. Keep the existing CNAME and all unrelated resources. The entrance, Industry and Academia are in one repository. ACML stays separate.
2. When upgrading, replace the old course-page.html and academia/course-page.html with the two redirect files in this package. Replace the contents of academia/courses/ and remove the obsolete v5 course redirects from courses/. Check that an older course generator or access page cannot overwrite these files. The four courses and their downloads are public.
3. Commit with Git or GitHub Desktop. The two podcasts and the video are large files, so use Git to include them. The largest file is about 51 MiB. Push the extracted files, including .nojekyll, to the publishing branch.
4. Set GitHub Pages to deploy from the root of that branch. Test Home, both sites, the course links and a blog post. The sitemap targets teddylazebnik.com. Run the refresh described below before publishing if any scheduled release date has passed.

## Editing

| File | What to change |
| --- | --- |
| [index.html](index.html) and [home](home/) | Desktop and phone introductions, the split layout, both buttons and animated curves. |
| [business](business/) | Industry homepage, three role pages, origami artwork and navigation. |
| [Portfolio](business/portfolio.html) | Four advisory appointments and three stealth investments. Edit the logo files in [logos](business/logos/). |
| [Industry](business/industry.html) | Career timeline with small company marks. The former writing page redirects here. |
| [academia/index.html](academia/index.html) | Profile, biography, office details, CV, social links and seven inline SVG illustrations in the research interests section. |
| [academia/profile.css](academia/profile.css) and [profile.js](academia/profile.js) | The portrait, animated sphere and four small ink drawings. |
| [academia/work-with-me.html](academia/work-with-me.html) | Collaboration and supervision guidance as one continuous article with direct links to both audiences. |
| [academia/blog.html](academia/blog.html) and [blog](academia/blog/) | Blog listings and full posts. The three latest released posts also appear on the academic homepage. |
| [academia/courses.html](academia/courses.html) and [courses](academia/courses/) | Course offerings and public course materials. |
| [academia/academia.css](academia/academia.css), [archive.css](academia/archive.css) and [academia.js](academia/academia.js) | Navigation styles, page layouts, release dates, course tabs, filters and search. |
| [shared](shared/) | Local fonts, animation preferences, accessibility and shared page styles. |

See [the academic site map](Academic_Site_Map.md) for redirects and linked destinations. The academic navigation is embedded in each page, with relative paths for nested posts and courses. The academic wordmark returns to the academic homepage.

## Course and portfolio maintenance

The course archive contains two Haifa offerings (2026 and 2027) and two Jönköping offerings (2025 and 2026). Edit the public HTML and local resources under files/. In the Haifa modules, the Zoom resources point directly to lesson recording shares. Only include recording links intended for the site’s audience. Keep meeting invitations and access codes outside the repository. Each resource has an icon, a title and an optional short note. A new course needs an entry in the catalogue, a page, a route in both course-page.html files if it has a legacy ID, and a refreshed search index. When retiring announcements, remove both the Updates navigation link and its matching section.

The 2026 Jönköping source listed two assessment schemes. Both Jönköping pages link to the official syllabus and the university-specific assignment files. The legacy 2025 course URL opens General when it requests discontinued announcements.

To release an investment name, replace the matching sector label and Stealth marker in the investments list. The advisory artwork comes from [Wizplay](https://www.wizplay.io/), [Ageera](https://ageera.com/) and [Aiode](https://aiode.com/). Flow Logistics AI currently uses styled text. To add its official artwork, save the logo under business/logos and replace the flow-type element in portfolio.html with an image and descriptive alt text.

The Industry page follows the supplied LinkedIn profile. The public title for Skana Robotics is Head of AI. The small logos come from Celato.AI, Skana Robotics and Taranis, the DnC-algo profile on Clutch and Ring Ad Ring on LinkedIn. ViaeAI and WingSourcing use initials pending brand assets. The Celato.AI example uses fictional counts in celato.html. The browser computes the rate in business.js.

## Refreshing search and publishing posts

The repository is ready to serve as static files. Visitors and GitHub Pages do not need Python. Use Python 3.10 or newer for the following maintenance commands.

1. Copy a published article in `academia/blog/` and its listing in `academia/blog.html`. Update the filename, title, description, heading, date in both the visible text and the `datetime` attributes, byline, summary, reading time, body and related links. Keep the listing in reverse date order.
2. For a new post with a custom sharing image, use `blog/images/og/post-N.jpg`, where N matches the article number. The existing cards measure 1200 × 630 pixels. Other posts use the default blog card.
3. Run the refresh from the repository root. Install Beautiful Soup once per local Python environment.

```sh
python -m pip install beautifulsoup4
python tools/refresh.py
```

4. Review and commit the updated HTML, search index, XML and text files along with your content changes. The refresh script never pushes to GitHub.

Scheduled posts can appear in the browser on their release date. Run the refresh and redeploy on or after that date to update the static HTML, article markup, sitemap, RSS feed and AI directories. Until then, the generated HTML for a scheduled post retains its noindex tag. Check the three scheduled dates in December 2026 before the first production deployment. Client-side scheduling only changes visibility. Keep confidential drafts outside the published files.

## Search and sharing

The public address is https://teddylazebnik.com/. The Industry site retains the `business/` directory to preserve existing URLs. The two section roots have canonical directory URLs. Existing article addresses redirect to their new locations under `academia/blog/`. Publications point directly to the external ACML catalogue. The separate laboratory site is outside this repository.

- Edit the page title, description, heading and content in each HTML file. Edit shared profile identifiers, organization links and page labels in `tools/sitemap.py`. The generated metadata block in each page is replaced on refresh.
- The refresh rebuilds the search index and recent posts, absolute canonical URLs, JSON-LD, Open Graph and social cards, `sitemap.xml`, `feed.xml`, `llms.txt` and `llm.txt`. It checks that every public page can be reached from the homepage using ordinary links, that the feed agrees with published posts and that local assets and anchors resolve.
- The root `robots.txt` retains the original exclusions for teaching downloads. If you change the domain, also update the domain in the SEO generator, the SEO check and the sitemap location in `robots.txt`. Crawling rules do not restrict access to a file.
- No Google Analytics or Google Tag Manager identifier was found in the original site’s sitemap pages, shared components or scripts on 12 December 2026. No tracking code is installed.
- The split entrance loads small display fonts from `home/`. Their licenses are included with the full fonts in `shared/fonts/`. The local fonts and photography work without a third-party font service. Some older articles use external figures or MathJax.
- After deploying on your own domain, verify the domain and submit [sitemap.xml](https://teddylazebnik.com/sitemap.xml) in [Google Search Console](https://search.google.com/search-console). Check the homepage, an article and a course in [Rich Results Test](https://search.google.com/test/rich-results) and [PageSpeed Insights](https://pagespeed.web.dev/). Use the public URLs for these checks.

