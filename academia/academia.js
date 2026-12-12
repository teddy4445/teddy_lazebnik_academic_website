(() => {
  const all=(query,scope=document)=>Array.from(scope.querySelectorAll(query));
  const current=new URL(location.href);
  const live=date=>!date || Date.parse(date)<=Date.now();
  const normal=s=>s.normalize('NFKD').replace(/\p{M}/gu,'').toLowerCase().trim();
  const hasAll=(s,terms)=>terms.every(term=>s.includes(term));
  all('[data-publish-at]').forEach(n=>{n.hidden=!live(n.dataset.publishAt)});
  all('[data-until]').forEach(n=>{n.hidden=live(n.dataset.until)});
  if(document.querySelector('.post[data-publish-at]:not([hidden])'))document.querySelector('meta[name=robots][content^=noindex]')?.remove();

  // Keep the three most recent *released* articles on the profile.
  all('.latest-list a:not([hidden])').slice(3).forEach(a=>a.hidden=true);
  // Navigation uses the section names and URL parameters from the original website.
  const tabs=all('[data-pane]');
  const panes=all('.pane');
  function activate(scroll=false){
    if(!tabs.length)return;
    const target=document.getElementById(location.hash.slice(1));
    const id=target?.closest('.pane')?.id || new URL(location.href).searchParams.get('section');
    const index=Math.max(0,tabs.findIndex(t=>t.dataset.pane===id));
    panes.forEach((p,i)=>p.hidden=i!==index);
    tabs.forEach((t,i)=>i===index?t.setAttribute('aria-current','location'):t.removeAttribute('aria-current'));
    if(target?.matches('details'))target.open=true;
    if(target || scroll)requestAnimationFrame(()=>{
      (target||tabs[index].parentElement).scrollIntoView({block:'start'});
    });
  }
  tabs.forEach(tab=>tab.addEventListener('click',e=>{
    if(e.ctrlKey||e.metaKey||e.altKey||e.shiftKey)return;
    e.preventDefault();
    if(tab.href!==location.href)history.pushState(null,'',tab.href);
    activate(true);
  }));
  activate(current.searchParams.has("section"));
  addEventListener('popstate',()=>activate(true));
  addEventListener('hashchange',()=>activate());

  for(const form of all('form.filters,form.chips')){
    const group=form.parentElement;
    const rows=all('[data-item]',group).filter(el=>live(el.dataset.publishAt));
    const status=group.querySelector('.feedback');
    const groups=all('[data-group]',group);
    const corpus=rows.map(row=>normal(row.textContent+' '+Object.values(row.dataset).join(' ')));
    let choice='';
    const filter=()=>{
      const controls=new FormData(form);
      const terms=normal(controls.get('query')||'').split(/\s+/);
      let shown=0;
      rows.forEach((row,i)=>{
        const hit=hasAll(corpus[i],terms) && (!choice || row.dataset.topic===choice)
          && [...controls].every(([k,v])=>k==='query'||!v||row.dataset[k]===v);
        row.hidden=!hit;
        if(hit)shown++;
      });
      groups.forEach(node=>node.hidden=!node.querySelector('[data-item]:not([hidden])'));
      status.textContent=shown ? (shown===rows.length ? '' : 'Showing '+shown+' of '+rows.length) : 'No matches. Try a different term or reset the filters.';
      status.hidden=!status.textContent;
    };
    form.hidden=false;
    form.addEventListener('submit',e=>e.preventDefault());
    form.addEventListener('input',filter);
    form.addEventListener('change',filter);
    form.addEventListener('reset',()=>requestAnimationFrame(filter));
    all('[data-choice]',form).forEach(btn=>btn.addEventListener('click',()=>{
      choice=btn.dataset.choice;
      all('[data-choice]',form).forEach(b=>b.setAttribute('aria-pressed',String(b===btn)));
      filter();
    }));
    filter();
  }
  const search=document.querySelector('#site-search');
  if(!search)return;
  const input=search.elements.query;
  const output=document.getElementById('search-results');
  const message=document.getElementById('search-status');
  const list=window.academicIndex.filter(x=>live(x.at)).map(x=>({...x,key:normal(x.title),words:normal(x.title+' '+x.category+' '+x.body)}));
  const make=(tag,content,cls='')=>{
    const element=document.createElement(tag);element.textContent=content;element.className=cls;return element;
  };
  function display(){
    const q=normal(input.value);
    output.replaceChildren();
    if(!q){message.textContent='';return}
    const terms=q.split(/\s+/);
    const hits=list.filter(x=>hasAll(x.words,terms)).map(x=>({...x,
      score:Number(x.key.includes(q))*10+terms.reduce((m,t)=>m+Number(x.key.includes(t)),0)
    })).sort((a,b)=>b.score-a.score);
    message.textContent=hits.length===0?'No results. Try a shorter phrase or another keyword.':hits.length+(hits.length===1?' result':' results');
    for(const x of hits){
      const row=make('article','','entry result');
      const p=make('div','');
      const h=make('h2','');
      const a=make('a',x.title);a.href=x.url;h.append(a);p.append(h);
      const pos=Math.max(0,normal(x.body).indexOf(terms[0])-56);
      const snippet=(pos?'…':'')+x.body.slice(pos,pos+200)+(x.body.length>pos+200?'…':'');
      if(snippet)p.append(make('p',snippet));
      row.append(make('p',x.category,'eyebrow'),p);
      output.append(row);
    }
  }
  input.value=current.searchParams.get('query')||'';
  search.addEventListener('submit',e=>{
    e.preventDefault();
    const url=new URL(location.href);
    url.searchParams.set('query',input.value.trim());
    history.replaceState(null,'',url);
    display();
  });
  input.addEventListener('input',display);
  display();
})();

// Leave the complete module lists available when scripting is disabled.
(() => {
  const control = document.querySelector('#Modules .recording-filter');
  if (!control) return;
  const modules = [...document.querySelectorAll('#Modules details.module')];
  const other = document.querySelectorAll('#Modules .materials li:not([data-kind="zoom"])');
  const previous = new Set();
  function setFilter(enabled) {
    control.setAttribute('aria-pressed', String(enabled));
    for (const item of other) item.hidden = enabled;
    if (enabled) previous.clear();
    for (const section of modules) {
      if (enabled && section.open) previous.add(section);
      section.hidden = enabled && !section.querySelector('[data-kind="zoom"]');
      section.open = enabled || previous.has(section);
    }
  }
  control.parentElement.hidden = false;
  control.addEventListener('click', () => setFilter(control.getAttribute('aria-pressed') !== 'true'));
  window.addEventListener('hashchange', () => {
    if (location.hash.startsWith('#module-') && control.matches('[aria-pressed="true"]')) {
      setFilter(false);
      const section = document.getElementById(location.hash.slice(1));
      if (section?.matches('details.module')) section.open = true;
    }
  });
})();
