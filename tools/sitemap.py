"""Build static search and social metadata, XML sitemap, RSS and both AI directories.

Run from the repository root with Python 3.10+ and beautifulsoup4 installed.
Public links deliberately use the custom domain, even when previewed elsewhere.
"""
import html
import json
import re
import sys
from datetime import datetime, timezone
from email.utils import format_datetime
from pathlib import Path
from urllib.parse import urljoin, urlsplit
import xml.etree.ElementTree as ET
from bs4 import BeautifulSoup

ROOT = Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parents[1]
SITE = "https://teddylazebnik.com/"
LAB = "https://acml.teddylazebnik.com/"
NOW = datetime.now(timezone.utc)
PERSON = SITE+"#person"
SITE_ID = SITE+"#website"
BLOG = "academia/blog.html"
SEARCH = "academia/search.html"
PORTRAIT = SITE+"shared/teddy.png"
PORTRAIT_ALT = "Teddy Lazebnik"
BLOG_IMG = "blog/images/og/default.jpg"
FEED = SITE+"feed.xml"
NAME = "Teddy Lazebnik"
PROFILE_LINKS = [
    ("ORCID", "https://orcid.org/0000-0002-7851-8147"),
    ("Google Scholar", "https://scholar.google.com/citations?user=7Kl5lGYAAAAJ&hl=en"),
    ("University of Haifa", "https://cris.haifa.ac.il/en/persons/teddy-lazebnik/"),
    ("Jönköping University", "https://ju.se/en/personinfo/staff/teddy-lazebnik.html"),
    ("LinkedIn", "https://www.linkedin.com/in/teddy-lazebnik/"),
    ("GitHub", "https://github.com/teddy4445"),
]
LABELS = {
    "index.html":"Teddy Lazebnik", "business/index.html":"Industry",
    "business/founders.html":"Investing and advisory", "business/celato.html":"Celato.AI",
    "business/skana.html":"Skana Robotics", "business/portfolio.html":"Portfolio",
    "business/industry.html":"Industry experience", "academia/index.html":"Academia",
    "academia/work-with-me.html":"Work with me", "academia/courses.html":"Courses",
    BLOG:"Blog", SEARCH:"Search",
}
SUBJECTS = ["Biomathematics","Epidemiological models","Socio-economic policy optimization",
            "Meta machine learning","Scientometrics","AI for animals"]
START, END = "<!-- site metadata -->", "<!-- /site metadata -->"
escape = html.escape

# Pages outside the v9 site: download archive, maintenance tools and independent legacy apps.
# The generators never rewrite or index them, and the checks leave them alone.
OUT_OF_SCOPE_DIRS=('files/','tools/','coronavirus-sir-simulation/')
OUT_OF_SCOPE_PAGES={'medical-nanorobots-in-the-blood.html','project-stracture.html'}
def in_scope(rel):
    return (not rel.startswith(OUT_OF_SCOPE_DIRS) and rel not in OUT_OF_SCOPE_PAGES
            and not any(part.startswith(('.','_')) for part in rel.split('/')))

def absolute(path):
    return urljoin(SITE,path.removesuffix('index.html') if path=='index.html' or path.endswith('/index.html') else path)

def text(element):
    return ' '.join(element.get_text(" ",strip=True).split())

def ref(identifier):
    return {"@id":identifier}

def serialize(data):
    # A title containing a literal HTML closing tag must never close the script element.
    return json.dumps(data,ensure_ascii=False,separators=(",",":"),allow_nan=False).replace("<","\\u003c")

def info(tag, **attrs):
    return "<"+tag+" "+" ".join(f'{k}="{escape(str(v))}"' for k,v in attrs.items())+">"

def canonical_redirect(path,source):
    """Retain the original in-browser redirect, including query parameters and fragments."""
    if "location.replace" not in source and 'http-equiv="refresh"' not in source:return
    doc=BeautifulSoup(source,"html.parser")
    current=doc.find("link",rel="canonical")
    dest=doc.find("a",href=True)
    if not dest:return
    target=dest['href']
    link=urljoin(absolute(path),target).split('#')[0].split('?')[0]
    if link.startswith(SITE):link=absolute(link[len(SITE):])
    tag=info("link",rel="canonical",href=link)
    if current:source=re.sub(r'<link rel="canonical"[^>]*>',lambda m:tag,source,count=1)
    else:source=source.replace("</head>",tag+"</head>")
    # Dynamic course routes must select the course from the original query first.
    if Path(path).name not in ('course-page.html','search.html','research.html'):
        source=source.replace('<meta name="robots" content="noindex">','')
        if "location.replace" in source:
            source=re.sub(r'<noscript><meta http-equiv="refresh"[^>]+></noscript>','',source)
            if 'http-equiv="refresh"' not in source:
                refresh='<meta http-equiv="refresh" content="0;url='+escape(target)+'">'
                source=source.replace("</head>",refresh+"</head>")
    if 'name="viewport"' not in source:
        source=source.replace('<meta charset="utf-8">','<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">')
    (ROOT/path).write_text(source,encoding='utf8')

