
// The 3D scene is local and only loaded on demand. Both views use the same circuit buttons.
const world=document.createElement('div');world.id='world';world.hidden=true;
world.innerHTML='<button id="reset3d">复位</button>';$('map').before(world);
let sceneView;
$('view3d').onclick=async()=>{
 const open=world.hidden;
 $('view3d').disabled=true;
 try{
  if(open&&!window.THREE)await new Promise((resolve,reject)=>{
   const script=document.createElement('script');script.src='./three160.min.js';script.onload=resolve;script.onerror=reject;document.head.append(script);
  });
  document.body.classList.toggle('model',open);world.hidden=!open;
  if(open){
   sceneView??=createView(window.THREE);world.append($('map'));sceneView.refresh();
  }else world.after($('map'));
  $('view3d').textContent=open?'2D 平面':'3D 户型';$('view3d').setAttribute('aria-pressed',open);
  $('note').textContent=open?'单指旋转 · 双指缩放 · 点灯名开关灯':'点灯名直接开关 · 点室温切换空调';
 }catch(e){world.after($('map'));world.hidden=true;document.body.classList.remove('model');$('note').textContent='3D 暂不可用，已返回平面图';console.error(e)}
 finally{$('view3d').disabled=false}
};
function createView(T){
 const renderer=new T.WebGLRenderer({alpha:true,antialias:true});renderer.setPixelRatio(Math.min(devicePixelRatio,1.8));
 const scene=new T.Scene(),camera=new T.OrthographicCamera(-500,500,500,-500,1,4500);
 const sun=new T.DirectionalLight(0xffefdb,1.65);sun.position.set(-370,880,540);scene.add(sun,new T.HemisphereLight(0xf4fbff,0x93a8ca,1.65));
 const cube=new T.BoxGeometry(),materials=new Map();
 function box(x,z,w,d,h,y,c){
  if(typeof c==='string'){
   if(!materials.has(c))materials.set(c,new T.MeshStandardMaterial({color:c,roughness:0.84}));c=materials.get(c);
  }
  const mesh=new T.Mesh(cube,c);mesh.scale.set(w,h,d);mesh.position.set(x-400,y+h/2,z-300);scene.add(mesh);return mesh;
 }
 const glass=new T.MeshBasicMaterial({color:0x9ddcff,transparent:true,opacity:.21,depthWrite:false});
 const edge=new T.MeshBasicMaterial({color:0xd7f4ff});
 box(400,300,760,560,13,-14,'#426382');
 const floor=new T.Mesh(new T.PlaneGeometry(800,600),new T.MeshBasicMaterial({transparent:true,alphaTest:.45}));floor.rotation.x=-Math.PI/2;scene.add(floor);
 // Use the exact 2D wall segments including openings, as well as the current room lighting.
 for(const node of document.querySelectorAll('#outline,#walls path')){
  let x,z,start;
  for(const [,op,arg] of node.getAttribute('d').matchAll(/([MHVZ])([\d ]*)/g)){
   if(op==='M'){start=arg.trim().split(/ +/).map(Number);[x,z]=start;continue}
   const [u,v]=op==='Z'?start:op==='H'?[+arg,z]:[x,+arg];
   const line=[(x+u)/2,(z+v)/2,Math.abs(u-x)||4,Math.abs(v-z)||4];
   if(node.id==='outline'&&z===580&&v===580){
    for(const [left,right] of [[20,244],[326,780]]){
     box((left+right)/2,580,right-left,4,82,0,glass);
     box((left+right)/2,580,right-left,4,2.5,81,edge);
    }
    box(285,580,82,5,3,0,'#f1cf87');
    box(244,539,5,82,68,0,'#ae7043');box(244,539,6,82,3,68,'#ecc896');
    box(250,508,7,9,4,32,'#ffd677');
   }else{box(...line,82,0,glass);box(...line,2.5,81,edge)}
   box(u,v,2,2,82,0,glass);x=u;z=v;
  }
 }
 const fabric='#e5dacf',blue='#628897',oak='#ac8058';
 for(const z of [130,475]){box(105,z,145,150,30,0,fabric);box(105,z+39,145,62,4,30,blue)}
 for(const x of [592,638,684])box(x,100,44,54,38,0,fabric);
 box(696,410,108,52,34,0,oak);box(485,402,88,55,39,0,oak);
 const dots=Array.from(lamps,el=>{const e=el.firstElementChild;const bulb=new T.Mesh(new T.SphereGeometry(5,12,8),new T.MeshBasicMaterial({color:0xffdf88}));bulb.position.set(+e.getAttribute('cx')-400,57,+e.getAttribute('cy')-300);scene.add(bulb);return bulb});
 // Only 3D CSS reads --x/--y; the original buttons retain their 2D positions.
 const pins=buttons.map((el,i)=>({el,anchor:dots[i].position}));
 const winds=thermal.map((b,i)=>{
  const el=document.createElement('span');el.className='wind';el.hidden=true;
  el.innerHTML=windIcon+'<span></span>';
  world.append(el);
  const [x,z]=[[560, 270], [104, 150], [104, 510], [688, 504]][i];
  pins.push({el,anchor:new T.Vector3(x-400,122,z-300)});return el;
 });
 for(const pin of pins){
  pin.line=document.createElement('span');pin.line.className='leader';pin.line.hidden=true;world.prepend(pin.line);
 }
 function updateWind(){
  winds.forEach((el,i)=>{
   const {hvacLabel:label,hvacMode:mode}=thermal[i].dataset;
   el.hidden=!label;
   if(!label)return;
   el.dataset.hvacMode=mode||'auto';el.title=zones[i].dataset.room+' '+label;
   el.lastElementChild.textContent=label.match(/\d+(?:\.\d+)?°/)?.[0]||label;
  });draw();
 }
 // Find the closest free horizontal interval on the target row or an obstacle edge.
 function place(px,py,a,b,w,h,taken){
  const left=a+7,right=w-a-7,top=b+7,bottom=h-b-7;
  const rows=[clamp(py,top,bottom),top,bottom];
  for(const r of taken)rows.push(r.top-b,r.bottom+b);
  let best=Infinity,pos;
  for(const y of rows){
   if(y<top||y>bottom||(y-py)**2>=best)continue;
   let start=left;
   function gap(end){
    if(start>end)return;
    const x=clamp(px,start,end),cost=(x-px)**2+(y-py)**2;
    if(cost<best){best=cost;pos={x,y}}
   }
   for(const r of taken){
    if(y+b<=r.top||y-b>=r.bottom)continue;
    gap(Math.min(right,r.left-a));start=Math.max(start,r.right+a);
   }
   gap(right);
  }
  return pos;
 }
 function projectPins(w,h){
  const reset=$('reset3d'),l=reset.offsetLeft,t=reset.offsetTop;
  const taken=[{left:l-6,right:l+reset.offsetWidth+6,top:t-6,bottom:t+reset.offsetHeight+6}];
  const visible=pins.filter(p=>!p.el.hidden);
  for(const p of visible){
   const v=p.anchor.clone().project(camera);
   p.px=(1+v.x)*w/2;p.py=(1-v.y)*h/2;
   p.a=Math.ceil(p.el.offsetWidth/2);p.b=Math.ceil(p.el.offsetHeight/2);
  }
  for(const p of visible){
   const {px,py,a,b}=p,pos=place(px,py,a,b,w,h,taken);
   if(!pos){
    // Extremely narrow view: pack all labels into equal cells below reset.
    const cols=Math.max(1,Math.floor(w/(2*Math.max(...visible.map(q=>q.a))+6)));
    const y0=t+reset.offsetHeight+6,step=(h-y0)/Math.ceil(visible.length/cols);
    visible.sort((u,v)=>u.py-v.py).forEach((q,i)=>{q.x=(i%cols+.5)*w/cols;q.y=y0+(Math.floor(i/cols)+.5)*step});break;
   }
   const {x,y}=pos;p.x=x;p.y=y;
   taken.push({left:x-a-6,right:x+a+6,top:y-b-6,bottom:y+b+6});taken.sort((u,v)=>u.left-v.left);
  }
  for(const {el,line,x,y,px,py,a,b} of visible){
   el.style.setProperty('--x',x+'px');el.style.setProperty('--y',y+'px');
   const dx=x-px,dy=y-py;
   line.hidden=Math.abs(dx)<=a&&Math.abs(dy)<=b;
   if(!line.hidden){line.style.width=Math.hypot(dx,dy)+'px';line.style.transform=`translate(${px}px,${py-1}px) rotate(${Math.atan2(dy,dx)}rad)`}
  }
  for(const p of pins)if(p.el.hidden)p.line.hidden=true;
 }
 let yaw=-.47,pitch=.85,zoom=1,dirty=false,signature='',revision=0;
 function draw(){if(dirty||world.hidden)return;dirty=true;requestAnimationFrame(()=>{
  dirty=false;if(world.hidden)return;
  const w=world.clientWidth,h=world.clientHeight;if(!w||!h)return;
  const radius=Math.max(910*h/w,850*Math.sin(pitch)+110*Math.cos(pitch))/(zoom*2);
  Object.assign(camera,{left:-radius*w/h,right:radius*w/h,top:radius,bottom:-radius});
  camera.position.set(1600*Math.sin(yaw)*Math.cos(pitch),1600*Math.sin(pitch)+30,1600*Math.cos(yaw)*Math.cos(pitch));camera.lookAt(0,30,0);camera.updateProjectionMatrix();renderer.render(scene,camera);projectPins(w,h)
 })}
 function sync(){
  if(world.hidden||signature===lights.join())return;
  signature=lights.join();const current=++revision;
  dots.forEach((d,i)=>d.visible=lights[i]);
  const plan=document.querySelector('#map svg').cloneNode(true);plan.setAttribute('width',1600);plan.setAttribute('height',1200);
  plan.querySelectorAll('.room,.glow:not(.onlight)').forEach(e=>e.remove());
  const url=URL.createObjectURL(new Blob([new XMLSerializer().serializeToString(plan)],{type:'image/svg+xml'}));
  const image=new Image();image.onload=()=>{URL.revokeObjectURL(url);if(current!==revision)return;
   const tex=new T.Texture(image);tex.colorSpace=T.SRGBColorSpace;tex.needsUpdate=true;floor.material.map?.dispose();floor.material.map=tex;floor.material.needsUpdate=true;draw()};image.onerror=()=>URL.revokeObjectURL(url);image.src=url;
 }
 const c=renderer.domElement;world.append(c);
 const points=new Map();const distance=()=>{const [a,b]=points.values();return Math.max(1,Math.hypot(b.x-a.x,b.y-a.y))};
 const clamp=(v,min,max)=>Math.min(max,Math.max(min,v));
 world.onpointerdown=e=>{
  if(e.target.closest('#reset3d'))return;
  points.set(e.pointerId,e);e.target.setPointerCapture(e.pointerId);
  if(points.size>1)for(const id of points.keys())world.setPointerCapture(id);
 };
 world.onpointerup=world.onpointercancel=e=>points.delete(e.pointerId);
 world.onpointermove=e=>{const old=points.get(e.pointerId);if(!old)return;
  // Transfer capture only on drag so taps still reach the original circuit button.
  if(e.target.closest('.circuit')){
   if(Math.hypot(e.x-old.x,e.y-old.y)<6)return;
   world.setPointerCapture(e.pointerId);
  }
  const pinch=points.size===2?distance():0;points.set(e.pointerId,e);
  if(pinch)zoom=clamp(zoom*distance()/pinch,.62,2.6);
  else{yaw-=(e.x-old.x)*.009;pitch=clamp(pitch+(e.y-old.y)*.007,.35,1.54)}draw()};
 world.onwheel=e=>{e.preventDefault();zoom=clamp(zoom*Math.exp(-e.deltaY*.001),.62,2.6);draw()};
 $('reset3d').onclick=()=>{yaw=-.47;pitch=.85;zoom=1;draw()};
 new ResizeObserver(()=>{if(!world.hidden){renderer.setSize(world.clientWidth,world.clientHeight,false);draw()}}).observe(world);
 const observer=new MutationObserver(sync);lamps.forEach(el=>observer.observe(el,{attributeFilter:['class']}));
 const airObserver=new MutationObserver(updateWind);
 thermal.forEach(el=>airObserver.observe(el,{attributeFilter:['data-hvac-label','data-hvac-mode']}));
 return {refresh(){renderer.setSize(world.clientWidth,world.clientHeight,false);sync();updateWind()}};
}
