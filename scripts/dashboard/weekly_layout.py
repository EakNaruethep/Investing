#!/usr/bin/env python3
"""Tabbed layout of output/reports/weekly-report.html (Eak asked 2026-12-05).

The report is split into <section class="tab" id="tab-..." data-label="..."> blocks; a script
builds the tab bar from them, so a weekly review only has to keep the sections. Tab 1 is the
summary. Links to an id inside another tab (evidence links a.ev included) switch to that tab.

This file owns three blocks that refresh_weekly.py rewrites on every run:
  * the tab CSS  (between /*TABS-CSS:START*/ and /*TABS-CSS:END*/ in <style>)
  * the tab and Buffett scripts (between <!--WEEKLY-JS:START--> and <!--WEEKLY-JS:END-->)
  * the data block  const B={...};  with the Buffett 17-row results at the live price
The Buffett rows are a second opinion only. Eak's buy signal stays rules A-D (CLAUDE.md).

migrate(h) turns the old one-page layout (16 Nov format, parts 1 + appendix ก-ซ) into tabs.
It is idempotent: a report that already has tabs is returned unchanged.
"""
import json, re

TABS = [  # id, label
    ('tab-sum', 'สรุป'),
    ('tab-a', 'A ราคาและมูลค่า'),
    ('tab-b', 'B คุณภาพ เงินสด หนี้'),
    ('tab-cd', 'C·D สูตรและความเสี่ยง'),
    ('tab-rules', 'กฎรวม Eak + Buffett'),
    ('tab-stocks', 'รายตัว'),
    ('tab-method', 'วิธีคิดและคะแนน'),
]

TAB_CSS = """/*TABS-CSS:START*/
#tabbar{position:sticky;top:0;z-index:20;display:flex;gap:2px;overflow-x:auto;margin:12px 0 0;padding:6px 0 0;background:var(--bg);border-bottom:1px solid var(--border);scrollbar-width:thin}
#tabbar button{flex:none;font:inherit;font-size:13px;color:var(--text-secondary);background:transparent;border:1px solid transparent;border-bottom:none;border-radius:4px 4px 0 0;padding:7px 14px;cursor:pointer;white-space:nowrap}
#tabbar button:hover{color:var(--text-primary);background:var(--surface-1)}
#tabbar button.on{color:var(--text-primary);background:var(--surface-1);border-color:var(--border);box-shadow:inset 0 2px 0 #ff9830;margin-bottom:-1px}
#tabbar button .n{display:inline-block;min-width:18px;margin-left:6px;padding:0 5px;border-radius:2px;font-size:11px;background:var(--surface-2);color:var(--text-muted)}
section.tab{display:none;padding-top:4px}
section.tab.on{display:block}
section.tab>h2:first-child{margin-top:16px}
.tabnext{display:flex;justify-content:space-between;gap:8px;margin-top:28px;font-size:12.5px}
.tabnext a{color:var(--text-secondary);text-decoration:none;border:1px solid var(--border);border-radius:2px;padding:5px 10px;background:var(--surface-1)}
.tabnext a:hover{color:var(--text-primary)}
.sumgrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(340px,1fr));gap:8px;margin-top:10px}
.bx td,.bx th{padding:6px 7px}
.bx td.ok{color:var(--good)} .bx td.no{color:var(--bad)} .bx td.na{color:var(--text-muted)}
.bx td.ok,.bx td.no,.bx td.na{text-align:left;white-space:normal;min-width:84px;font-size:11.5px}
.bx td.crit{text-align:left;white-space:normal;min-width:200px;position:sticky;left:0;background:var(--surface-1);z-index:1}
.bx tr.sep td{background:var(--surface-2);color:var(--text-primary);font-weight:500;text-align:left}
.bx tr.eak td.crit{border-left:3px solid #ff9830}
.bx tr.buf td.crit{border-left:3px solid var(--s3)}
.bx tr.tot td{border-top:1px solid var(--border);font-weight:500}
.bx .must{display:inline-block;font-size:10.5px;padding:0 5px;border-radius:2px;background:var(--bad-bg);color:var(--bad);margin-left:4px}
.bx .add{display:inline-block;font-size:10.5px;padding:0 5px;border-radius:2px;background:var(--warn-bg);color:var(--warn);margin-left:4px}
.src{display:inline-block;font-size:10.5px;padding:0 5px;border-radius:2px;margin-right:4px}
.src.e{background:#3a2a12;color:#ff9830}.src.b{background:#14243d;color:#8ab8ff}
@media print{#tabbar,.tabnext{display:none}section.tab{display:block!important}}
/*TABS-CSS:END*/"""