def parse_pages():
    paths=sorted(p for p in (f.relative_to(ROOT).as_posix() for f in ROOT.rglob("*.html")) if in_scope(p))
    records={}
    for path in paths:
        source=(ROOT/path).read_text(encoding="utf8")
        source=re.sub(r'\n? *'+re.escape(START)+r'.*?'+re.escape(END)+r'\n?', '\n',source,flags=re.S)
        if path=="404.html":continue
        if '<main' not in source:
            canonical_redirect(path,source)
            continue
        doc=BeautifulSoup(source,'html.parser')
        post=doc.select_one('.post[data-publish-at]')
        release=post.get('data-publish-at') if post else None
        draft=bool(release and datetime.fromisoformat(release)>NOW)
        # Once published, return the complete, visible post even to a client without JS.
        if release and not draft:
            source=re.sub(r'<section class="intro" data-until="[^"]*">.*?</section>','',source,flags=re.S)
            source=re.sub(r'(<div data-publish-at="[^"]+") hidden( class="post">)',r'\1\2',source)
        if path==BLOG:
            def show_due(match):
                return match[0] if datetime.fromisoformat(match[2])>NOW else match[0].replace(' hidden','')
            source=re.sub(r'(<article [^>]*data-publish-at=")([^"]+)" hidden>',show_due,source)
        source=re.sub(r'^[ \t]*<meta name="robots"[^>]*>\n?','',source,flags=re.M)
        title=text(doc.title)
        desc=doc.find('meta',attrs={'name':'description'})['content'].strip()
        article=path.startswith('academia/blog/')
        course=path.startswith('academia/courses/')
        name=LABELS.get(path) or text(doc.select_one('.post h1' if article else 'h1'))
        record=dict(source=source,title=title,desc=desc,article=article,course=course,
                    draft=draft,indexable=not draft and path!=SEARCH,name=name,url=absolute(path))
        if article:
            intro=doc.select_one('.post .intro')
            when=intro.select_one('time[datetime]')
            if not when:raise ValueError(f"Missing publication date in {path}")
            record['date']=release or when['datetime']
            if record['date'][:10]!=when['datetime']:raise ValueError(f"Check date in {path}")
            record["body_image"]=None
            for figure in doc.select('.article-body img[src]'):
                if not urlsplit(figure['src']).netloc:
                    record['body_image']=urljoin(absolute(path),figure['src'])
                    break
        if course:
            institution=text(doc.select_one('.course .eyebrow')).split('/')[-1].strip()
            year,semester,code,*_=map(str.strip,text(doc.select_one('.course .lead')).split('·'))
            record.update(provider=institution,year=year,code=code,semester=semester,
                          name=f"{name} · {institution} {year}")
        records[path]=record
    return records

def crumbs(path,r):
    parts=[("Home",SITE)]
    if path!='index.html':
        site=path.split('/')[0]+'/index.html'
        if site!=path:parts.append((LABELS[site],absolute(site)))
        for flag,parent in [('article',BLOG),('course','academia/courses.html')]:
            if r[flag]:parts.append((LABELS[parent],absolute(parent)))
        parts.append((r['name'],r['url']))
    return {'@type':'BreadcrumbList','@id':r['url']+'#breadcrumbs',
            'itemListElement':[{'@type':'ListItem','position':i,'name':n,'item':u}
                               for i,(n,u) in enumerate(parts,1)]}

