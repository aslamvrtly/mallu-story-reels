// Code-drawn sets, vehicles, crowds and close-up inserts.
// These are drawn exactly as the story needs them (no AI guesswork), in the same flat-cartoon style as the characters.
// Every function returns SVG markup in the 1080x1920 frame; animation happens in the anim* functions every frame.
(function(){
const INK='#15141a';
const r=(i,k=1)=>{const x=Math.sin(i*127.1+k*311.7)*43758.5453;return x-Math.floor(x);};
const SKY={night:['#060b1a','#15284a'],rain:['#070d16','#1d2a3a'],dusk:['#1d1030','#b0583a'],day:['#6fb0dc','#d4ecf8'],indoor:['#1a140e','#2a2016'],dark:['#020306','#0b111c']};

/* ---------------- shared scenery ---------------- */
function hills(mood,y0,seed){
  const c=mood==='day'?['#5f8a6a','#3f6b4c','#2b4f36']:['#101a2c','#0b1322','#060c16'];
  let s='';
  c.forEach((col,k)=>{const base=y0+k*120; let d=`M0 ${base}`;
    for(let x=0;x<=1080;x+=60){d+=` L${x} ${base-60-r(x+k*31,seed)*170+(k*20)}`;} d+=` L1080 1920 L0 1920Z`; s+=`<path d="${d}" fill="${col}"/>`;});
  return s;
}
function palms(y,mood,seed,n=6){
  const col=mood==='day'?'#203a28':'#04070d'; let s='';
  for(let i=0;i<n;i++){const x=i*(1080/(n-1))-40+r(i,seed)*80, h=380+r(i,seed+1)*320;
    s+=`<path d="M${x} ${y} Q${x+18} ${y-h/2} ${x+34} ${y-h}" stroke="${col}" stroke-width="14" fill="none"/>`;
    for(let k=0;k<7;k++){const a=(k/6)*Math.PI*1.2-Math.PI*1.1, L=120+r(i*7+k,seed)*60;
      s+=`<path d="M${x+34} ${y-h} q${Math.cos(a)*L*.6} ${Math.sin(a)*L*.4-30} ${Math.cos(a)*L} ${Math.sin(a)*L*.5+40}" stroke="${col}" stroke-width="18" fill="none" stroke-linecap="round"/>`;}}
  return s;
}
function lamp(x,ytop,yground,on=true){
  return `<path d="M${x} ${yground} V${ytop} q0 -40 -60 -40 h-30" stroke="#1d2129" stroke-width="12" fill="none"/>
   <rect x="${x-110}" y="${ytop-54}" width="48" height="20" rx="6" fill="#2a2f38"/>
   ${on?`<ellipse cx="${x-86}" cy="${ytop-30}" rx="26" ry="9" fill="#ffd27a"/>
   <path d="M${x-110} ${ytop-30} L${x-330} ${yground+40} L${x+150} ${yground+40} L${x-62} ${ytop-30}Z" fill="url(#lampcone)" style="mix-blend-mode:screen"/>
   <circle cx="${x-86}" cy="${ytop-30}" r="140" fill="url(#lampglow)" style="mix-blend-mode:screen"/>`:''}`;
}
const DEFS=`<defs>
 <radialGradient id="lampglow"><stop offset="0" stop-color="#ffcf73" stop-opacity=".8"/><stop offset="1" stop-color="#ffb347" stop-opacity="0"/></radialGradient>
 <linearGradient id="lampcone" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffcf73" stop-opacity=".45"/><stop offset="1" stop-color="#ffb347" stop-opacity=".05"/></linearGradient>
 <linearGradient id="beamR" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff6c8" stop-opacity=".75"/><stop offset="1" stop-color="#fff6c8" stop-opacity="0"/></linearGradient>
 <linearGradient id="asph" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1f242d"/><stop offset="1" stop-color="#0d1015"/></linearGradient>
 <linearGradient id="glass" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0c1830"/><stop offset="1" stop-color="#1b2f4f"/></linearGradient>
 <linearGradient id="tube" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fffbe6"/><stop offset="1" stop-color="#e9e1b8"/></linearGradient>
 <radialGradient id="tubeglow" cx=".5" cy=".2" r=".9"><stop offset="0" stop-color="#fff4c4" stop-opacity=".35"/><stop offset="1" stop-color="#fff4c4" stop-opacity="0"/></radialGradient>
</defs>`;

/* ---------------- sets ---------------- */
const SETS={};

// Night ghat road with a hairpin bend: lower road (y 1560-1780) where vehicles drive, upper road behind.
SETS.ghat_road={ground:1720, road:1700, draw(mood){
  const sk=SKY[mood]||SKY.night;
  return `<rect width="1080" height="1920" fill="url(#sky_g)"/><defs><linearGradient id="sky_g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${sk[0]}"/><stop offset="1" stop-color="${sk[1]}"/></linearGradient></defs>
   ${mood==='day'?'':'<circle cx="820" cy="330" r="62" fill="#e9ecf2" opacity=".85"/><circle cx="820" cy="330" r="160" fill="#c9d6f0" opacity=".08"/>'}
   ${hills(mood,900,3)}
   <path d="M1080 1180 C700 1150 300 1170 180 1260 C60 1350 140 1450 420 1500" stroke="#0e1117" stroke-width="120" fill="none"/>
   <path d="M1080 1180 C700 1150 300 1170 180 1260 C60 1350 140 1450 420 1500" stroke="#d9d4c0" stroke-width="4" stroke-dasharray="26 30" fill="none" opacity=".35"/>
   ${palms(1250,mood,5,5)}
   <rect x="0" y="1520" width="1080" height="400" fill="url(#asph)"/>
   <path d="M0 1520 H1080" stroke="#3a3f48" stroke-width="6"/>
   <path d="M0 1655 H1080" stroke="#e8e2c8" stroke-width="7" stroke-dasharray="70 60" opacity=".55"/>
   ${Array.from({length:12},(_,k)=>`<rect x="${k*96+20}" y="1788" width="30" height="46" rx="4" fill="#f2f0e8"/><rect x="${k*96+20}" y="1800" width="30" height="12" fill="#14161b"/>`).join('')}
   <g transform="translate(110 1440)"><path d="M0 80 V-40" stroke="#2a2f38" stroke-width="8"/><rect x="-40" y="-110" width="80" height="80" rx="6" fill="#f2c230" stroke="${INK}" stroke-width="5" transform="rotate(45 0 -70)"/><path d="M-14 -88 q30 18 0 36" stroke="${INK}" stroke-width="10" fill="none"/></g>
   ${lamp(900,1150,1520)}
   <ellipse cx="814" cy="1610" rx="220" ry="40" fill="#ffcf73" opacity=".12"/>`;
}};

// Mountain-top junction: closed tea shop + bus shelter, road in front.
SETS.bus_stop={ground:1740, road:1720, draw(mood){
  const sk=SKY[mood]||SKY.night;
  return `<rect width="1080" height="1920" fill="url(#sky_s)"/><defs><linearGradient id="sky_s" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${sk[0]}"/><stop offset="1" stop-color="${sk[1]}"/></linearGradient></defs>
   ${hills(mood,960,9)}${palms(1300,mood,8,4)}
   <g transform="translate(60 1020)">
    <rect x="0" y="60" width="430" height="440" fill="#3b2a20"/><path d="M-30 70 L460 70 L430 0 L0 0Z" fill="#5a3a26" stroke="${INK}" stroke-width="5"/>
    ${Array.from({length:14},(_,k)=>`<rect x="20" y="${90+k*28}" width="390" height="18" fill="#6e6b66"/>`).join('')}
    <rect x="20" y="86" width="390" height="400" fill="none" stroke="${INK}" stroke-width="5"/>
    <rect x="160" y="18" width="110" height="34" rx="4" fill="#c0392b" opacity=".9"/>
   </g>
   <g transform="translate(600 1160)">
    <path d="M-20 0 L460 0 L440 -40 L0 -40Z" fill="#8e9aa6" stroke="${INK}" stroke-width="5"/>
    <rect x="0" y="0" width="22" height="360" fill="#9aa3ad"/><rect x="418" y="0" width="22" height="360" fill="#9aa3ad"/>
    <rect x="0" y="0" width="440" height="300" fill="#2a3340" opacity=".55"/>
    <rect x="40" y="240" width="360" height="22" fill="#7c8691"/><rect x="60" y="262" width="14" height="70" fill="#5d6670"/><rect x="366" y="262" width="14" height="70" fill="#5d6670"/>
   </g>
   ${lamp(560,1060,1560)}
   <rect x="0" y="1540" width="1080" height="380" fill="url(#asph)"/><path d="M0 1540 H1080" stroke="#3a3f48" stroke-width="6"/>
   <path d="M0 1840 H1080" stroke="#e8e2c8" stroke-width="7" stroke-dasharray="70 60" opacity=".45"/>
   <ellipse cx="480" cy="1600" rx="260" ry="50" fill="#ffcf73" opacity=".14"/>`;
}};

// Inside the bus, side view: ceiling + tube light, luggage rack, windows (night outside, moving lights), 10 seats numbered 10-19.
const SEAT_X=i=>54+i*108, SEAT_FLOOR=1338, SEAT_S=0.56;
SETS.bus_inside={ground:1770, inside:true, seat:(n)=>({x:SEAT_X(n-10),y:SEAT_FLOOR,s:SEAT_S}), draw(mood,opt){
  opt=opt||{}; const hi=opt.highlight;
  let s=`<rect width="1080" height="1920" fill="#20283a"/>
   <rect x="0" y="0" width="1080" height="520" fill="#d8d2bd"/><rect x="0" y="0" width="1080" height="520" fill="url(#tubeglow)"/>
   <rect x="120" y="250" width="840" height="34" rx="16" fill="url(#tube)" class="tubelight"/><rect x="100" y="244" width="880" height="46" rx="20" fill="none" stroke="#b9b195" stroke-width="6"/>
   <rect x="0" y="470" width="1080" height="16" fill="#a9b1bb"/><rect x="0" y="520" width="1080" height="70" fill="#6b4f36"/><path d="M0 520 H1080 M0 590 H1080" stroke="${INK}" stroke-width="6"/>
   ${Array.from({length:9},(_,k)=>`<g class="strap" data-k="${k}"><path d="M${60+k*120} 486 v58" stroke="#3a3f48" stroke-width="6"/><ellipse cx="${60+k*120}" cy="560" rx="18" ry="22" fill="none" stroke="#e4e0d2" stroke-width="7"/></g>`).join('')}
   <rect x="0" y="590" width="1080" height="520" fill="#2f4a7a"/>
   <g class="outside" clip-path="url(#winclip)"><rect x="0" y="630" width="1080" height="430" fill="url(#glass)"/>
     <g class="far">${Array.from({length:8},(_,k)=>`<path d="M${k*300-200} 1060 L${k*300-60} 860 L${k*300+90} 1060Z" fill="#0a1424"/>`).join('')}</g>
     <g class="lights">${Array.from({length:8},(_,k)=>`<g><circle cx="${k*360}" cy="790" r="12" fill="#ffd27a"/><circle cx="${k*360}" cy="790" r="60" fill="#ffd27a" opacity=".16"/></g>`).join('')}</g>
     <g class="trees">${Array.from({length:10},(_,k)=>`<path d="M${k*260} 1060 Q${k*260+30} 900 ${k*260+60} 1060Z" fill="#05080f"/>`).join('')}</g>
     <g class="streaks" stroke="rgba(200,220,255,.35)" stroke-width="3">${Array.from({length:40},(_,k)=>`<path d="M${r(k,2)*1080} ${640+r(k,3)*400} l-26 12"/>`).join('')}</g>
   </g>
   <clipPath id="winclip">${[0,1,2,3,4].map(k=>`<rect x="${k*216+18}" y="630" width="180" height="430" rx="18"/>`).join('')}</clipPath>
   ${[0,1,2,3,4].map(k=>`<rect x="${k*216+18}" y="630" width="180" height="430" rx="18" fill="none" stroke="#1a2540" stroke-width="12"/><rect x="${k*216+18}" y="840" width="180" height="10" fill="#1a2540"/>`).join('')}
   <rect x="0" y="1100" width="1080" height="34" fill="#c9c2ab"/>`;
  for(let i=0;i<10;i++){const x=SEAT_X(i), n=10+i, h=(n===hi);
    s+=`<g><rect x="${x-50}" y="610" width="40" height="22" rx="4" fill="${h?'#ffd33d':'#f1ede0'}" stroke="${INK}" stroke-width="3"/>
      <text x="${x-30}" y="628" text-anchor="middle" font-size="19" font-weight="800" fill="${INK}" font-family="Anek,sans-serif">${n}</text>
      <path d="M${x-50} 1128 Q${x-52} 1236 ${x-46} 1262 H${x+46} Q${x+52} 1236 ${x+50} 1128 Q${x} 1112 ${x-50} 1128Z" fill="${h?'#3d6fd0':'#2f5aa8'}" stroke="${INK}" stroke-width="5"/>
      <path d="M${x-34} 1150 V1240 M${x} 1146 V1240 M${x+34} 1150 V1240" stroke="#244786" stroke-width="4"/>
      <rect x="${x-46}" y="1112" width="92" height="14" rx="6" fill="#b6bcc4" stroke="${INK}" stroke-width="3"/></g>`;}
  s+=`<rect x="0" y="1262" width="1080" height="62" fill="#264a8c" stroke="${INK}" stroke-width="5"/>
   <rect x="0" y="1324" width="1080" height="596" fill="#4a4238"/>${Array.from({length:14},(_,k)=>`<path d="M0 ${1360+k*42} H1080" stroke="#3a332b" stroke-width="5"/>`).join('')}
   <rect x="0" y="1324" width="1080" height="30" fill="#2b2620"/>`;
  return s;
}, front(){ return ''; }};

/* ---------------- vehicles ---------------- */
function busSvg(o){ // side view, facing right, local x -500..520, y -420..0 (0 = road)
  const door=o.door==='open';
  let win='';
  for(let k=0;k<7;k++){const x=-450+k*112; const filled=(o.heads??7)>k && k!==o.gap;
    win+=`<g class="win"><rect x="${x}" y="-330" width="96" height="120" rx="10" fill="#ffd98a"/>${filled?`<circle cx="${x+48}" cy="-252" r="24" fill="#3b2a20" opacity=".85"/><rect x="${x+26}" y="-232" width="44" height="22" rx="8" fill="#3b2a20" opacity=".85"/>`:''}</g><rect x="${x}" y="-330" width="96" height="120" rx="10" fill="#0c1220" class="winoff" opacity="0"/><rect x="${x}" y="-330" width="96" height="120" rx="10" fill="none" stroke="${INK}" stroke-width="5"/>`;}
  return `<g class="bus">
   <path class="beam" d="M512 -110 L1400 -230 L1400 60Z" fill="url(#beamR)" style="mix-blend-mode:screen"/>
   <ellipse cx="0" cy="6" rx="540" ry="26" fill="rgba(0,0,0,.55)"/>
   <rect x="-510" y="-400" width="1030" height="360" rx="34" fill="#f1e9d6" stroke="${INK}" stroke-width="6"/>
   <rect x="-500" y="-420" width="980" height="30" rx="12" fill="#3a3f48" stroke="${INK}" stroke-width="5"/>
   <rect x="-506" y="-180" width="1022" height="22" fill="#2a5fb0"/><rect x="-506" y="-158" width="1022" height="110" fill="#c8202f"/>
   <path d="M-506 -120 Q0 -150 516 -96" stroke="#f2c230" stroke-width="10" fill="none"/>
   ${win}
   <rect x="-320" y="-388" width="300" height="40" rx="6" fill="#16181d" stroke="${INK}" stroke-width="4"/>${Array.from({length:12},(_,k)=>`<circle cx="${-300+k*24}" cy="-368" r="5" fill="#ff9a2e" class="led"/>`).join('')}
   <g class="door"><rect x="352" y="-350" width="96" height="300" rx="6" fill="${door?'#0d0f14':'#e6dcc2'}" stroke="${INK}" stroke-width="5"/>
     ${door?`<rect x="360" y="-120" width="80" height="16" fill="#3a3f48"/><rect x="360" y="-70" width="80" height="16" fill="#3a3f48"/><rect x="356" y="-344" width="88" height="200" fill="#ffd98a" opacity=".35"/>`:`<rect x="366" y="-330" width="68" height="110" rx="6" fill="#ffd98a"/><path d="M400 -340 V-56" stroke="${INK}" stroke-width="4"/>`}</g>
   <path d="M456 -390 Q520 -380 520 -300 L520 -60 L456 -60Z" fill="#1b2f4f" stroke="${INK}" stroke-width="5"/>
   <path d="M466 -370 L506 -360 L506 -250 L466 -250Z" fill="#9fc0e8" opacity=".35"/>
   <rect x="496" y="-128" width="26" height="34" rx="6" fill="#fff3b0" stroke="${INK}" stroke-width="3"/>
   <rect x="-518" y="-128" width="16" height="34" rx="4" fill="#ff3030" stroke="${INK}" stroke-width="3"/>
   <circle cx="-518" cy="-110" r="40" fill="#ff3030" opacity=".18"/>
   ${[-320,300].map(x=>`<g transform="translate(${x} -30)"><circle r="68" fill="#101114"/><g class="wheel"><circle r="40" fill="#7d8590" stroke="${INK}" stroke-width="5"/>${[0,60,120].map(a=>`<path d="M0 -36 V36" stroke="${INK}" stroke-width="7" transform="rotate(${a})"/>`).join('')}<circle r="10" fill="${INK}"/></g></g>`).join('')}
  </g>`;
}
function vehicleSvg(v){ return v.type==='bus'?busSvg(v):''; }

/* ---------------- extras (generic passengers) ---------------- */
const SHIRTS=['#d9534f','#5b8def','#e3c46b','#6bb38a','#c47ad1','#e8e2d0','#7f8c8d','#f0a35e','#4fb3bf','#a0522d'];
function extraLook(k){
  const woman=r(k,21)<.4, hair=woman?(r(k,22)<.5?'long':'bun'):['short','side','bald','white','curly'][Math.floor(r(k,23)*5)];
  const lk={skin:Math.floor(r(k,24)*4),hair,hair_color:hair==='white'?'#ddd':'#1c1410',shirt:SHIRTS[Math.floor(r(k,25)*10)],pants:'#2d2f3a',
    mustache:!woman&&r(k,26)<.5, beard:!woman&&r(k,27)<.2, glasses:r(k,28)<.2};
  if(woman){lk.outfit='saree';lk.saree=SHIRTS[Math.floor(r(k,29)*10)];lk.blouse='#333';lk.border='#e6c34a';lk.bindi=r(k,30)<.5;}
  else if(r(k,31)<.35) lk.lower='lungi';
  return lk;
}

/* ---------------- inserts (full-frame close-ups of story objects) ---------------- */
function insertSvg(ins){
  if(ins.type==='ticket'){
    const rows=ins.rows||[];
    return `<g class="ins"><rect x="-430" y="-300" width="860" height="600" rx="10" fill="#f3e6c0" stroke="#6e5a22" stroke-width="6"/>
     ${Array.from({length:16},(_,k)=>`<circle cx="${-400+k*53}" cy="-300" r="9" fill="#05070d"/><circle cx="${-400+k*53}" cy="300" r="9" fill="#05070d"/>`).join('')}
     <rect x="-430" y="-290" width="860" height="110" fill="#2d5a3d"/>
     <text x="0" y="-215" text-anchor="middle" font-size="58" font-weight="800" fill="#f3e6c0" font-family="Anek,sans-serif">${ins.title||'TRAIN TICKET'}</text>
     ${rows.map((rw,k)=>`<g class="row" data-k="${k}"><text x="-370" y="${-90+k*110}" font-size="40" font-weight="700" fill="#6e5a22" font-family="Anek,sans-serif">${rw[0]}</text>
        <text x="-90" y="${-90+k*110}" font-size="64" font-weight="800" fill="#1d1a12" font-family="Anek,sans-serif">${rw[1]}</text>
        <ellipse class="ring" cx="${-90+rw[1].length*19}" cy="${-110+k*110}" rx="${70+rw[1].length*20}" ry="54" fill="none" stroke="#d41f2a" stroke-width="9" stroke-dasharray="1400" stroke-dashoffset="1400" transform="rotate(-3 0 ${-110+k*110})"/></g>`).join('')}
     <path d="M-430 230 H430" stroke="#6e5a22" stroke-width="3" stroke-dasharray="14 10"/>
     ${Array.from({length:30},(_,k)=>`<rect x="${-380+k*25}" y="245" width="${r(k,40)<.5?6:12}" height="40" fill="#1d1a12"/>`).join('')}
     <path d="M-300 -60 q120 40 260 -10 q140 -50 300 20" stroke="#5a7ab0" stroke-width="40" opacity=".12" fill="none"/></g>`;
  }
  if(ins.type==='door'){ // close-up of the bus side: closed front door between lit windows, rain running down
    const win=x=>`<rect x="${x}" y="-430" width="230" height="300" rx="16" fill="#ffd98a" stroke="${INK}" stroke-width="8"/><circle cx="${x+115}" cy="-280" r="58" fill="#3b2a20" opacity=".85"/><rect x="${x+60}" y="-232" width="110" height="102" rx="20" fill="#3b2a20" opacity=".85"/>`;
    return `<g class="ins"><rect x="-620" y="-620" width="1240" height="1180" fill="#f1e9d6" stroke="${INK}" stroke-width="8"/>
      ${win(-580)}${win(350)}
      <rect x="-620" y="200" width="1240" height="40" fill="#2a5fb0"/><rect x="-620" y="240" width="1240" height="200" fill="#c8202f"/><path d="M-620 300 Q0 260 620 320" stroke="#f2c230" stroke-width="16" fill="none"/>
      <rect x="-240" y="-560" width="480" height="1040" rx="12" fill="#e6dcc2" stroke="${INK}" stroke-width="10"/>
      <rect x="-200" y="-520" width="180" height="420" rx="10" fill="#ffd98a" stroke="${INK}" stroke-width="6"/><rect x="20" y="-520" width="180" height="420" rx="10" fill="#ffd98a" stroke="${INK}" stroke-width="6"/>
      <path d="M0 -560 V480" stroke="${INK}" stroke-width="10"/><rect x="-60" y="-20" width="120" height="34" rx="10" fill="#7d8590" stroke="${INK}" stroke-width="6"/>
      <rect x="-240" y="480" width="480" height="60" fill="#2b2f38" stroke="${INK}" stroke-width="6"/>
      <g stroke="rgba(210,230,255,.55)" stroke-width="5" stroke-linecap="round">${Array.from({length:34},(_,k)=>`<path d="M${-600+r(k,50)*1200} ${-600+r(k,51)*1100} v${40+r(k,52)*90}"/>`).join('')}</g>
      <circle cx="0" cy="-310" r="520" fill="#9fc0e8" opacity=".06"/></g>`;
  }
  if(ins.type==='latch'){ // close-up of the bus's red-framed emergency window and its latch, with fresh bright scratch marks (ringed)
    const scr=Array.from({length:9},(_,k)=>{const x=-120+r(k,60)*230, y=262+r(k,61)*110, a=-30+r(k,62)*60, L=40+r(k,63)*60;
      return `<path d="M${x.toFixed(0)} ${y.toFixed(0)} l${(Math.cos(a*Math.PI/180)*L).toFixed(0)} ${(Math.sin(a*Math.PI/180)*L).toFixed(0)}" stroke="#f4f8ff" stroke-width="${k%3?4:6}" stroke-linecap="round"/>`;}).join('');
    return `<g class="ins"><g transform="scale(.74) translate(0 120)"><rect x="-560" y="-760" width="1120" height="1300" rx="8" fill="#2f4a7a" stroke="${INK}" stroke-width="8"/>
      <rect x="-450" y="-680" width="900" height="980" rx="26" fill="#c8202f" stroke="${INK}" stroke-width="8"/>
      <rect x="-410" y="-640" width="820" height="900" rx="20" fill="url(#glass)" stroke="#1a2540" stroke-width="10"/>
      <g stroke="rgba(210,230,255,.5)" stroke-width="5" stroke-linecap="round">${Array.from({length:22},(_,k)=>`<path d="M${-390+r(k,70)*780} ${-620+r(k,71)*760} v${40+r(k,72)*80}"/>`).join('')}</g>
      <circle cx="260" cy="-420" r="16" fill="#ffd27a"/><circle cx="260" cy="-420" r="70" fill="#ffd27a" opacity=".15"/>
      <rect x="-210" y="-740" width="420" height="50" rx="8" fill="#c8202f" stroke="${INK}" stroke-width="5"/>
      <text x="0" y="-702" text-anchor="middle" font-size="34" font-weight="800" fill="#fff" font-family="Anek,sans-serif">EMERGENCY EXIT</text>
      <rect x="-170" y="240" width="340" height="150" rx="14" fill="#7d8590" stroke="${INK}" stroke-width="7"/>
      <rect x="-130" y="282" width="300" height="46" rx="22" fill="#c3cad3" stroke="${INK}" stroke-width="7" transform="rotate(-6 -110 305)"/>
      <circle cx="-110" cy="305" r="30" fill="#5d646e" stroke="${INK}" stroke-width="7"/><circle cx="-110" cy="305" r="9" fill="${INK}"/>
      ${[-140,140].map(x=>`<circle cx="${x}" cy="365" r="9" fill="#4a5059" stroke="${INK}" stroke-width="3"/>`).join('')}
      ${scr}<circle cx="60" cy="300" r="10" fill="#fff" opacity=".9"/><circle cx="60" cy="300" r="34" fill="#fff" opacity=".18"/>
      <ellipse class="ring" cx="0" cy="315" rx="250" ry="125" fill="none" stroke="#d41f2a" stroke-width="10" stroke-dasharray="1400" stroke-dashoffset="1400" transform="rotate(-4 0 315)"/></g></g>`;
  }
  if(ins.type==='cctv'){ // a highway CCTV monitor: grey night image of the bus passing, heads in 10 windows ringed one by one (count)
    const n=ins.windows||10, heads=ins.heads??9, extra=ins.extra||[], W=76, x0=-(n*W)/2;
    let win='', rings='';
    for(let k=0;k<n;k++){const x=x0+k*W+6, filled=k<heads||extra.includes(k), ex=extra.includes(k);
      win+=`<rect x="${x}" y="-150" width="${W-12}" height="92" rx="8" fill="#b9bda8"/>${filled?`<circle cx="${x+(W-12)/2}" cy="-102" r="19" fill="#1e221f"/><rect x="${x+(W-12)/2-18}" y="-86" width="36" height="28" rx="8" fill="#1e221f"/>`:''}<rect x="${x}" y="-150" width="${W-12}" height="92" rx="8" fill="none" stroke="#0b0d0c" stroke-width="5"/>`;
      if(filled) rings+=`<ellipse class="ring" cx="${x+(W-12)/2}" cy="-96" rx="${ex?40:33}" ry="${ex?52:44}" fill="none" stroke="${ex?'#ff2b2b':'#e0453c'}" stroke-width="${ex?10:6}" stroke-dasharray="1400" stroke-dashoffset="1400"/>`;}
    return `<g class="ins"><rect x="-500" y="-470" width="1000" height="900" rx="34" fill="#1b1d22" stroke="#050608" stroke-width="10"/>
      <rect x="-460" y="-430" width="920" height="760" rx="12" fill="#18211c"/>
      <path d="M-460 -120 L-300 -250 L-160 -170 L0 -300 L180 -190 L330 -270 L460 -160 V60 H-460Z" fill="#0f1612"/>
      <rect x="-460" y="40" width="920" height="290" fill="#232a26"/><path d="M-460 180 H460" stroke="#6f776f" stroke-width="6" stroke-dasharray="50 40"/>
      <g transform="translate(0 30)"><rect x="${x0-30}" y="-190" width="${n*W+60}" height="190" rx="22" fill="#8d9186" stroke="#0b0d0c" stroke-width="6"/>
       <rect x="${x0-30}" y="-46" width="${n*W+60}" height="22" fill="#4f544d"/>${win}
       ${[x0+40,-x0-40].map(x=>`<circle cx="${x}" cy="4" r="34" fill="#0b0d0c"/>`).join('')}${rings}</g>
      ${Array.from({length:38},(_,k)=>`<rect x="-460" y="${-430+k*20}" width="920" height="4" fill="#fff" opacity=".04"/>`).join('')}
      <rect x="-460" y="-430" width="920" height="760" rx="12" fill="none" stroke="#3a3f48" stroke-width="6"/>
      <circle cx="-410" cy="-384" r="12" fill="#ff2b2b"/>
      <text x="-388" y="-372" font-size="34" font-weight="800" fill="#e8ece6" font-family="Anek,sans-serif">REC  ${ins.cam||'CAM 06'}</text>
      <text x="430" y="-372" text-anchor="end" font-size="34" font-weight="700" fill="#e8ece6" font-family="Anek,sans-serif">${ins.time||'23:47:10'}</text>
      <rect x="-440" y="248" width="${(ins.label||'BEND 6').length*30+40}" height="64" rx="8" fill="#000" opacity=".55"/>
      <text x="-420" y="295" font-size="46" font-weight="800" fill="#ffd33d" font-family="Anek,sans-serif">${ins.label||'BEND 6'}</text>
      <circle cx="380" cy="365" r="14" fill="#2b9e4b"/><rect x="-80" y="350" width="160" height="26" rx="8" fill="#2a2d33"/></g>`;
  }
  return '';
}

window.SETS=SETS; window.STORYKIT={busSvg,vehicleSvg,extraLook,insertSvg,DEFS,SEAT_X,SEAT_FLOOR,SEAT_S};
})();