WEEKLY_JS = r"""<!--WEEKLY-JS:START-->
<script>
// Buffett 17-row check at the live price (written by refresh_weekly.py from data/buffett.json)
const B=__B__;
(()=>{
const $=id=>document.getElementById(id), TT=Object.keys(S);
const fx=(v,d=2)=>v==null?'—':v.toLocaleString('en-US',{minimumFractionDigits:d,maximumFractionDigits:d});
const DEC={buy:['b-good','ซื้อ'],watch:['b-warn','Watchlist รอราคา'],skip:['b-bad','ข้าม']};
// Eak's signal per stock: taken from the signal table script (window.SIGR) or recomputed the same way
const HOLD=(window.SIGD)||{};
const sig=t=>{if(window.SIGR&&SIGR[t])return SIGR[t];const d=S[t],c=!d.flag&&!d.na,dd=!HOLD[t],a=!d.na&&d.price<=d.buy,b1=!!d.gate,b2=d.total1>=7.5;
 let k,l,cls;if(!c){k='c';l=d.na?'ใช้สูตรไม่ได้ (ขาดทุน)':'ไม่ใช้สูตร (ข้อ C)';cls='warn'}else if(!dd){k='d';l='รอเรื่องค้าง (ข้อ D)';cls='warn'}else if(a&&b1){k='t1';l='ระดับ 1: ซื้อเต็ม';cls='good'}else if(a&&b2){k='t2';l='ระดับ 2: ทยอยซื้อ';cls='good'}else if(!b1&&!b2){k='bad';l='ไม่ผ่านด่านคุณภาพ';cls='bad'}else{k='wait';l='รอราคา';cls='warn'}
 return {c,dd,a,b1,b2,k,l,cls}};
const R=B.r||{};
const C=n=>(B.crit||[]).find(c=>c.n===n)||{};
const bc=(t,n)=>R[t]?R[t].C[n-1]:null;
const yes=ok=>ok?'✓':'✗';

// ---- summary: distance to buy price chart (how far the price must fall to reach the buy price) ----
(()=>{const box=$('sumdist');if(!box)return;
 const rows=TT.filter(t=>!S[t].na&&S[t].buy).map(t=>({t,g:Math.max(0,1-S[t].buy/S[t].price),s:sig(t)})).sort((a,b)=>a.g-b.g);
 const w=720,lh=28,top=26,l=64,r=150,h=top+rows.length*lh+26;
 const sx=v=>l+Math.max(0,Math.min(v,1))*(w-l-r);
 let s=`<svg viewBox="0 0 ${w} ${h}" role="img" aria-label="ราคาต้องลงอีกกี่เปอร์เซ็นต์จึงถึงราคาซื้อ">`;
 for(let v=0;v<=1.0001;v+=0.2)s+=`<line x1="${sx(v)}" x2="${sx(v)}" y1="${top-6}" y2="${h-22}" stroke="var(--grid)"/><text x="${sx(v)}" y="${h-6}" fill="var(--text-muted)" font-size="11" text-anchor="middle">${Math.round(v*100)}%</text>`;
 s+=`<line x1="${sx(0.1)}" x2="${sx(0.1)}" y1="${top-12}" y2="${h-22}" stroke="var(--warn)" stroke-dasharray="4 3"/><text x="${sx(0.1)+4}" y="${top-14}" fill="var(--warn)" font-size="11">ลงอีก 10%</text>`;
 rows.forEach((x,i)=>{const y=top+i*lh,c=x.g<=0?'var(--good)':x.g<=0.1?'var(--warn)':'var(--bad)',gate=x.s.b1||x.s.b2;
  s+=`<text x="${l-8}" y="${y+15}" fill="var(--text-primary)" font-size="12" text-anchor="end">${x.t}</text>`;
  s+=`<rect x="${l}" y="${y+2}" width="${Math.max(3,sx(x.g)-l)}" height="18" rx="2" fill="${c}" opacity="${gate?.9:.4}"><title>${x.t}: ราคา $${fx(S[x.t].price)} · ราคาซื้อ $${fx(S[x.t].buy)}</title></rect>`;
  s+=`<text x="${sx(x.g)+6}" y="${y+15}" fill="var(--text-secondary)" font-size="12">${x.g<=0?'ถึงราคาซื้อแล้ว':'ต้องลงอีก '+Math.round(x.g*100)+'%'}${gate?'':' · ไม่ผ่าน B'}${x.s.c?'':' · ติดข้อ C สูตรใช้ไม่ได้'}</text>`});
 box.innerHTML=s+'</svg>';})();

// ---- summary: second opinion table ----
(()=>{const box=$('sumbuf');if(!box)return;
 const ord=['t1','t2','wait','d','c','bad'];
 const ts=[...TT].sort((x,y)=>ord.indexOf(sig(x).k)-ord.indexOf(sig(y).k)||((R[y]?R[y].q:-1)-(R[x]?R[x].q:-1)));
 let h='<tr><th>หุ้น</th><th style="text-align:left">สัญญาณ Eak (กฎ A–D) · ตัวตัดสิน</th><th>Buffett คุณภาพ<br>ข้อ 1–14</th><th>ข้อบังคับ<br>3 · 6 · 8</th><th>Buffett ราคา<br>15 + (16 หรือ 17)</th><th>ความเห็น Buffett</th><th>ข้อเสนอเสริม<br>10 capex · 13 dilution</th><th style="text-align:left">สองชุดเห็นตรงกันไหม</th></tr>';
 for(const t of ts){const s=sig(t),r=R[t];
  if(!r){h+=`<tr><td><b>${t}</b></td><td style="text-align:left"><span class="badge b-${s.cls}">${s.l}</span></td><td colspan="6" class="muted" style="text-align:left;white-space:normal">${(B.notCovered||{})[t]||'ไม่มีข้อมูล Buffett'}</td></tr>`;continue}
  const eBuy=s.k==='t1'||s.k==='t2', bBuy=r.dec==='buy', eQ=s.b1||s.b2;
  let agree;
  if(eBuy&&bBuy)agree='<span class="badge b-good">ตรงกัน: ซื้อ</span>';
  else if(!eBuy&&!bBuy)agree=(eQ===r.qp)?`<span class="badge b-good">ตรงกัน: ยังไม่ซื้อ</span><br><span class="muted">${r.qp?'ทั้งคู่ว่าธุรกิจผ่าน รอราคา':'ทั้งคู่ว่าธุรกิจไม่ผ่าน'}</span>`
   :`<span class="badge b-warn">ตรงกัน: ยังไม่ซื้อ</span><br><span class="muted">${eQ?'Eak ว่าธุรกิจผ่าน แต่ Buffett ไม่ผ่าน ('+r.fail.join(', ')+')':'Buffett ว่าธุรกิจผ่าน แต่ด่าน B ของ Eak ไม่ผ่าน'}</span>`;
  else if(eBuy)agree=`<span class="badge b-warn">ต่างกัน</span><br><span class="muted">Eak ซื้อ แต่ Buffett ${r.qp?'ยังไม่ผ่านด่านราคา':'ไม่ผ่านด่านคุณภาพ'} → ซื้อได้ตามกฎ A–D ควรอ่านข้อที่ตก</span>`;
  else agree=`<span class="badge b-warn">ต่างกัน</span><br><span class="muted">Buffett ว่าซื้อได้ แต่ Eak ${s.l} → ยึดกฎ A–D ไม่ซื้อ</span>`;
  const m=r.must?'✓ ✓ ✓':[3,6,8].map(n=>yes(bc(t,n).ok)).join(' ');
  const p=bc(t,15).ok?(r.pp?'✓ ผ่าน':'✗ ข้อ 15 ผ่าน แต่ 16/17 ไม่ผ่าน'):'✗ ข้อ 15 ไม่ผ่าน';
  h+=`<tr><td><b>${t}</b><br><span class="muted">${S[t].name}</span></td><td style="text-align:left"><span class="badge b-${s.cls}">${s.l}</span></td>`
   +`<td><a href="#bx-${t}">${r.q}/14</a></td><td style="color:${r.must?'var(--good)':'var(--bad)'}">${m}</td><td style="text-align:left;white-space:normal;color:${r.pp?'var(--good)':'var(--text-secondary)'}">${p}</td>`
   +`<td><span class="badge ${DEC[r.dec][0]}">${DEC[r.dec][1]}</span></td>`
   +`<td>${yes(bc(t,10).ok)} ${bc(t,10).v} · ${yes(bc(t,13).ok)} ${bc(t,13).v}</td><td style="text-align:left;white-space:normal;min-width:200px">${agree}</td></tr>`}
 box.innerHTML=h;
 const n=k=>TT.filter(t=>R[t]&&R[t].dec===k);
 const sb=$('sumbufnote');if(sb)sb.innerHTML=`เกณฑ์ Buffett ณ ราคาล่าสุด: ซื้อ ${n('buy').join(', ')||'ไม่มี'} · Watchlist ${n('watch').join(', ')||'ไม่มี'} · ข้าม ${n('skip').join(', ')||'ไม่มี'} · พันธบัตร 10 ปี ${fx(B.tnx)}% · ข้อมูลงบ ${B.built||''}`;})();

// ---- combined rules tab: Eak's rules and Buffett rows side by side, by category ----
(()=>{const box=$('bxtbl');if(!box)return;
 const cats=[['price','ราคาและมูลค่า','กฎ A · Buffett 15–17'],['quality','คุณภาพและผลตอบแทน','ประตู q · Buffett 1–4'],['cash','กระแสเงินสด','ประตู cf · Buffett 8–10'],['debt','หนี้สิน','ประตู bs · Buffett 5–7'],['growth','การเติบโตและการใช้สูตร','กฎ C · Buffett 11'],['mgmt','ผู้บริหารและเหตุการณ์','กฎ D · Buffett 12–14']];
 const pair={2:'q (op margin)',3:'q (ROE)',6:'bs',8:'cf',9:'cf',11:'กฎ C',15:'กฎ A'};
 const EAK={
  price:[['กฎ A ระดับ 1: ราคา ≤ 0.70 × V (Y = max(Aaa, 4.4%))',t=>S[t].na?null:[S[t].price<=S[t].buy,`P/V ${fx(S[t].pv)} · ซื้อที่ $${fx(S[t].buy,0)}`]]],
  quality:[['ประตู q ≥ 6 (op margin ÷ 40% กับ ROE ÷ 35%)',t=>[S[t].q>=6,`q ${S[t].q}`]],['คะแนนธุรกิจหลัก (น้ำหนัก 10)',t=>[S[t].core>=5,`core ${S[t].core}`]]],
  cash:[['ประตู cf ≥ 5 (FCF ÷ กำไร กับ FCF margin)',t=>[S[t].cf>=5,`cf ${S[t].cf}`]]],
  debt:[['ประตู bs ≥ 5 (หนี้สุทธิ ÷ OCF)',t=>[S[t].bs>=5,`bs ${S[t].bs}`]]],
  growth:[['กฎ C: ใช้สูตร Graham ได้',t=>{const s=sig(t);return[s.c,s.c?'ผ่าน':(S[t].fw||'ไม่ผ่าน')]}]],
  mgmt:[['กฎ D: ไม่มีเหตุการณ์ที่ประเมินไม่ได้ค้าง',t=>{const s=sig(t);return[s.dd,s.dd?'ไม่มี':(HOLD[t]||'มีเรื่องค้าง')]}]]};
 const cell=x=>x==null?'<td class="na">–</td>':`<td class="${x[0]?'ok':'no'}">${yes(x[0])} ${x[1]}</td>`;
 let h='<tr><th style="text-align:left">กฎ</th>'+TT.map(t=>`<th id="bx-${t}">${t}</th>`).join('')+'</tr>';
 for(const [k,lbl,sub] of cats){h+=`<tr class="sep"><td colspan="${TT.length+1}">${lbl} <span class="muted">· ${sub}</span></td></tr>`;
  for(const [txt,fn] of EAK[k])h+=`<tr class="eak"><td class="crit"><span class="src e">Eak</span>${txt}</td>${TT.map(t=>cell(fn(t))).join('')}</tr>`;
  for(const c of (B.crit||[]).filter(c=>c.cat===k)){const tag=(B.must||[]).includes(c.n)?'<span class="must">บังคับ</span>':([10,13].includes(c.n)?'<span class="add">เสนอเสริม</span>':'');
   h+=`<tr class="buf"><td class="crit"><span class="src b">Buffett ${c.n}</span><b>${c.m}</b>${tag}${pair[c.n]?` <span class="muted">คู่กับ ${pair[c.n]}</span>`:''}<div class="muted">${c.th} · ${c.per}</div></td>${TT.map(t=>{const x=bc(t,c.n);return x?cell([x.ok,x.v]):'<td class="na">–</td>'}).join('')}</tr>`}}
 h+=`<tr class="tot"><td class="crit">ผลตามกฎ Eak (ตัวตัดสิน)</td>${TT.map(t=>{const s=sig(t);return`<td><span class="badge b-${s.cls}">${s.l}</span></td>`}).join('')}</tr>`;
 h+=`<tr class="tot"><td class="crit">Buffett คุณภาพ (≥ 12/14 และข้อ 3, 6, 8)</td>${TT.map(t=>R[t]?`<td class="${R[t].qp?'ok':'no'}">${yes(R[t].qp)} ${R[t].q}/14</td>`:'<td class="na">–</td>').join('')}</tr>`;
 h+=`<tr class="tot"><td class="crit">Buffett ราคา (ข้อ 15 และ 16 หรือ 17)</td>${TT.map(t=>R[t]?`<td class="${R[t].pp?'ok':'no'}">${yes(R[t].pp)}</td>`:'<td class="na">–</td>').join('')}</tr>`;
 h+=`<tr class="tot"><td class="crit">ความเห็น Buffett (ความเห็นที่สอง)</td>${TT.map(t=>R[t]?`<td><span class="badge ${DEC[R[t].dec][0]}">${DEC[R[t].dec][1]}</span></td>`:'<td class="na">ไม่มีข้อมูล</td>').join('')}</tr>`;
 box.innerHTML=h;
 const nb=$('bxnote');if(nb)nb.innerHTML=`ข้อ 1–14 จากงบประจำปี 10 ปีใน SEC (ตัด one-off ตามที่ระบุ) · ข้อ 12, 15–17 คิดใหม่ทุกครั้งด้วยราคาล่าสุด · ข้อ 16 ใช้พันธบัตร 10 ปี ${fx(B.tnx)}% · ดึงงบเมื่อ ${B.built||'—'} · ${Object.entries(B.notCovered||{}).map(([t,x])=>`<b>${t}</b>: ${x}`).join(' · ')}`;})();
})();

// ---- tabs: one section shows at a time; links into another tab switch to it ----
(()=>{const secs=[...document.querySelectorAll('section.tab')],bar=document.getElementById('tabbar');if(!bar||!secs.length)return;
 bar.innerHTML=secs.map(s=>`<button type="button" data-t="${s.id}">${s.dataset.label}</button>`).join('');
 secs.forEach((s,i)=>{const p=secs[i-1],n=secs[i+1];const d=document.createElement('div');d.className='tabnext';
  d.innerHTML=(p?`<a href="#${p.id}">← ${p.dataset.label}</a>`:'<span></span>')+(n?`<a href="#${n.id}">${n.dataset.label} →</a>`:'<span></span>');s.appendChild(d)});
 const show=id=>{secs.forEach(s=>s.classList.toggle('on',s.id===id));bar.querySelectorAll('button').forEach(b=>b.classList.toggle('on',b.dataset.t===id))};
 const secOf=el=>el?(el.matches('section.tab')?el:el.closest('section.tab')):null;
 const go=hash=>{const el=hash&&hash.length>1?document.getElementById(decodeURIComponent(hash.slice(1))):null,s=secOf(el)||secs[0];show(s.id);
  if(el&&el!==s)requestAnimationFrame(()=>el.scrollIntoView({block:'start'}));else if(el===s)window.scrollTo(0,bar.offsetTop-4)};
 bar.addEventListener('click',e=>{const b=e.target.closest('button');if(b){e.preventDefault();history.replaceState(null,'','#'+b.dataset.t);go('#'+b.dataset.t)}});
 document.addEventListener('click',e=>{const a=e.target.closest('a[href^="#"]');if(!a||a.closest('#tabbar'))return;const h=a.getAttribute('href'),el=h.length>1&&document.getElementById(h.slice(1));if(!el)return;
  const s=secOf(el);if(s&&!s.classList.contains('on')){e.preventDefault();show(s.id);if(location.hash===h)go(h);else location.hash=h}});
 addEventListener('hashchange',()=>go(location.hash));go(location.hash);})();
</script>
<!--WEEKLY-JS:END-->"""


