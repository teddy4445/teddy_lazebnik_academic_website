"""Check generated pages, local assets, URL fragments, archive links and the local search index."""
from html.parser import HTMLParser
from pathlib import Path
import sys,re,json
from urllib.parse import urlsplit,unquote,parse_qs

root=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parents[1]
pub='https://acml.teddylazebnik.com/publications.html'
refs=[]
ids={}
errors=[]
pages=[p for p in root.glob('*.html') if p.name not in ('medical-nanorobots-in-the-blood.html','project-stracture.html')]
for k in ['business','academia','blog','courses']:
    pages.extend((root/k).rglob('*.html'))
class Links(HTMLParser):
    def handle_starttag(self, tag, attrs):
        fields=dict(attrs)
        if 'id' in fields:
            n=fields['id']
            if n in ids[src]:errors.append(f'{src.name} repeats id {n}')
            ids[src].add(n)
        for key in ('src','href','action'):
            if key in fields:refs.append((src,fields[key]))
for src in pages:
    ids[src]=set()
    html=src.read_text(encoding='utf-8')
    if '<main' in html and 'academia' in src.relative_to(root).parts and pub not in html:
        errors.append('Missing ACML publications URL at '+str(src))
    Links().feed(html)
for sub in ['shared','home','business','academia']:
    for src in (root/sub).glob('*.css'):
        for u in re.findall(r'url\(([^)]+)\)',src.read_text(encoding='utf-8')):refs.append((src,u.strip(chr(34)+chr(39))))
idx=(root/'academia/search-index.js').read_text(encoding='utf8')
docs=json.loads(idx.split('=',1)[-1].strip().removesuffix(';'))
for doc in docs:refs.append((root/'academia/search.html',doc['url']))
for src,url in refs:
    parts=urlsplit(url)
    if parts.path.endswith('publications.html') and url!=pub:errors.append(f'Obsolete publication URL in {src.name}')
    if parts.scheme in ('mailto','https','http','data'):continue
    dest=(root/unquote(parts.path).lstrip('/')).resolve() if parts.path.startswith('/') else ((src.parent/unquote(parts.path)).resolve() if parts.path else src)
    if dest.is_dir():dest=dest/'index.html'
    section=parse_qs(parts.query).get('section',[None])[0]
    if not dest.is_relative_to(root) or not dest.is_file() or (dest in ids and ((parts.fragment and unquote(parts.fragment) not in ids[dest]) or (section and section not in ids[dest]))):
        errors.append(f'{src.relative_to(root)} => {url}')
if (root/'academia/publications.html').exists():errors.append('Local academic publication list found')
if errors:raise SystemExit('\n'.join(errors))
print(f'{len(ids)} HTML files, {len(refs)} references and {len(docs)} search results checked. Local links and sections resolve.')