def metadata(path,r,records):
    url=r['url']
    article=r['article']
    picture='shared/teddy.png'
    alt=PORTRAIT_ALT
    width=height=840
    if article or path==BLOG:
        specific='blog/images/og/post-'+Path(path).stem.removeprefix('blog-post-')+'.jpg'
        picture=specific if (ROOT/specific).is_file() else BLOG_IMG
        alt=r['name'] if picture!=BLOG_IMG else 'Teddy Lazebnik’s blog on mathematics, AI and academic life'
        width,height=1200,630
    image=absolute(picture)
    out=[START,info("link",rel="canonical",href=url),info("meta",name="author",content=NAME),
         info("meta",name="robots",content="index,follow,max-image-preview:large,max-snippet:-1,max-video-preview:-1"
              if r['indexable'] else 'noindex,follow'),
         info('link',rel='describedby',href=SITE+'llms.txt',type="text/plain")]
    if path=='index.html' or path.startswith("academia/"):
        out.append(info('link',rel='alternate',type='application/rss+xml',title=NAME+' · Blog',href=FEED))
    og={'og:type':'article' if article else 'website','og:site_name':NAME,'og:title':r['title'],
        'og:description':r['desc'],'og:url':url,'og:image':image,'og:image:width':width,'og:image:height':height,
        'og:image:alt':alt,'og:image:type':'image/png' if picture.endswith('png') else 'image/jpeg'}
    if article:og.update({'article:published_time':r['date'],'article:author':SITE})
    out.extend(info('meta',property=k,content=v) for k,v in og.items())
    out.extend(info('meta',name='twitter:'+k,content=v) for k,v in {
        'card':'summary_large_image' if width>height else 'summary','title':r['title'],
        'description':r['desc'],'image':image,'image:alt':alt}.items())
    person={'@type':'Person','@id':PERSON,'name':NAME,'url':SITE,'image':PORTRAIT}
    if path in ('index.html','academia/index.html','business/index.html'):
        person['sameAs']=[u for _,u in PROFILE_LINKS if not path.startswith('business/') or 'linkedin' in u or 'github' in u]
        if not path.startswith('business/'):
            person['jobTitle']='Assistant Professor'
            person.update(affiliation=[{'@type':'CollegeOrUniversity','name':n,'url':u}
                           for n,u in [('University of Haifa','https://www.haifa.ac.il/'),('Jönköping University','https://ju.se/')]]
                           +[{'@type':'ResearchOrganization','name':'Applied Computational Mathematics Laboratory','alternateName':'ACML','url':LAB}],
                          knowsAbout=SUBJECTS)
        if not path.startswith('academia/'):
            person['jobTitle']=([person['jobTitle']] if 'jobTitle' in person else [])+['CTO at Celato.AI','Head of AI at Skana Robotics']
            person.update(worksFor=[{'@type':'Organization','name':'Celato.AI','url':'https://celato.ai/'},
                                    {'@type':'Organization','name':'Skana Robotics','url':'https://www.skanarobotics.com/'}])
    website={'@type':'WebSite','@id':SITE_ID,'name':NAME,'url':SITE,'inLanguage':'en','publisher':ref(PERSON)}
    page={'@type':'WebPage','@id':url+'#page','url':url,'name':r['title'],'description':r['desc'],
          'isPartOf':ref(SITE_ID),'inLanguage':'en','author':ref(PERSON)}
    graph=[website,person,page]
    if path!='index.html':
        tree=crumbs(path,r)
        page['breadcrumb']=ref(tree['@id'])
        graph.append(tree)
    if path in ('index.html','business/index.html','academia/index.html','business/industry.html'):
        page['@type']='ProfilePage'
        page['mainEntity']=ref(PERSON)
    if article:
        entry={'@type':'BlogPosting','@id':url+'#article','url':url,'headline':r['name'],
               'description':r['desc'],'inLanguage':'en','author':ref(PERSON),'publisher':ref(PERSON),
               'mainEntityOfPage':ref(page['@id']),'isPartOf':ref(absolute(BLOG)+'#blog'),
               'datePublished':r['date'],'image':r['body_image'] or image}
        page['mainEntity']=ref(entry['@id'])
        graph.extend([{'@type':'Blog','@id':absolute(BLOG)+'#blog','name':'Teddy Lazebnik’s blog','url':absolute(BLOG)},entry])
    elif r['course']:
        course={'@type':'Course','@id':url+'#course','url':url,'name':r['name'],'description':r['desc'],
                'courseCode':r['code'],'provider':{'@type':'CollegeOrUniversity','name':r['provider']},
                'hasCourseInstance':{'@type':'CourseInstance','name':r['year']+' · '+r['semester'],'instructor':ref(PERSON)}}
        page['mainEntity']=ref(course['@id'])
        graph.append(course)
    elif path==BLOG:
        page['@type']='CollectionPage'
        page['mainEntity']=ref(url+'#blog')
        graph.append({'@type':'Blog','@id':url+'#blog','name':'Teddy Lazebnik’s blog','url':url,
                      'author':ref(PERSON),'description':r['desc'],'inLanguage':'en'})
    elif path=='academia/courses.html':
        page['@type']='CollectionPage'
        page['mainEntity']={'@type':'ItemList','itemListElement':[
            {'@type':'ListItem','position':i,'item':{'@type':'Course','name':c['name'],
              '@id':c['url']+'#course','url':c['url'],'description':c['desc'],
              'provider':{'@type':'CollegeOrUniversity','name':c['provider']}}}
            for i,c in enumerate(sorted([v for v in records.values() if v['course']],key=lambda c:c['year'],reverse=True),1)]}
    elif path==SEARCH:page['@type']='SearchResultsPage'
    elif path=='business/portfolio.html':page['@type']='CollectionPage'
    if not r['draft']:
        out.append('<script type="application/ld+json">'+serialize({'@context':'https://schema.org','@graph':graph})+'</script>')
    out.append(END)
    return '\n '.join(out)

