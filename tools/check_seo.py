"""Verify public metadata, on-site crawl paths, structured data and generated feeds."""
import json
from datetime import datetime,timezone
from pathlib import Path
from urllib.parse import urljoin,urlsplit
from urllib.robotparser import RobotFileParser
from xml.etree import ElementTree as ET
from collections import Counter
import sys

# Pages outside the v9 site: download archive, maintenance tools and independent legacy apps.
# The generators never rewrite or index them, and the checks leave them alone.
OUT_OF_SCOPE_DIRS=('files/','tools/','coronavirus-sir-simulation/')
OUT_OF_SCOPE_PAGES={'medical-nanorobots-in-the-blood.html','project-stracture.html'}
def in_scope(rel):
    return (not rel.startswith(OUT_OF_SCOPE_DIRS) and rel not in OUT_OF_SCOPE_PAGES
            and not any(part.startswith(('.','_')) for part in rel.split('/')))
from bs4 import BeautifulSoup

root=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parents[1]
origin='https://teddylazebnik.com/'
now=datetime.now(timezone.utc)
sitemap=ET.parse(root/'sitemap.xml')
locations=[a.text for a in sitemap.iterfind('.//{*}loc')]
public=set(locations)
assert len(public)==len(locations) and origin in public
assert all(u.startswith(origin) and not any(i in u for i in ['?','#','index.html']) for u in public)
bot=RobotFileParser()
bot.parse((root/'robots.txt').read_text().splitlines())
assert bot.site_maps()==[origin+'sitemap.xml']
assert (root/'llm.txt').read_bytes()==(root/'llms.txt').read_bytes()==(root/'llm-full.txt').read_bytes()
assert (root/'blog/feed.xml').read_bytes()==(root/'feed.xml').read_bytes()
rss=ET.parse(root/'feed.xml').findall('./channel/item')
def one(doc,selector):
    tags=doc.select(selector)
    assert len(tags)==1,(page,selector,len(tags))
    return tags[0]
def local(url):
    key=urlsplit(url).path.lstrip('/')
    return root/key/'index.html' if not key or key.endswith('/') else root/key
def plain(el):
    return ' '.join(el.get_text(' ',strip=True).split())
pages=set()
articles={}
crawl={}
titles=set()
descs=set()
images=0
for f in sorted(root.rglob('*.html')):
    page=f.relative_to(root).as_posix()
    if not in_scope(page):continue
    d=BeautifulSoup(f.read_text(encoding='utf8'),'html.parser')
    if page=='404.html':
        assert 'noindex' in one(d,'meta[name=robots]')['content']
        continue
    can=one(d,'link[rel=canonical]')['href']
    if not d.main:
        assert can.startswith('https://') and (not can.startswith(origin) or local(can).is_file()),(page,can)
        assert 'http-equiv="refresh"' in str(d) or 'location.replace' in str(d)
        continue
    assert local(can)==f and can.startswith(origin) and '#' not in can and '?' not in can,(page,can)
    indexed='noindex' not in one(d,'meta[name=robots]')['content']
    assert indexed==(can in public),page
    future=d.select_one('.post[data-publish-at]')
    later=future is not None and datetime.fromisoformat(future['data-publish-at'])>now
    assert (not indexed)==(later or page=='academia/search.html'),page
    if not indexed:continue
    assert bot.can_fetch('Googlebot',can)
    assert can not in pages
    pages.add(can)
    one(d,'meta[name=viewport]')
    one(d,'meta[name=author]')
    heading=plain(one(d,'h1'))
    title=plain(one(d,'title'))
    desc=one(d,'meta[name=description]')['content']
    assert title and desc and title not in titles and desc not in descs,page
    titles.add(title);descs.add(desc)
    for key,val in [('title',title),('description',desc),('url',can)]:
        assert one(d,f'meta[property="og:{key}"]')['content']==val,page
    pic=one(d,'meta[property="og:image"]')['content']
    assert local(pic).is_file() and bot.can_fetch('Googlebot-Image',pic)
    assert one(d,'meta[name="twitter:image"]')['content']==pic
    assert one(d,'meta[name="twitter:card"]')['content'].startswith('summary')
    data=json.loads(one(d,'script[type="application/ld+json"]').string)
    assert data['@context']=='https://schema.org'
    graph={e['@id']:e for e in data['@graph']}
    webpage=graph[can+'#page']
    assert webpage['url']==can and webpage['name']==title and webpage['description']==desc
    assert graph[origin+'#website']['url']==origin and graph[origin+'#person']['name']=='Teddy Lazebnik'
    assert 'zoom.us/' not in str(data)
    if can!=origin:
        crumbs=graph[can+'#breadcrumbs']['itemListElement']
        assert [v['position'] for v in crumbs]==list(range(1,len(crumbs)+1))
        assert all(e['item'] in public for e in crumbs) and crumbs[-1]['item']==can
    if page.startswith('academia/blog/'):
        e=graph[can+'#article']
        assert e['headline']==heading and e['author']['@id']==origin+'#person'
        assert one(d,'.post .intro time')['datetime']==e['datePublished'][:10]
        assert local(e['image']).is_file()
        articles[can]=heading
    if page.startswith('academia/courses/'):
        assert graph[can+'#course']['provider']['name'] in ['University of Haifa','Jönköping University']
    for im in d.select('img'):
        assert 'alt' in im.attrs and int(im['width']) and int(im['height']),page
        images+=1
    crawl[can]={urljoin(can,a['href']).split('?')[0].split('#')[0] for a in d.select('a[href]') if not a.find_parent(hidden=True)}
assert pages==public
reachable={origin}
while True:
    found=reachable | ({dest for url in reachable for dest in crawl[url]} & pages)
    if found==reachable:break
    reachable=found
assert reachable==pages,sorted(pages-reachable)
assert len(rss)==len(articles)
assert {e.findtext('link'):e.findtext('title')for e in rss}==articles
assert all(k not in (root/f).read_text()for k in ['zoom.us/','?pwd='] for f in ['llms.txt','feed.xml','sitemap.xml','blog/feed.xml'])
print(f'{len(public)} unique crawlable pages, {len(articles)} published articles, {images} sized images. Canonicals, JSON-LD, sharing metadata, access rules and feeds passed.')
