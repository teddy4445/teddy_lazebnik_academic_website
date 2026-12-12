(() => {
  document.documentElement.classList.add('js');
  const toggle = document.querySelector('.menu');
  const nav = document.querySelector('#section-nav');
  function setMenu(open) {
    toggle.setAttribute('aria-expanded',String(open));
    nav.classList.toggle('open',open);
  }
  toggle.addEventListener('click',()=>setMenu(!nav.classList.contains('open')));
  document.addEventListener('keydown',e=>{
    if(e.key==='Escape' && nav.classList.contains('open')){setMenu(false);toggle.focus()}
  });
  document.addEventListener('click',e=>{if(!toggle.contains(e.target))setMenu(false)});
  // Bind a local canvas to the shared motion preference, without importing the other site's code.
  window.sectionArt = draw => {
    const canvas=document.querySelector('.art canvas');
    if(!canvas)return;
    const ctx=canvas.getContext('2d');
    let w,h,active=true;
    new ResizeObserver(()=>{
      const s=Math.min(2,devicePixelRatio||1);
      w=canvas.clientWidth;h=canvas.clientHeight;
      canvas.width=w*s;canvas.height=h*s;ctx.setTransform(s,0,0,s,0,0);
      window.TLMotion.redraw();
    }).observe(canvas);
    new IntersectionObserver(([entry])=>{active=entry.isIntersecting;if(active)window.TLMotion.redraw()}).observe(canvas);
    window.TLMotion.add(time=>{
      if(active && w && h){ctx.clearRect(0,0,w,h);draw(ctx,w,h,time)}
    });
  };
})();
