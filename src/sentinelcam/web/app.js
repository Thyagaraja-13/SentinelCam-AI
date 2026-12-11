"use strict";
const el = id => document.getElementById(id);
const label = (id, value) => { el(id).textContent = value; };
let run, index=0, timer=null, drawRequest=0, cachedFrame="", image=null;
const colours=()=>getComputedStyle(document.documentElement);
function showStatus(id,text,state){label(id,text);el(id).className=state;}
function stop(){clearInterval(timer);timer=null;label("play","Play");}
function setTheme(light){
  document.documentElement.classList.toggle("light",light);
  label("theme",light?"Dark theme":"Light theme");
  localStorage.setItem("sc-theme",light?"light":"dark");
  if(run) drawPlot();
}
el("theme").onclick=()=>setTheme(!document.documentElement.classList.contains("light"));
setTheme(localStorage.getItem("sc-theme")==="light");
async function signin(event){
  event.preventDefault();label("error","");
  try{
    const r=await fetch("/login",{method:"POST",headers:{"Content-Type":"application/json"},
      body:JSON.stringify({role:el("role").value,password:el("code").value})});
    if(!r.ok) throw Error(await r.text() || "Could not sign in");
    el("code").value="";await openRun();
  }catch(e){label("error",e.message);}
}
el("form").onsubmit=signin;
el("logout").onclick=async()=>{stop();await fetch("/logout",{method:"POST"});location.reload();};
function stateText(x){return x[0].toUpperCase()+x.slice(1);}
function frameView(s){
  const serial=++drawRequest;
  const canvas=el("camera"),ctx=canvas.getContext("2d");
  const paint=img=>{
    if(serial!==drawRequest)return;
    ctx.clearRect(0,0,480,272);
    if(img)ctx.drawImage(img,0,0,480,272);
    if(s.box && img){const [x,y,x2,y2]=s.box;ctx.strokeStyle="#ffbe73";ctx.lineWidth=3;ctx.strokeRect(x*2,y*2,(x2-x+1)*2,(y2-y+1)*2);}
    if(!s.camera_ok || !img){ctx.fillStyle="rgba(9,18,22,.78)";ctx.fillRect(0,0,480,272);ctx.fillStyle="#fce7bd";ctx.font="bold 18px system-ui";ctx.fillText(!s.camera_ok?"Camera stale · area unknown":"Frame unavailable",20,46);}
  };
  if(!s.frame){paint(null);return;}
  if(cachedFrame===s.frame && image){paint(image);return;}
  const im=new Image();
  im.onload=()=>{if(serial===drawRequest){image=im;cachedFrame=s.frame;paint(im);}};
  im.onerror=()=>paint(null);im.src="/"+s.frame;
}
function drawPlot(){
  const cv=el("plot"),ctx=cv.getContext("2d"),c=colours(),sig=el("signal").value;
  const values=run.samples.map(s=>{
    if(!s.telemetry_ok||!s.telemetry)return null;
    return sig==="east"?s.telemetry.fused?.[0]??null:s.telemetry[sig];
  });
  const nums=values.filter(Number.isFinite),lo=Math.min(0,...nums),hi=Math.max(1,...nums);
  const x=i=>44+455*i/(values.length-1),y=v=>179-147*(v-lo)/(hi-lo);
  ctx.clearRect(0,0,520,220);ctx.font="12px system-ui";ctx.lineWidth=1;
  for(let k=0;k<=4;k++){const val=lo+(hi-lo)*k/4;ctx.strokeStyle=c.getPropertyValue("--line");ctx.beginPath();ctx.moveTo(42,y(val));ctx.lineTo(501,y(val));ctx.stroke();ctx.fillStyle=c.getPropertyValue("--dim");ctx.fillText(val.toFixed(0),5,y(val)+4);}
  ctx.strokeStyle=c.getPropertyValue("--accent");ctx.lineWidth=2.4;ctx.beginPath();
  let open=false;values.forEach((v,i)=>{if(!Number.isFinite(v)){open=false;return;}if(open)ctx.lineTo(x(i),y(v));else ctx.moveTo(x(i),y(v));open=true;});ctx.stroke();
  ctx.strokeStyle=c.getPropertyValue("--amber");ctx.lineWidth=1.7;ctx.beginPath();ctx.moveTo(x(index),21);ctx.lineTo(x(index),181);ctx.stroke();
  ctx.fillStyle=c.getPropertyValue("--dim");ctx.fillText("0 s",40,203);ctx.fillText(run.config.seconds+" s",466,203);
}
function render(){
  const s=run.samples[index],tel=s.telemetry;el("seek").value=index;label("clock",s.t.toFixed(2)+" s");
  showStatus("area",stateText(s.area),s.area==="clear"?"ok":s.area==="blocked"?"bad":"warn");
  showStatus("cam",s.camera_ok?"Fresh":"Stale",s.camera_ok?"ok":"warn");
  showStatus("tele",s.telemetry_ok?"Fresh":"Stale",s.telemetry_ok?"ok":"warn");
  label("battery",tel?tel.battery.toFixed(1)+"%":"—");
  label("frame",s.frame_time==null?"No frame":"Frame captured at "+s.frame_time.toFixed(2)+" s");
  label("score",s.score==null?"No current score":"Model score "+s.score.toFixed(2));
  label("phase",tel?"Last phase · "+tel.phase:"No telemetry");
  label("fix",!s.telemetry_ok?"Position stale":tel?.gps?"GPS + NavIC":"NavIC only");
  frameView(s);drawPlot();
}
function drawEvents(){
  const tbody=el("events");tbody.replaceChildren();
  run.events.filter(e=>!el("filter").value||e.source===el("filter").value).forEach(e=>{
    const tr=tbody.insertRow(),b=document.createElement("button");b.className="jump";b.textContent=e.time_s.toFixed(2)+" s";b.onclick=()=>{stop();index=Math.round(e.time_s*run.config.fps);render();};tr.insertCell().append(b);
    [e.source,e.kind.replaceAll("_"," "),e.detail].forEach(v=>tr.insertCell().textContent=v);
  });
}
el("play").onclick=()=>{
  if(timer){stop();return;}if(index===run.samples.length-1)index=0;
  label("play","Pause");const start=performance.now(),initial=index;
  timer=setInterval(()=>{index=Math.min(run.samples.length-1,initial+Math.floor((performance.now()-start)*run.config.fps*Number(el("rate").value)/1000));render();if(index===run.samples.length-1)stop();},1000/(run.config.fps*Number(el("rate").value)));
};
el("rate").onchange=()=>{if(timer){stop();el("play").click();}};
el("seek").oninput=()=>{stop();index=Number(el("seek").value);render();};
el("signal").onchange=drawPlot;el("filter").onchange=drawEvents;
async function openRun(){
  const session=await fetch("/session");if(!session.ok)return;
  const r=await fetch("/run.json");if(!r.ok)throw Error("Run data unavailable");
  run=await r.json();const {role}=await session.json();
  el("login").hidden=true;el("workspace").hidden=false;el("logout").hidden=false;el("exports").hidden=role!=="analyst";
  el("seek").max=run.samples.length-1;label("runid",run.scenario+" · seed "+run.config.seed);
  [...new Set(run.events.map(e=>e.source))].forEach(s=>el("filter").add(new Option(s,s)));
  const m=run.stats;label("metrics",m.observed_frames+" frames processed · "+m.telemetry_samples+"/"+m.scheduled_telemetry+" telemetry samples · "+m.model.unknown_ticks+" unknown ticks · fused position RMSE "+(m.navigation.fused.rmse_m??"—")+" m");
  drawEvents();render();
}
openRun().catch(e=>label("error",e.message));
