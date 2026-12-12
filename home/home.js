// Each strand uses the same global coordinate at the seam. The two endpoints
// of a strand come together on hover, closing it into a rotating 3D curve.
(() => {
  'use strict';
  const TAU = Math.PI*2, sin=Math.sin, cos=Math.cos;
  const clamp = x => Math.max(0,Math.min(1,x));
  const mix = (a,b,t) => a+(b-a)*t;
  const smooth = x => x*x*(3-2*x);
  const panels = [...document.querySelectorAll('.portal')];
  const narrow = matchMedia('(max-width:760px)');
  const noHover = matchMedia('(hover:none)');
  const clock = window.TLMotion;
  const elements = [];
  function makePanel(link) {
    const canvas=link.querySelector('canvas'),ctx=canvas.getContext('2d');
    if(!ctx) return;
    const gold=link.dataset.shape==='knot';
    let w=0,h=0,count,steps,strokes;
    let inside=false,keyboard=false,pressed=false;
    let px=.5,py=.5,tx=.5,ty=.5,progress=0,energy=0,twist=0;
    const update=()=>link.classList.toggle('engaged',inside || keyboard || pressed);
    const point=e=>{
      const rect=link.getBoundingClientRect();
      tx=clamp((e.clientX-rect.left)/rect.width);
      ty=clamp((e.clientY-rect.top)/rect.height);
      link.style.setProperty('--x',tx*100+'%');
      link.style.setProperty('--y',ty*100+'%');
    };
    link.addEventListener('pointermove',e=>{
      if(e.pointerType==='touch') return;
      inside=true;point(e);update();
    });
    link.addEventListener('pointerenter',e=>{
      if(e.pointerType!=='touch'){inside=true;point(e);update()}
    });
    link.addEventListener('pointerleave',()=>{inside=false;tx=ty=.5;update()});
    link.addEventListener('pointerdown',e=>{point(e);pressed=true;update()});
    const release=()=>{pressed=false;update()};
    link.addEventListener('pointercancel',release);
    window.addEventListener('pointerup',release);
    link.addEventListener('focus',()=>{keyboard=link.matches(':focus-visible');update()});
    link.addEventListener('blur',()=>{keyboard=false;update()});
    window.addEventListener('pageshow',()=>{inside=keyboard=pressed=false;update()});
    let lastDraw=-1;
    function resize(){
      const rect=canvas.getBoundingClientRect();
      w=rect.width;h=rect.height;
      if(!w||!h) return;
      const dpr=Math.min(devicePixelRatio||1,2, Math.sqrt(2300000/(w*h)));
      canvas.width=Math.round(w*dpr);canvas.height=Math.round(h*dpr);
      ctx.setTransform(canvas.width/w,0,0,canvas.height/h,0,0);
      count=h<175?30:46;
      steps=h<175?112:Math.min(190,Math.max(116,Math.round(w/3.6)));
      strokes=Array.from({length:count},(_,i)=>{
        const u=i/(count-1);
        const gradient=ctx.createLinearGradient(0,0,w,0);
        const c1=gold?'#e37742':'#1746a4',c2=gold?'#ffc075':'#2260df',c3=gold?'#ffe0ad':'#78a9ff';
        gradient.addColorStop(0,gold?c1:c2);gradient.addColorStop(.28+u*.24,c3);
        gradient.addColorStop(.7+u*.1,c2);gradient.addColorStop(1,c1);
        return gradient;
      });
      lastDraw=-1;
      clock.redraw();
    }
    new ResizeObserver(resize).observe(canvas);
    resize();
    function draw(time,dt,paused) {
      if(!w||!h) return;
      if(!paused){
        // Touch visitors also see both forms without having to hold a link.
        const cycle=(time+(gold?0:6.5))%13;
        const demo=(noHover.matches || narrow.matches) && cycle>3 && cycle<6;
        const target=(inside||keyboard||pressed||demo)?1:0;
        const change=1-Math.exp(-dt*(target?5.1:4));
        progress+=change*(target-progress);
        if(Math.abs(target-progress)<.001)progress=target;
        px+=(tx-px)*(1-Math.exp(-dt*5.8));py+=(ty-py)*(1-Math.exp(-dt*5.8));
        energy+=(Number(pressed)-energy)*(1-Math.exp(-dt*13));
        twist+=dt*(.21+progress*.23);
      }
      // Keep pointer interaction fluid. Sample the slower idle wave at 30 fps.
      if(!paused && progress===0 && time>lastDraw && time-lastDraw<.031)return;
      lastDraw=time;
      ctx.clearRect(0,0,w,h);
      const morph=smooth(progress),drive=paused?0:energy;
      const clearance=narrow.matches?(gold?-.09:.09)*morph:0;
      const cx=w*(.5+clearance+.115*(px-.5)*morph),cy=h*(.505+.085*(py-.5)*morph);
      const a=twist+(px-.5)*1.05,b=.32*sin(time*.63)+(py-.38)*.7;
      const ca=cos(a),sa=sin(a),cb=cos(b),sb=sin(b);
      const rx=Math.min(w*.375,h*(gold ? .71 : .83))*(1-drive*.09);
      const ry=Math.min(h*.41,w*.33)*(1-drive*.09);
      const frequency=1+.115*sin(time*.59);
      const drift=.48*sin(time*.65),flow=.5*sin(time*.42);
      // All waves meet at x=0, including the hovering side's faint wake.
      const trail=.15*morph;
      const yaw=gold ? .38*sin(a) : .58*sin(a)+.48*(px-.5);
      const rot=gold ? 0 : .18*cos(a)+.24*(py-.5);
      const co=cos(rot),si=sin(rot),cyaw=cos(yaw),syaw=sin(yaw);
      for(let k=0;k<count;k++){
        const u=k/(count-1),v=2*u-1;
        const pen=strokes[k];
        const paths=new Path2D(),wake=trail>.012 && k%2===0?new Path2D():null;
        const local=a*.19+v*.42+time*.075;
        for(let i=0;i<=steps;i++){
          const t=i/steps, x=gold?t-1:t;
          const wave=(.185*sin(x*4.72+drift)+.067*v*cos(x*5.1+flow)
            +sin(Math.PI*x*.87)*(.262*sin(x*3.35*frequency+v*1.92-.55+flow)+v*.099));
          const wy=(.49+.475*Math.tanh(wave*2.42))*h;
          let xx=w*t,yy=wy;
          if(wake)wake.lineTo(xx,yy);
          if(morph>.0001) {
            const q=t*TAU;
            let X,Y,Z;
            if(gold) {
              // Projected trefoil. Adjacent strands are separate cross sections of its tube.
              const r=.67+.132*v*cos(3*q+local);
              const phase=3*q+.45*v+local;
              X=r*(sin(q)+1.98*sin(2*q))/2.58+.102*v*sin(phase);
              Y=r*(cos(q)-1.98*cos(2*q))/2.58+.102*v*cos(phase);
              Z=.39*sin(3*q)+.19*v;
            } else {
              // A family of twisted figure eights, with a continuous pass through the center.
              const phase=local+q*2;
              X=(.78+.105*v)*sin(q)+.087*v*sin(phase);
              Y=.70*sin(2*q+v*.5)+.13*v*cos(phase);
              Z=.41*cos(q)+.16*v;
            }
            const x1=gold?ca*X-sa*Y:X, y1=gold?sa*X+ca*Y:Y;
            const y2=y1*cb-Z*sb, z2=Z*cb+y1*sb;
            const x2=x1*cyaw+z2*syaw,depth=z2*cyaw-x1*syaw;
            const perspective=3.7/(3.7-depth);
            const nx=cx+rx*perspective*(x2*co-y2*si);
            const ny=cy+ry*perspective*(x2*si+y2*co);
            xx=mix(xx,nx,morph);
            // As the knot opens, let its ends extend beyond the canvas edges.
            const edge=2*t-1;
            xx+=w*.5*sin(Math.PI*morph)*edge**7;
            yy=mix(yy,ny,morph);
          }
          paths.lineTo(xx,yy);
        }
        ctx.strokeStyle=pen;
        ctx.lineWidth=(h<175 ? .8 : 1.06)*(k%7===0?1.35:1);
        ctx.globalAlpha=(gold ? .63 : .68)+.24*sin(u*4.4+time*.89)-morph*.05;
        ctx.stroke(paths);
        if(wake){ctx.globalAlpha=trail;ctx.stroke(wake)}
        // Specular dashes travel along the curve itself.
        if(k%8===2){
          const d=(time*(46+3*k)+k*131)%1850;
          ctx.setLineDash([2,5,17,1826]);ctx.lineDashOffset=gold?-d:d;
          ctx.strokeStyle=gold?'#fff6d5':'#143e9d';ctx.globalAlpha=.91;ctx.lineWidth=h<175?1.6:2.1;
          ctx.stroke(paths);ctx.setLineDash([]);
        }
      }
      ctx.globalAlpha=1;
    }
    elements.push(draw);
  }
  panels.forEach(makePanel);
  clock.add((time,dt,paused)=>elements.forEach(draw=>draw(time,dt,paused)));
})();