def _cut(h, start, end):
    """Return (text from start up to end, rest); raise if the anchor is missing."""
    i = h.find(start)
    j = h.find(end, i + len(start)) if i >= 0 else -1
    if i < 0 or j < 0:
        raise ValueError(f'layout anchor not found: {start!r} … {end!r}')
    return h[i:j]


def migrate(h):
    if 'class="tab"' in h:
        return h
    body_start = h.index('<nav class="nav">')
    nav_end = h.index('</nav>', body_start) + len('</nav>')
    tip = h.index('<div id="tip"></div>')
    head, body, tail = h[:body_start], h[nav_end:tip], h[tip:]
    g = lambda a, b: _cut(body, a, b)
    status = g('<h2 id="status"', '<div class="part" id="method">')
    s11 = g('<h2>1.1 ', '<h2>1.2 ')
    s12 = g('<h2>1.2 ', '<h2>1.3 ')
    s13 = g('<h2>1.3 ', '<h2>1.4 ')
    s14 = g('<h2>1.4 ', '<h2>1.5 ')
    s15 = g('<h2>1.5 ', '<div class="appx">')
    a_k = g('<h2>ก. ', '<h2>ข. ')
    a_kh = g('<h2>ข. ', '<h2>ค. ')
    a_kk = g('<h2>ค. ', '<h2>ง. ')
    a_ng = g('<h2>ง. ', '<h2>จ. ')
    a_ch = g('<h2>จ. ', '<h2>ฉ. ')
    a_chh = g('<h2>ฉ. ', '<h2>ช. ')
    a_chc = g('<h2>ช. ', '<h2>ซ. ')
    a_s = g('<h2>ซ. ', '<h2>แหล่งข้อมูล')
    src = body[body.index('<h2>แหล่งข้อมูล'):]
    # drop the closing </div> of the appendix wrapper and of .wrap; .wrap is closed again below
    src = re.sub(r'</div>\s*</div>\s*$', '', src.rstrip())
    # old section numbers no longer match the tabs: keep the titles, drop "1.2" / "ก." style prefixes
    ren = lambda s: re.sub(r'<h2>(?:\d\.\d|[ก-ฮ]\.) ', '<h2>', s, count=1)

    summary = (status.replace('<h2 id="status" style="margin-top:22px">สถานะสัญญาณวันนี้</h2>',
                              '<h2 id="status">สถานะสัญญาณวันนี้ (ตัดสินด้วยกฎ A–D ของ Eak)</h2>')
               .replace('กติกาเต็มอยู่ในส่วนที่ 1', 'กติกาเต็มอยู่ในแท็บ <a href="#tab-method">วิธีคิดและคะแนน</a>'))
    summary += """
<div class="sumgrid">
<div class="card"><h3>ราคาห่างราคาซื้อเท่าไร</h3><p class="muted">ราคาต้องลงอีกกี่ % จึงถึงราคาซื้อ (0.70 × V) · ยิ่งสั้นยิ่งใกล้ · เขียว = ถึงราคาซื้อแล้ว · เหลือง = ห่างไม่เกิน 10% · สีจาง = ยังไม่ผ่านข้อ B · SpaceX ไม่มีราคาซื้อ (ขาดทุน)</p><div id="sumdist"></div></div>
<div class="card"><h3>อ่านแท็บอื่น</h3><ul style="margin:4px 0">
<li><a href="#tab-a">A ราคาและมูลค่า</a>: มูลค่า Graham, ราคาซื้อ และการตัดรายการพิเศษออกจาก EPS</li>
<li><a href="#tab-b">B คุณภาพ เงินสด หนี้</a>: ด่านคุณภาพ 3 ด่าน กระแสเงินสดรายไตรมาส และงบดุล</li>
<li><a href="#tab-cd">C·D สูตรและความเสี่ยง</a>: ใช้สูตรได้ไหม เรื่องค้าง และแผนที่ความเสี่ยง</li>
<li><a href="#tab-rules">กฎรวม Eak + Buffett</a>: ทุกกฎของ Eak คู่กับเกณฑ์ Buffett 17 ข้อ ทีละหุ้น</li>
<li><a href="#tab-stocks">รายตัว</a>: สรุปรายหุ้นและที่มาของรายได้</li>
<li><a href="#tab-method">วิธีคิดและคะแนน</a>: ขั้นตอนตัดสินใจ การขาย การแจ้งเตือน และคะแนนรวม</li></ul></div>
</div>
<h2 id="second">ความเห็นที่สอง: เกณฑ์ Buffett 20 ข้อ</h2>
<p class="sub">ใช้ตรวจทานเท่านั้น สัญญาณซื้อยังตัดสินด้วยกฎ A–D ของ Eak · Buffett ซื้อเมื่อคุณภาพผ่าน ≥ 12/14 และผ่านข้อบังคับ 3, 6, 8 และราคาผ่านข้อ 15 กับข้อ 16 หรือ 17 · ข้อ 10 และ 13 คือข้อที่เสนอให้เอามาเสริมกฎของ Eak (ยังไม่ได้ใช้ตัดสิน)</p>
<div class="card tblwrap"><table id="sumbuf"></table></div>
<p class="muted" id="sumbufnote"></p>
"""
    rules = """<h2 id="rules">กฎรวม: กฎของ Eak คู่กับเกณฑ์ Buffett</h2>
<div class="callout"><b>วิธีใช้ตารางนี้</b><br>
• แถวส้ม <span class="src e">Eak</span> คือกฎที่ใช้ตัดสินจริง (CLAUDE.md) แถวฟ้า <span class="src b">Buffett</span> คือความเห็นที่สอง ข้อ 18–20 เป็นกฎพอร์ตจึงไม่อยู่ในตาราง<br>
• ประตูคุณภาพ 3 ด่านของ Eak คู่กับข้อบังคับ 3 ข้อของ Buffett พอดี: q ↔ ข้อ 3 (ROE), bs ↔ ข้อ 6 (หนี้), cf ↔ ข้อ 8 (FCF)<br>
• ข้อ 10 (capex) และข้อ 13 (dilution) มีแต่ของ Buffett และช่วยคัดได้จริง จึงติดป้าย "เสนอเสริม" ถ้า Eak ตกลงจะเอาเข้ากฎซื้อ ต้องแก้ CLAUDE.md ก่อน<br>
• ถ้าสองชุดเห็นต่างกัน ยึดกฎ A–D ของ Eak และใช้ข้อที่ Buffett ตกเป็นคำถามที่ต้องหาคำตอบ</div>
<div class="card tblwrap bx" style="margin-top:10px"><table id="bxtbl"></table></div>
<p class="muted" id="bxnote"></p>
<p class="muted">ตารางเทียบกฎทั้งหมด 38 ข้อ (รวมกฎพอร์ต) อยู่ในหน้า "กฎของ Eak เทียบเกณฑ์ Buffett" ลงวันที่ 5 ธ.ค. 2026 · รายงานเต็มของเกณฑ์ Buffett ลงวันที่ 4 ธ.ค. 2026</p>
"""
    sec = lambda i, content: f'<section class="tab" id="{TABS[i][0]}" data-label="{TABS[i][1]}">\n{content.strip()}\n</section>\n\n'
    out = (head + '<nav id="tabbar" aria-label="แท็บรายงาน"></nav>\n\n'
           + sec(0, summary)
           + sec(1, ren(s12) + '\n' + ren(a_k))
           + sec(2, ren(s13) + '\n' + ren(a_kk) + '\n' + ren(a_ng))
           + sec(3, ren(s14) + '\n' + ren(a_chh))
           + sec(4, rules)
           + sec(5, ren(a_chc) + '\n' + ren(a_ch))
           + sec(6, ren(s11) + '\n' + ren(s15) + '\n' + ren(a_kh) + '\n' + ren(a_s) + '\n' + src)
           + '</div>\n' + tail)
    # cross-references that named the old parts
    out = (out.replace('ตัวเลขดิบของกระแสเงินสดและหนี้อยู่ใน appendix ค และ ง',
                       'ตัวเลขดิบของกระแสเงินสดและหนี้อยู่ด้านล่างในแท็บนี้ · กดข้อความที่มี 🔎 เพื่อไปดูหลักฐาน')
              .replace('รายละเอียดการตัดรายการพิเศษอยู่ใน appendix ก', 'รายละเอียดการตัดรายการพิเศษอยู่ด้านล่างในแท็บนี้'))
    # evidence-link helper (from the 25 Nov evidence work) and per-stock card anchors
    if 'const ev=(t,x)=>' not in out:
        out = out.replace("const T=Object.keys(S);",
                          "const T=Object.keys(S);\n// evidence link for a gate reason: FCF claims go to the quarterly cash-flow table, debt to the balance sheet, the rest to the stock's card\n"
                          "const evref=(t,x)=>/FCF|กระแสเงินสด/.test(x)?`#ev-fcf-${t}`:/หนี้|งบดุล/.test(x)?'#bstbl':/ผ่าน:|margin|ROE|ขาดทุน/.test(x)?`#stock-${t}`:'';\n"
                          "const ev=(t,x)=>{const r=evref(t,x);return r?`<a class=\"ev\" href=\"${r}\">${x}</a>`:x};", 1)
        out = out.replace('<div class="card stock"><h3>', '<div class="card stock" id="stock-${t}"><h3>', 1)
        out = out.replace("+cell(r.b1,d.gate?'ผ่าน 3 ด่าน':d.gw.replace('ไม่ผ่าน: ',''))",
                          "+cell(r.b1,d.gate?'ผ่าน 3 ด่าน':ev(t,d.gw.replace('ไม่ผ่าน: ','')))", 1)
        out = out.replace("white-space:normal;min-width:200px\">${d.gw}</td>", "white-space:normal;min-width:200px\">${ev(t,d.gw)}</td>", 1)
    # expose Eak's signal per stock to the summary and rules tab
    if 'window.SIGR=R' not in out:
        out = out.replace("$('sigtbl').innerHTML=st;", "$('sigtbl').innerHTML=st;window.SIGR=R;window.SIGD=Dx;", 1)
    return out


def apply(h, bdata):
    """Write the owned CSS, scripts and B block. bdata = dict for const B."""
    h = re.sub(r'/\*TABS-CSS:START\*/.*?/\*TABS-CSS:END\*/\n?', '', h, flags=re.S)
    h = h.replace('</style>', TAB_CSS + '\n</style>', 1)
    h = re.sub(r'<!--WEEKLY-JS:START-->.*?<!--WEEKLY-JS:END-->\n?', '', h, flags=re.S)
    js = WEEKLY_JS.replace('__B__', json.dumps(bdata, ensure_ascii=False))
    h = h.replace('</body>', js + '\n</body>', 1)
    missing = [i for i, _ in TABS if f'id="{i}"' not in h]
    for need in ('id="tabbar"', 'id="sumbuf"', 'id="bxtbl"', 'window.SIGR=R'):
        if need not in h:
            missing.append(need)
    return h, missing
