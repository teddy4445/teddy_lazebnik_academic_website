"""Regenerate the static search index from rendered academic HTML. Requires beautifulsoup4."""
import json,sys
from pathlib import Path
from bs4 import BeautifulSoup
root=Path(sys.argv[1] if len(sys.argv)>1 else Path(__file__).resolve().parents[1])/'academia'
rows=[]
def plain(e): return ' '.join(e.get_text(' ',strip=True).split()) if e else ''
def add(title,category,path,section,at=None):
 rows.append(dict(title=title,category=category,url=path,body=plain(section),at=at))
def content(path):
 return BeautifulSoup((root/path).read_text(encoding='utf8'),'html.parser').main
for path in ['index.html','work-with-me.html','courses.html','blog.html']:
 s=content(path)
 if path=='index.html':
  add('Teddy Lazebnik','Home',path,s.select_one('.profile-copy'))
  add('Biography and office hours','Home',path+'#Biography',s.select_one('#Biography'))
  for area in s.select('.research-grid article'):
   add(plain(area.h3),'Research interests',path+'#'+area['id'],area.p)
 elif path=='work-with-me.html':
  for group in s.select('.guidance section'):
   add(group.h2.get_text(strip=True),'Work with me',path+'#'+group['id'],group.p)
   for section in group.select('.topic'):
    add(plain(section.h3),'Work with me',path+'#'+section['id'],section)
 elif path=='courses.html':
  for v in s.select('.offering'):
   url=v.h3.a['href']
   label=plain(v.h3)+' · '+v['data-institution']+' '+v['data-year']
   if v.get('data-code'):label+=' · '+v['data-code']
   if url.startswith('https:'):add(label,'Course',url,v)
   else:
    for z in content(url).select('.pane'):add(label+' · '+z['id'],'Course',url+'?section='+z['id'],z)
 else:
  for v in s.select('.post-preview'):
   url=v.h3.a['href']
   add(plain(v.h3),'Blog',url,content(url).select_one('.article-body'),v.get('data-publish-at'))
(root/'search-index.js').write_text('window.academicIndex='+json.dumps(rows,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')+';\n',encoding='utf8')
print('Search index',len(rows),'entries')

# Keep the three newest public posts plus pending releases on the homepage.
# The site filters the release dates at run time, including after a deployment.
import re
from html import escape
from datetime import datetime,timezone
html=(root/'index.html').read_text(encoding='utf8')
block=re.search(r'(<div class="latest-list">\s*\n)(.*?)(        </div>)',html,re.S)
if not block:raise ValueError("Homepage post list missing")
icon=re.search(r'<svg class="line-arrow".*?</svg>',html,re.S)[0]
posts=content('blog.html').select('article.post-preview')
posts.sort(key=lambda x:x.time['datetime'],reverse=True)
entries=[]
released=0
for post in posts:
 url=escape(post.h3.a["href"],quote=True)
 at=post.get('data-publish-at')
 dated=(' data-publish-at="'+escape(at,quote=True)+'" hidden') if at and datetime.fromisoformat(at)>datetime.now(timezone.utc) else ''
 entries.append(f'<a href="{url}"{dated}>{post.time}<span>{post.h3.a.decode_contents()}</span>{icon}</a>\n')
 if not at or datetime.fromisoformat(at)<=datetime.now(timezone.utc):released+=1
 if released==3:break
html=html[:block.start(2)]+''.join(entries)+html[block.end(2):]
(root/'index.html').write_text(html,encoding='utf8')
print('Homepage list refreshed')
