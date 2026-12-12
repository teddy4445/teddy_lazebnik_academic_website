// Orthographic projection of a gold-angle lattice. Rings and nodes revolve
// behind the stationary portrait. A pointer or a pause never moves the photo.
(() => {
  const area=document.querySelector('.constellation');
  const canvas=area.querySelector('canvas'), ctx=canvas.getContext('2d');
  const stamp=area.querySelector('.seal canvas'), ink=stamp.getContext('2d');
  const img=area.querySelector('.seal img'), motion=window.TLMotion;
  if(!ctx || !ink)return;
  const tau=Math.PI*2, {sin,cos}=Math;
  const nodes=Array.from({length:236},(_,i)=>{
    const y=1-(i+.5)/118, r=Math.sqrt(1-y*y), a=i*2.39996323;
    return [r*cos(a),y,r*sin(a)];
  });
  const links=[];
  nodes.forEach(([x,y,z],i)=>{
    for(let j=0;j<i;j++){
      const [a,b,c]=nodes[j];
      if((x-a)**2+(y-b)**2+(z-c)**2<.079)links.push([i,j]);
    }
  });
  let seen=true,size=0,x=0,y=0,px=0,py=0,changed=true;
  area.addEventListener('pointermove',e=>{
    const rect=area.getBoundingClientRect();
    px=(e.clientX-rect.left)/rect.width-.5;
    py=(e.clientY-rect.top)/rect.height-.5;
  });
  area.addEventListener('pointerleave',()=>{px=py=0});
  new IntersectionObserver(([e])=>{seen=e.isIntersecting;if(seen){changed=true;motion.redraw()}}).observe(area);
  new ResizeObserver(()=>{
    size=Math.min(1400,Math.round(canvas.getBoundingClientRect().width*Math.min(2,window.devicePixelRatio||1)));
    canvas.width=canvas.height=size;changed=true;motion.redraw();
  }).observe(area);
  function sphere(t){
    const A=t*.095+x*.36,B=.15+.26*cos(.18*t)+y*.38;
    const c=cos(A),s=sin(A),d=cos(B),e=sin(B);
    const points=nodes.map(([u,v,w])=>{
      const z=u*s+w*c;
      return [(.5+.44*(u*c-w*s))*size,(.5+.44*(v*d-z*e))*size,(1+v*e+z*d)/2];
    });
    ctx.clearRect(0,0,size,size);
    ctx.save();
    ctx.translate(size/2,size/2);
    ctx.strokeStyle='#dae8ff';ctx.lineWidth=size*.00125;
    for(let i=0;i<3;i++){
      const angle=[-.52,.68,1.69][i]+.13*sin(t*.18+i);
      ctx.rotate(angle);ctx.globalAlpha=.48;
      ctx.beginPath();ctx.ellipse(0,0,size*.484,size*.31,0,0,tau);ctx.stroke();
      const p=t*(.24+i*.04)+2.2*i;
      ctx.beginPath();ctx.fillStyle=['#fff','#a8edff','#ffc0d4'][i];
      ctx.globalAlpha=.98;ctx.arc(size*.484*cos(p),size*.31*sin(p),size*.007,0,tau);ctx.fill();
      ctx.rotate(-angle);
    }
    ctx.restore();
    ctx.strokeStyle='#cfeaff';ctx.lineWidth=size*.0011;
    for(const [i,j] of links){
      const a=points[i],b=points[j];
      ctx.globalAlpha=.06+.24*a[2];
      ctx.beginPath();ctx.moveTo(a[0],a[1]);ctx.lineTo(b[0],b[1]);ctx.stroke();
    }
    points.forEach(([u,v,z],i)=>{
      ctx.globalAlpha=.27+.68*z;
      ctx.fillStyle=i%13===0?'#affff4':i%11===0?'#ffc4de':'#fff';
      ctx.beginPath();ctx.arc(u,v,size*(i%11===0?.005:.0016+z*.0018),0,tau);ctx.fill();
    });
    ctx.globalAlpha=1;
  }
  // The four original ink studies are drawn from a single local sheet.
  let ready=false,previous=-1,drawn=0;
  function paint(i){
    const side=img.naturalWidth/2;
    ink.drawImage(img,(i%2)*side+2,Math.floor(i/2)*side+2,side-4,side-4,0,0,627,627);
  }
  function first(){
    if(!img.naturalWidth)return;
    ready=true;paint(0);img.hidden=true;motion.redraw();
  }
  if(img.complete)first();else img.addEventListener('load',first,{once:true});
  function study(t,paused){
    if(!ready)return;
    const i=Math.floor(t/8)%4, f=paused||t<8?1:Math.min(1,t%8/1.1);
    if(previous===i&&f===drawn)return;
    previous=i;drawn=f;
    if(f===1){paint(i);return}
    paint((i+3)%4);
    ink.save();ink.beginPath();ink.moveTo(0,0);
    for(let j=0;j<=70;j++)ink.lineTo(f*1020-j*4.8+17*sin(j*1.5)-24,j*9);
    ink.lineTo(0,630);ink.closePath();ink.clip();paint(i);ink.restore();
  }
  let last=-1,elapsed=0;
  motion.add((t,dt,paused)=>{
    if(!seen)return;
    if(!paused)elapsed+=dt;
    if(changed||paused||elapsed-last>=.032){
      const f=1-Math.exp(-.17);
      x+=(px-x)*f;y+=(py-y)*f;
      if(size)sphere(elapsed);
      study(elapsed,paused);
      last=elapsed;changed=false;
    }
  });
})();
