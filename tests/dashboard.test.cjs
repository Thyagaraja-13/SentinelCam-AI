/* Exercise dashboard logic with the bundled run and a small DOM test double. */
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const test = require("node:test");
const root = path.join(__dirname,"..");
const run = JSON.parse(fs.readFileSync(path.join(root,"demonstrations/medical-delivery/run/run.json")));
class Element {
  constructor(){this.value="";this.children=[];this.hidden=false;}
  append(child){this.children.push(child);}
  replaceChildren(){this.children=[];}
  insertRow(){const row=new Element();this.append(row);return row;}
  insertCell(){const cell=new Element();this.append(cell);return cell;}
  add(child){this.append(child);}
  click(){this.onclick();}
  getContext(){return new Proxy({}, {get:()=>()=>{}});}
}
test("render, seek, stale indicators, role exports, event filter and theme", async()=>{
  const elements=new Map();
  const el=id=>{if(!elements.has(id))elements.set(id,new Element());return elements.get(id);};
  el("signal").value="alt";el("rate").value="1";
  const classes=new Set();
  const context={
    document:{getElementById:el,createElement:()=>new Element(),documentElement:{
      classList:{toggle:(v,on)=>on?classes.add(v):classes.delete(v),contains:v=>classes.has(v)}}},
    localStorage:{getItem:()=>null,setItem:()=>{}},getComputedStyle:()=>({getPropertyValue:()=>"#999"}),
    fetch:async url=>({ok:true,json:async()=>url==="/session"?{role:"analyst"}:run}),
    Option:class{}, Image:class{set src(_url){this.onload();}},clearInterval,setInterval,performance
  };
  vm.createContext(context);
  vm.runInContext(fs.readFileSync(path.join(root,"src/sentinelcam/web/app.js"),"utf8"),context);
  await new Promise(resolve=>setImmediate(resolve));
  assert.equal(el("area").textContent,"Clear");
  assert.equal(el("exports").hidden,false);
  const seek=s=>{el("seek").value=s*4;el("seek").oninput();};
  seek(14);assert.equal(el("area").textContent,"Blocked");
  seek(30);assert.equal(el("area").textContent,"Unknown");assert.equal(el("tele").textContent,"Fresh");
  seek(42);assert.equal(el("cam").textContent,"Fresh");assert.equal(el("tele").textContent,"Stale");
  el("filter").value="security";el("filter").onchange();
  assert.equal(el("events").children.length,1);
  el("events").children[0].children[0].children[0].click();assert.equal(el("clock").textContent,"24.00 s");
  el("theme").click();assert.ok(classes.has("light"));
});