def save_xml(root,filename):
    ET.indent(root)
    ET.ElementTree(root).write(ROOT/filename,encoding='utf-8',xml_declaration=True)

def directories(records):
    urls=ET.Element("urlset",xmlns='http://www.sitemaps.org/schemas/sitemap/0.9')
    for r in sorted(records.values(),key=lambda x:x['url']):
        if r['indexable']:ET.SubElement(ET.SubElement(urls,"url"),"loc").text=r["url"]
    save_xml(urls,'sitemap.xml')
    articles=sorted((r for r in records.values() if r['article'] and r['indexable']),key=lambda r:r['date'],reverse=True)
    root=ET.Element("rss",version='2.0',**{'xmlns:atom':'http://www.w3.org/2005/Atom'})
    channel=ET.SubElement(root,"channel")
    ET.SubElement(channel,"title").text=NAME+" · Blog"
    ET.SubElement(channel,"link").text=absolute(BLOG)
    ET.SubElement(channel,"description").text=records[BLOG]['desc']
    ET.SubElement(channel,"language").text="en"
    ET.SubElement(channel,'atom:link',href=FEED,rel='self',type='application/rss+xml')
    for article in articles:
        item=ET.SubElement(channel,'item')
        for prop,key in [('title','name'),('description','desc'),('link','url'),('guid','url')]:
            ET.SubElement(item,prop).text=article[key]
        when=datetime.fromisoformat(article['date'])
        if not when.tzinfo:when=when.replace(tzinfo=timezone.utc)
        ET.SubElement(item,'pubDate').text=format_datetime(when.astimezone(timezone.utc),usegmt=True)
    save_xml(root,"feed.xml")
    # Subscribers of the original feed address keep receiving the same feed.
    (ROOT/'blog').mkdir(exist_ok=True)
    (ROOT/'blog/feed.xml').write_bytes((ROOT/'feed.xml').read_bytes())
    def listing(r):
        name=r['name'].replace('[','(').replace(']',')')
        return f"- [{name}]({r['url']}) – {r['desc']}"
    lines=['# '+NAME,'','> '+records['index.html']['desc'],'',
           f'Official personal site at {SITE} The Applied Computational Mathematics Laboratory (ACML) maintains its own website and publication list.',
           '',"## Industry",'']
    lines.extend(listing(records[k]) for k in LABELS if k.startswith("business/"))
    lines.extend(['','## Academia',''])
    lines.extend(listing(records[k]) for k in LABELS if k.startswith("academia/") and k!=SEARCH)
    lines.extend([f'- [ACML]({LAB})',f'- [Publications]({LAB}publications.html)','',"## Courses",''])
    lines.extend(listing(r) for r in records.values() if r['course'])
    lines.extend(['','## Recent articles',''])
    lines.extend(listing(r) for r in articles[:8])
    lines.extend(['','## Profiles',''])
    lines.extend(f'- [{label}]({link})'for label,link in PROFILE_LINKS)
    lines.extend(['','## Optional','',f'- [Complete article feed]({FEED})',f'- [Sitemap]({SITE}sitemap.xml)',''])
    for name in ["llms.txt","llm.txt","llm-full.txt"]:(ROOT/name).write_text('\n'.join(lines),encoding="utf-8")
    print(f'{len(urls)} canonical pages, {len(articles)} RSS articles, {sum(v["draft"] for v in records.values())} upcoming posts')

if __name__=='__main__':
    records=parse_pages()
    for path,r in records.items():
        src=r['source'].replace('</head>',' '+metadata(path,r,records)+'\n</head>',1)
        (ROOT/path).write_text(src,encoding='utf8')
    directories(records)
