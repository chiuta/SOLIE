"use strict";
(function(){
const S=window.SOLIE, UI=S.ui, LANGS=S.langs, page=document.body.dataset.page, B=document.body.dataset.base||"", BASE=new URL(B||"./",location.href), FIXED=document.body.dataset.lang||"";
const $=s=>document.querySelector(s);
function store(k,v){try{if(v===undefined)return localStorage.getItem(k);localStorage.setItem(k,v)}catch(e){return null}}
const RTL={yi:1,ur:1};
let lang="en";
const nav=$("#langs");
const lb=$("#langbtn");
function toggleNav(o){nav.classList.toggle("open",o);lb.setAttribute("aria-expanded",String(o))}
lb.addEventListener("click",()=>toggleNav(!nav.classList.contains("open")));
nav.querySelectorAll("button").forEach(b=>b.addEventListener("click",()=>{setLang(b.dataset.l,true);toggleNav(false);try{if(/^https?:/.test(location.protocol))history.replaceState(null,"",new URL((b.dataset.l==="en"?"":b.dataset.l+"/")+(page==="quality"?"quality.html":""),BASE).pathname+location.hash)}catch(e){}}));
addEventListener("keydown",e=>{if(e.key==="Escape"&&nav.classList.contains("open")){toggleNav(false);lb.focus()}});
const DN={},XN={rom:{en:"Romani",ro:"Romani",fr:"Romani",de:"Romani",es:"Romaní",it:"Romaní",hu:"Romani"},rue:{en:"Rusyn",ro:"Rusină",fr:"Ruthène",de:"Russinisch",es:"Rusino",it:"Ruteno",hu:"Ruszin"},crh:{en:"Crimean Tatar",ro:"Tătară crimeeană",fr:"Tatar de Crimée",de:"Krimtatarisch",es:"Tártaro de Crimea",it:"Tataro di Crimea",hu:"Krími tatár"},sat:{en:"Santali",ro:"Santali",fr:"Santali",de:"Santali",es:"Santalí",it:"Santali",hu:"Santali"}};
function langIn(c,v){
  const nat=Object.fromEntries(LANGS)[c];let r=XN[c]?(XN[c][v]||XN[c].en):"";if(r)return r;
  for(const t of [v,"en"]){try{DN[t]=DN[t]||new Intl.DisplayNames([t],{type:"language"});const n=DN[t].of(c);if(n&&n.toLowerCase()!==c.toLowerCase()){r=n;break}}catch(e){}}
  r=r||nat;return r.charAt(0).toUpperCase()+r.slice(1)
}
function fill(){
  const u=UI[lang];
  document.querySelectorAll("[data-i]").forEach(e=>{let t=u[e.dataset.i];if(t===undefined)return;e.textContent=t.replace("{list}",S.minor)});
  const ln=$("#langname");if(ln)ln.textContent=Object.fromEntries(LANGS)[lang];
  shareFill();
  $("#date")&&($("#date").textContent=u.date);
  $("#ver")&&($("#ver").textContent=S.version);
  document.querySelectorAll("a[data-q]").forEach(a=>{a.href=a.dataset.q+"?lang="+lang});
  nav.querySelectorAll("button").forEach(b=>{b.setAttribute("aria-pressed",String(b.dataset.l===lang));b.title=langIn(b.dataset.l,lang)});
  $("#aat").setAttribute("aria-label","Aa "+u.fs);$("#fp").setAttribute("aria-label","A+ "+u.fs);$("#fm").setAttribute("aria-label","A− "+u.fs);
  $("#hc").setAttribute("aria-label","◐ "+u.ct);$("#up").setAttribute("aria-label","↑ "+u.top);
  const fl=$("#flag");fl.textContent=u.flag;fl.hidden=!S.low.includes(lang);
}
function setLang(l,user){
  lang=l;document.documentElement.lang=l;document.documentElement.dir=RTL[l]?"rtl":"ltr";
  store("solie-lang",l);
  document.title="SOLIE: "+UI[l][page==="quality"?"q_title":"tagline"];
  fill();
  if(page==="main")mainLang(user);
}

/* ---------- sharing ---------- */
function pageUrl(){return S.url+(lang==="en"?"":lang+"/")}
function shareFill(){
  const box=$("#sharegrid");if(!box)return;
  const u=UI[lang],pu=pageUrl(),txt=u.tagline,e=encodeURIComponent;
  const L={wa:"https://wa.me/?text="+e(txt+" "+pu),tg:"https://t.me/share/url?url="+e(pu)+"&text="+e(txt),
    fb:"https://www.facebook.com/sharer/sharer.php?u="+e(pu),x:"https://twitter.com/intent/tweet?text="+e(txt)+"&url="+e(pu),
    li:"https://www.linkedin.com/sharing/share-offsite/?url="+e(pu),ma:"https://mastodon.social/share?text="+e(txt+" "+pu),
    em:"mailto:?subject="+e("SOLIE: "+txt)+"&body="+e(txt+"\n"+pu)};
  box.querySelectorAll("a[data-s]").forEach(a=>{a.href=L[a.dataset.s]});
  const nb=$("#shnative");nb.hidden=!navigator.share;
}
if(page==="main"){
  const msg=$("#shmsg"),flash=t=>{msg.textContent=t;clearTimeout(flash.t);flash.t=setTimeout(()=>{msg.textContent="\u00a0"},2500)};
  $("#shnative").addEventListener("click",()=>{navigator.share({title:"SOLIE",text:UI[lang].tagline,url:pageUrl()}).catch(()=>{})});
  $("#shcopy").addEventListener("click",async()=>{const u=pageUrl();
    try{await navigator.clipboard.writeText(u)}catch(e){const t=document.createElement("textarea");t.value=u;t.setAttribute("readonly","");t.style.position="fixed";t.style.opacity="0";document.body.appendChild(t);t.select();try{document.execCommand("copy")}catch(_){}t.remove()}
    flash(UI[lang].sh_copied)});
  const tt=$("#trtoggle"),tb=$("#trd");
  tt.addEventListener("click",()=>{const o=!tb.classList.contains("open");tb.classList.toggle("open",o);tt.setAttribute("aria-expanded",String(o))});
}
// accessibility panel
let fs=parseInt(store("solie-fs")||"18",10);
function setFs(n){fs=Math.max(14,Math.min(30,n));document.documentElement.style.setProperty("--fs",fs+"px");store("solie-fs",String(fs))}
setFs(fs);
$("#fp").addEventListener("click",()=>setFs(fs+2));$("#fm").addEventListener("click",()=>setFs(fs-2));
const aat=$("#aat"),aab=$("#aa");aat.addEventListener("click",()=>{const o=!aab.classList.contains("open");aab.classList.toggle("open",o);aat.setAttribute("aria-expanded",String(o))});
const hc=$("#hc");function setHc(on){document.body.classList.toggle("hc",on);hc.setAttribute("aria-pressed",String(on));store("solie-hc",on?"1":"0")}
setHc(store("solie-hc")==="1");hc.addEventListener("click",()=>setHc(!document.body.classList.contains("hc")));
const up=$("#up");addEventListener("scroll",()=>{up.style.display=scrollY>400?"block":"none"},{passive:true});
up.addEventListener("click",()=>scrollTo({top:0}));

/* ---------- main page ---------- */
let subLang=null,subPinned=false;
function mainLang(user){
  const sub=$("#sub"),tr=$("#tr"),v=$("#v"),u=UI[lang];
  if(!v.currentTime&&v.paused)v.setAttribute("poster",new URL("og/"+lang+".jpg",BASE).href);
  if(user)subPinned=false;
  if(!subPinned)subLang=lang;
  sub.innerHTML="";const o=document.createElement("option");o.value="";o.textContent=u.off;sub.appendChild(o);
  LANGS.forEach(([l,n])=>{const x=document.createElement("option");x.value=l;x.lang=l;x.textContent=n+(S.low.includes(l)?" ◐":"");sub.appendChild(x)});
  sub.value=subLang||"";
  if(!S.caps){window.SOLIE_CAPS_READY=()=>{buildTracks();mainLang(false)};return}
  tr.innerHTML="";
  S.cues.forEach((c,i)=>{const li=document.createElement("li"),b=document.createElement("button"),p=document.createElement("span");
    b.type="button";b.textContent=mmss(c[0]);b.addEventListener("click",()=>{v.currentTime=c[0];v.play()});
    p.textContent=S.caps[lang][i];p.lang=lang;li.append(b,p);tr.appendChild(li)});
  applyTracks();
}
function mmss(x){x=Math.floor(x);return Math.floor(x/60)+":"+String(x%60).padStart(2,"0")}
function ts(x){const m=Math.floor(x/60),s=x%60;return "00:"+String(m).padStart(2,"0")+":"+s.toFixed(3).padStart(6,"0")}
function applyTracks(){const v=$("#v");if(!v)return;for(const t of v.textTracks){t.mode=(t.language===subLang)?"showing":"disabled"}}
function buildTracks(){
  const v=$("#v");
  LANGS.forEach(([l,n])=>{
    let o="WEBVTT\n\n";S.cues.forEach((c,i)=>{o+=(i+1)+"\n"+ts(c[0])+" --> "+ts(c[1])+" line:-4 align:center\n"+S.caps[l][i]+"\n\n"});
    const t=document.createElement("track");t.kind="subtitles";t.srclang=l;t.label=n;
    t.src=URL.createObjectURL(new Blob([o],{type:"text/vtt"}));t.addEventListener("load",applyTracks);v.appendChild(t)});
}
if(page==="main"){
  const v=$("#v"),sub=$("#sub");
  sub.addEventListener("change",()=>{subLang=sub.value||null;subPinned=true;applyTracks()});
  const vt=$("#vtts");LANGS.forEach(([l,n])=>{const d=document.createElement("div");d.className="chip";const s=document.createElement("span");s.textContent=n;s.lang=l;d.appendChild(s);["vtt","srt"].forEach(x=>{const a=document.createElement("a");a.href=new URL("captions/solie."+l+"."+x,BASE).href;a.textContent=x.toUpperCase();a.download="";a.setAttribute("aria-label",n+" "+x.toUpperCase());d.appendChild(a)});vt.appendChild(d)});
  const sl=$("#src");S.sources.forEach(([t,u])=>{const li=document.createElement("li"),a=document.createElement("a");a.href=u;a.textContent=t;a.rel="noopener noreferrer";li.appendChild(a);sl.appendChild(li)});
  const ld=()=>{const e=document.createElement("script");e.src=new URL("caps.js",BASE).href;document.body.appendChild(e)};
  if("requestIdleCallback" in window)requestIdleCallback(ld,{timeout:1500});else setTimeout(ld,300);
  v.addEventListener("loadedmetadata",applyTracks);v.addEventListener("play",applyTracks);v.textTracks.addEventListener("change",()=>{const sh=[...v.textTracks].filter(t=>t.mode==="showing");if(sh.length>1){applyTracks()}else if(sh.length===1&&sh[0].language!==subLang){subLang=sh[0].language;sub.value=subLang;subPinned=true}});setTimeout(applyTracks,300);
  v.addEventListener("timeupdate",()=>{const t=v.currentTime;let k=-1;S.cues.forEach((c,i)=>{if(t>=c[0]&&t<c[1]+0.4)k=i});
    [...$("#tr").children].forEach((li,i)=>li.classList.toggle("on",i===k))});
}
/* ---------- quality page ---------- */
function qualityPage(){
  const L=S.lh,box=$("#scores"),names=["q_perf","q_a11y","q_bp","q_seo"];
  [["main",L.main],["quality",L.quality]].forEach(([k,arr])=>{});
  names.forEach((n,i)=>{const d=document.createElement("div");d.className="score"+(L.main[i]<90?" warn":"");
    const b=document.createElement("b");b.textContent=L.main[i];const s=document.createElement("span");s.dataset.i=n;d.append(b,s);box.appendChild(d)});
  $("#lhdate").textContent=L.date+" · Lighthouse "+L.version+" · "+L.profile;
  const ul=$("#live");
  function add(key,ok,extra){const li=document.createElement("li");const m=document.createElement("span");m.className=ok?"ok":"ko";m.textContent=ok?"✓ ":"✗ ";
    const t=document.createElement("span");t.dataset.i=key;li.append(m,t);if(extra){li.append(" ");const e=document.createElement("span");e.textContent=extra;li.append(e)}ul.appendChild(li)}
  const res=performance.getEntriesByType("resource");
  const third=res.filter(r=>{try{return new URL(r.name).host!==location.host&&!r.name.startsWith("blob:")&&!r.name.startsWith("data:")}catch(e){return false}});
  const nav_=performance.getEntriesByType("navigation")[0];
  add("l_https",location.protocol==="https:"||location.protocol==="file:"&&false||location.hostname==="localhost",location.protocol==="https:"?"":"("+location.protocol+")");
  add("l_third",third.length===0,third.length?third.length+"":"");
  add("l_cookie",document.cookie==="");
  add("l_csp",!!document.querySelector('meta[http-equiv="Content-Security-Policy"]'));
  if(nav_&&nav_.loadEventEnd>0)add("l_load",nav_.loadEventEnd<3000,Math.round(nav_.loadEventEnd)+" ms");
}
if(page==="quality")qualityPage();
const q=new URLSearchParams(location.search).get("lang"),sv=store("solie-lang"),nl=(navigator.language||"en").slice(0,2).toLowerCase();
setLang([q,FIXED,sv,nl].find(x=>x&&UI[x])||"en",false);
})();
