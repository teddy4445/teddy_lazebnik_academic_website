(() => {
  const picks=[...document.querySelectorAll('.work-picks a')];
  const stories=[...document.querySelectorAll('.work-story')];
  const stage=document.querySelector('.work-stage');
  const art=[...document.querySelectorAll('.sculpture')];
  let current=0;
  const show=(index,keyboard=false)=>{
    current=(index+picks.length)%picks.length;
    document.body.dataset.work=stories[current].id;
    stories.forEach((story,i)=>{
      const active=i===current;
      story.classList.toggle('current',active);
      story.inert=!active;
      story.setAttribute('aria-hidden',String(!active));
      picks[i].setAttribute('aria-selected',String(active));
      picks[i].tabIndex=active?0:-1;
    });
    if(keyboard)picks[current].focus({preventScroll:true});
    window.TLMotion.redraw();
  };
  if(stage){
    // Without JavaScript the three controls remain ordinary links to the three roles.
    const bar=document.querySelector('.work-picks');
    bar.setAttribute('role','tablist');
    let hover;
    picks.forEach((tab,i)=>{
      tab.setAttribute('role','tab');
      tab.setAttribute('aria-controls',stories[i].id);
      stories[i].setAttribute('role','tabpanel');
      stories[i].setAttribute('aria-labelledby',tab.id);
      tab.addEventListener('click',e=>{
        if(e.ctrlKey||e.shiftKey||e.metaKey||e.altKey)return;
        e.preventDefault();clearTimeout(hover);show(i);
      });
      tab.addEventListener('pointerenter',e=>{
        if(e.pointerType!=='mouse'||stage.querySelector('.action:focus-visible'))return;
        clearTimeout(hover);hover=setTimeout(()=>show(i),120);
      });
      tab.addEventListener('pointerleave',()=>clearTimeout(hover));
      tab.addEventListener('keydown',e=>{
        const keys={ArrowLeft:i-1,ArrowRight:i+1,Home:0,End:picks.length-1,' ':i};
        if(!Object.hasOwn(keys,e.key))return;
        e.preventDefault();clearTimeout(hover);show(keys[e.key],true);
      });
    });
    show(Math.max(0,stories.findIndex(s=>s.id===location.hash.slice(1))));
    const turns=document.querySelector('.turns');
    turns.hidden=false;
    turns.querySelectorAll('button').forEach((b,j)=>b.addEventListener('click',()=>{
      show(current+(j?1:-1));
      document.getElementById('now-showing').textContent=stories[current].querySelector('h2').textContent;
    }));
    let start;
    stage.addEventListener('touchstart',e=>{start=e.touches[0]}, {passive:true});
    stage.addEventListener('touchend',e=>{
      if(!start)return;
      const end=e.changedTouches[0], dx=end.clientX-start.clientX;
      if(Math.abs(dx)>54&&Math.abs(dx)>1.7*Math.abs(end.clientY-start.clientY))show(current+(dx<0?1:-1));
      start=null;
    },{passive:true});
  }
  if(!art.length)return;
  // The photographic plate stays still. Only light moves along its actual folds.
  let px=.5,py=.5,x=.5,y=.5;
  const area=stage||document.querySelector('.hero');
  area.addEventListener('pointermove',e=>{
    const r=art[current].getBoundingClientRect();
    px=Math.max(.13,Math.min(.87,(e.clientX-r.left)/r.width));
    py=Math.max(.15,Math.min(.85,(e.clientY-r.top)/r.height));
  });
  area.addEventListener('pointerleave',()=>{px=py=.5});
  let inView=true;
  if ('IntersectionObserver' in window) {
    new IntersectionObserver(([entry])=>{inView=entry.isIntersecting}).observe(area);
  }
  const trace=document.querySelector('.tracer');
  const creases=art.map(el=>[...el.querySelectorAll('path')]);
  window.TLMotion.add((time,dt,paused)=>{
    if(paused||!inView)return;
    const factor=1-Math.exp(-6*dt);
    x+=(px-x)*factor;y+=(py-y)*factor;
    const sheet=art[current];
    if(trace)trace.style.strokeDashoffset=-time*4;
    sheet.style.setProperty('--sx',(100*x+9*Math.sin(.82*time))+'%');
    sheet.style.setProperty('--sy',(100*y+6*Math.cos(.62*time))+'%');
    creases[current].forEach((path,i)=>{
      path.style.strokeDashoffset=String(-time*(13+i*2)-i*32);
      path.style.opacity=String(.28+.45*Math.sin(time*.9+i)**2);
    });
  });
})();

// Example counts only. Nothing is collected or sent to a server.
(() => {
  const form = document.getElementById('pool');
  if (!form) return;
  const inputs = [...form.querySelectorAll('input')];
  const update = () => {
    const active = inputs.filter(el => el.checked);
    const total = active.reduce((n,el) => n + Number(el.dataset.total), 0);
    const count = active.reduce((n,el) => n + Number(el.dataset.count), 0);
    form.querySelector('output strong').textContent = total ? (100 * count/total).toFixed(2)+'%' : '—';
    form.querySelector('output span').textContent = total ? count+' readmissions / '+total+' discharges' : 'Select a hospital to calculate the rate.';
  };
  form.addEventListener('change',update);
  window.addEventListener('pageshow',update);
  update();
})();
