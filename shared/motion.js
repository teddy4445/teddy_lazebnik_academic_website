// All active illustrations follow the system motion setting.
(() => {
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  let paused = reduced.matches;
  const listeners = new Set();
  let last = 0, elapsed = 0, id = 0;
  function frame(now) {
    id = 0;
    if (document.hidden) return;
    if (last && !paused && now-last < 14) {schedule(); return;}
    const dt = last && !paused ? Math.min(.055,(now-last)/1000) : 0;
    elapsed += dt;
    last = now;
    for (const draw of listeners) draw(elapsed,dt,paused);
    if (!paused && listeners.size) schedule();
  }
  function schedule() { if (!id) id = requestAnimationFrame(frame); }
  function sync() {
    document.documentElement.dataset.paused = String(paused);
    last=0; schedule();
  }
  reduced.addEventListener('change', event => {
    paused = event.matches;
    sync();
  });
  document.addEventListener('visibilitychange',()=>{last=0;if(document.hidden) {cancelAnimationFrame(id);id=0} else schedule()});
  addEventListener('pageshow', sync);
  window.TLMotion = {
    add(draw){listeners.add(draw);schedule();return ()=>listeners.delete(draw)},
    redraw:schedule,
    get paused(){return paused}
  };
  sync();
})();

// Keep directory links usable when opening the downloaded site without a server.
if (location.protocol === 'file:') {
  document.querySelectorAll('a[href]').forEach(link => {
    const href=link.getAttribute('href');
    if (/^(?:\.\.?\/)+(?:business\/|academia\/)?(?:[?#].*)?$|^(?:business|academia)\/(?:[?#].*)?$/.test(href)) {
      link.setAttribute('href',href.replace(/\/(?=[?#]|$)/,'/index.html'));
    }
  });
}
