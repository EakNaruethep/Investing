import json, datetime as dt, html
W='/tmp/claude-0/-home-user/e7b4799d-bab2-5dfe-a170-f29e50a497a8/scratchpad/work/'
R=json.load(open(W+'raw.json'));res=json.load(open(W+'res.json'));tnx=R['tnx']
S={s['t']:s for s in R['stocks']}
COL={'AAPL':'#5794f2','MSFT':'#73bf69','GOOGL':'#ff9830','AMZN':'#e0b400','META':'#b877d9','NVDA':'#1f9bad','TSLA':'#f2495c'}
CRIT=[(1,'Moat','Gross margin','≥ 40% และแกว่งไม่เกิน ±5 จุด','10 ปี'),
(2,'Moat','Operating margin','≥ 15% (เฉลี่ย)','10 ปี'),
(3,'ผลตอบแทน','ROE','≥ 15% อย่างน้อย 8 ใน 10 ปี','10 ปี'),
(4,'ผลตอบแทน','ROIC','≥ 12%','เฉลี่ย 5 ปี'),
(5,'ผลตอบแทน','D/E','≤ 0.5','ล่าสุด'),
(6,'หนี้','หนี้ ÷ กำไรสุทธิ','≤ 3 ปี','ล่าสุด'),
(7,'หนี้','EBIT ÷ ดอกเบี้ย','≥ 8 เท่า','TTM'),
(8,'เงินสด','FCF เป็นบวก','≥ 9 ใน 10 ปี','10 ปี'),
(9,'เงินสด','FCF ÷ กำไรสุทธิ','≥ 80%','รวม 5 ปี'),
(10,'เงินสด','Capex ÷ กำไรสุทธิ','≤ 50%','รวม 5 ปี'),
(11,'การเติบโต','EPS CAGR','≥ 7% และไม่มีปีขาดทุน','10 ปี'),
(12,'จัดสรรทุน','ทดสอบ $1','≥ 1.0','5 ปี'),
(13,'ผู้บริหาร','จำนวนหุ้น (dilution)','≤ +1%/ปี','5 ปี'),
(14,'ผู้บริหาร','Insider หรือ SBC ÷ รายได้','ถือ ≥ 1% หรือ SBC ≤ 5%','ล่าสุด'),
(15,'ราคา','ราคา ≤ 70% ของมูลค่า Graham','P/V ≤ 0.70','ณ วันนี้'),
(16,'ราคา','Earnings yield เทียบพันธบัตร 10 ปี','≥ 10Y + 1 จุด หรือ owner yield ≥ 6%','ณ วันนี้'),
(17,'ราคา','P/FCF','≤ 20 เท่า','ณ วันนี้')]
MUST={3,6,8}
# trigger prices
trig={}
for r in res:
    s=S[r['t']];dil=s['rows'][-1]['dil'];fps=r['fcf_t']/dil
    if r['t']=='NVDA': fps=(102.719+122.675-66.53-(6.042+8.856-4.758))/dil
    trig[r['t']]=min(r['buy'],max(s['W']['eps']/((tnx+1)/100),fps/0.06,20*fps))
order={'ซื้อ':0,'watchlist':1,'ข้าม':2}
rank=sorted(res,key=lambda r:(order[r['dec']],-r['q'],r['C'][14]['x']))
def badge(ok,txt=None):
    return f'<span class="badge {"b-good" if ok else "b-bad"}">{txt or ("ผ่าน" if ok else "ไม่ผ่าน")}</span>'
DEC={'ซื้อ':('b-good','ซื้อ'),'watchlist':('b-warn','Watchlist รอราคา'),'ข้าม':('b-bad','ข้าม')}
e=html.escape
# ---------- charts ----------
def bar_quality():
    w,h,l,t,bh=720,30*len(rank)+50,70,20,20
    o=[f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="จำนวนข้อคุณภาพที่ผ่าน">']
    sx=lambda v:l+v/14*(w-l-40)
    for v in range(0,15,2):
        o.append(f'<line x1="{sx(v)}" x2="{sx(v)}" y1="{t-5}" y2="{h-25}" stroke="var(--grid)"/><text x="{sx(v)}" y="{h-8}" fill="var(--text-muted)" font-size="11" text-anchor="middle">{v}</text>')
    o.append(f'<line x1="{sx(12)}" x2="{sx(12)}" y1="{t-10}" y2="{h-25}" stroke="var(--warn)" stroke-dasharray="4 3"/><text x="{sx(12)+4}" y="{t-2}" fill="var(--warn)" font-size="11">เกณฑ์ 12/14</text>')
    for i,r in enumerate(rank):
        y=t+8+i*30; c='var(--good)' if r['qp'] else 'var(--bad)'
        o.append(f'<text x="{l-8}" y="{y+14}" fill="var(--text-primary)" font-size="12" text-anchor="end">{r["t"]}</text>')
        o.append(f'<rect x="{l}" y="{y}" width="{sx(r["q"])-l}" height="{bh}" rx="2" fill="{c}" opacity=".85"><title>{r["t"]}: ผ่าน {r["q"]}/14</title></rect>')
        miss='' if r['must'] else ' · ติดข้อบังคับ'
        o.append(f'<text x="{sx(r["q"])+6}" y="{y+14}" fill="var(--text-secondary)" font-size="12">{r["q"]}/14{miss}</text>')
    o.append('</svg>');return ''.join(o)
def bar_pv():
    w,h,l,t=720,30*len(rank)+50,70,20
    mx=2.5
    o=[f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="ราคาต่อมูลค่า Graham">']
    sx=lambda v:l+min(v,mx)/mx*(w-l-60)
    for v in [0,0.5,1,1.5,2,2.5]:
        o.append(f'<line x1="{sx(v)}" x2="{sx(v)}" y1="{t-5}" y2="{h-25}" stroke="var(--grid)"/><text x="{sx(v)}" y="{h-8}" fill="var(--text-muted)" font-size="11" text-anchor="middle">{v:.1f}</text>')
    o.append(f'<line x1="{sx(.7)}" x2="{sx(.7)}" y1="{t-10}" y2="{h-25}" stroke="var(--warn)" stroke-dasharray="4 3"/><text x="{sx(.7)+4}" y="{t-2}" fill="var(--warn)" font-size="11">ราคาซื้อ 0.70</text>')
    o.append(f'<line x1="{sx(1)}" x2="{sx(1)}" y1="{t-5}" y2="{h-25}" stroke="var(--text-muted)" stroke-dasharray="2 3"/>')
    for i,r in enumerate(rank):
        y=t+8+i*30; pv=r['C'][14]['x']; c='var(--good)' if pv<=.7 else ('var(--warn)' if pv<=1 else 'var(--bad)')
        o.append(f'<text x="{l-8}" y="{y+14}" fill="var(--text-primary)" font-size="12" text-anchor="end">{r["t"]}</text>')
        o.append(f'<rect x="{l}" y="{y}" width="{sx(pv)-l}" height="20" rx="2" fill="{c}" opacity=".85"><title>{r["t"]}: P/V {pv:.2f}</title></rect>')
        o.append(f'<text x="{sx(pv)+6}" y="{y+14}" fill="var(--text-secondary)" font-size="12">{pv:.2f}{" ▸" if pv>mx else ""}</text>')
    o.append('</svg>');return ''.join(o)
def line_chart(key,title,ref=None,unit='%',yr=None):
    w,h,l,r_,t,b=720,260,44,70,16,28
    allv=[x[key] for s in R['stocks'] for x in s['rows'] if x[key] is not None]
    lo,hi=yr if yr else (min(allv+[0]),max(allv))
    years=sorted({int(x['y']) for s in R['stocks'] for x in s['rows']})
    sx=lambda y:l+(y-years[0])/(years[-1]-years[0])*(w-l-r_)
    sy=lambda v:t+(hi-max(lo,min(hi,v)))/(hi-lo)*(h-t-b)
    o=[f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{title}">']
    step=(hi-lo)/5
    for i in range(6):
        v=lo+i*step;o.append(f'<line x1="{l}" x2="{w-r_}" y1="{sy(v)}" y2="{sy(v)}" stroke="var(--grid)"/><text x="{l-6}" y="{sy(v)+4}" fill="var(--text-muted)" font-size="11" text-anchor="end">{v:.0f}{unit}</text>')
    for y in years: o.append(f'<text x="{sx(y)}" y="{h-8}" fill="var(--text-muted)" font-size="11" text-anchor="middle">{str(y)[2:]}</text>')
    if ref is not None: o.append(f'<line x1="{l}" x2="{w-r_}" y1="{sy(ref)}" y2="{sy(ref)}" stroke="var(--warn)" stroke-dasharray="4 3"/><text x="{w-r_+4}" y="{sy(ref)+4}" fill="var(--warn)" font-size="11">เกณฑ์ {ref}{unit}</text>')
    for s in R['stocks']:
        pts=[(sx(int(x['y'])),sy(x[key])) for x in s['rows'] if x[key] is not None]
        o.append(f'<polyline fill="none" stroke="{COL[s["t"]]}" stroke-width="2" points="{" ".join(f"{a:.1f},{b:.1f}" for a,b in pts)}"/>')
        for (a,b2),x in zip(pts,[x for x in s['rows'] if x[key] is not None]):
            o.append(f'<circle cx="{a:.1f}" cy="{b2:.1f}" r="3" fill="{COL[s["t"]]}"><title>{s["t"]} FY{x["y"]}: {x[key]:.1f}{unit}</title></circle>')
        a,b2=pts[-1];o.append(f'<text x="{a+6}" y="{b2+4}" fill="{COL[s["t"]]}" font-size="11">{s["t"]}</text>')
    o.append('</svg>');return ''.join(o)
def fcf_small(s):
    w,h,l,t,b=320,150,36,10,22
    rows=s['rows'];vals=[x['fcf'] for x in rows]+[x['nia'] for x in rows]
    lo,hi=min(0,min(vals)),max(vals)
    n=len(rows);bw=(w-l-8)/n
    sy=lambda v:t+(hi-v)/(hi-lo)*(h-t-b)
    o=[f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="FCF {s["t"]}">']
    o.append(f'<line x1="{l}" x2="{w-4}" y1="{sy(0)}" y2="{sy(0)}" stroke="var(--border)"/>')
    for v in (lo,hi):
        if v: o.append(f'<text x="{l-4}" y="{sy(v)+4}" fill="var(--text-muted)" font-size="10" text-anchor="end">{v:.0f}</text>')
    pts=[]
    for i,x in enumerate(rows):
        X=l+i*bw+2;c='var(--s3)' if x['fcf']>=0 else 'var(--neg)'
        y0,y1=sorted([sy(0),sy(x['fcf'])])
        o.append(f'<rect x="{X:.1f}" y="{y0:.1f}" width="{bw-4:.1f}" height="{max(y1-y0,1):.1f}" fill="{c}" opacity=".85"><title>FY{x["y"]}: FCF ${x["fcf"]:.1f}B · กำไร(ปรับ) ${x["nia"]:.1f}B</title></rect>')
        pts.append((X+(bw-4)/2,sy(x['nia'])))
        if i%3==0 or i==n-1: o.append(f'<text x="{X+(bw-4)/2:.1f}" y="{h-6}" fill="var(--text-muted)" font-size="10" text-anchor="middle">{x["y"][2:]}</text>')
    o.append(f'<polyline fill="none" stroke="var(--s2)" stroke-width="1.8" points="{" ".join(f"{a:.1f},{b2:.1f}" for a,b2 in pts)}"/>')
    o.append('</svg>');return ''.join(o)
# ---------- tables ----------
now_bkk=dt.datetime(2026,12,4,20,0)
p_time=dt.datetime.utcfromtimestamp(S['AAPL']['ptime'])
tiles=''.join(f'<div class="tile"><div class="muted">{lbl}</div><div class="big" style="color:{c}">{sum(1 for r in res if r["dec"]==k)}</div><div class="sub">{", ".join(r["t"] for r in rank if r["dec"]==k) or "ไม่มี"}</div></div>' for k,lbl,c in [('ซื้อ','ซื้อ (ผ่านทั้งคุณภาพและราคา)','var(--good)'),('watchlist','Watchlist (คุณภาพผ่าน รอราคา)','var(--warn)'),('ข้าม','ข้าม (คุณภาพไม่ผ่าน)','var(--bad)')])
rk=[]
for i,r in enumerate(rank,1):
    pr=sum(1 for c in r['C'][14:] if c['ok'])
    must=' '.join(f'{n}{"✓" if r["C"][n-1]["ok"] else "✗"}' for n in (3,6,8))
    tr=f'${trig[r["t"]]:.0f}' if r['qp'] else '–'
    gap=f'{(trig[r["t"]]/r["price"]-1)*100:+.0f}%' if r['qp'] else ''
    cls,txt=DEC[r['dec']]
    rk.append(f'<tr><td>{i}. <b>{r["t"]}</b> <span class="muted">{r["name"]}</span></td><td>{r["q"]}/14</td><td>{must}</td><td>{pr}/3 ({"15 ✓" if r["C"][14]["ok"] else "15 ✗"})</td><td>${r["price"]:.2f}</td><td>{tr} <span class="muted">{gap}</span></td><td><span class="badge {cls}">{txt}</span></td></tr>')
hdr=''.join(f'<th>{r["t"]}</th>' for r in rank)
mx=[]
for i,(n,cat,m,th,per) in enumerate(CRIT):
    if n==15: mx.append(f'<tr class="sep"><td colspan="{len(rank)+1}">ราคา (ข้อ 15–17) · ต้องผ่านข้อ 15 และอีกอย่างน้อย 1 ข้อ</td></tr>')
    if n==1: mx.append(f'<tr class="sep"><td colspan="{len(rank)+1}">คุณภาพ (ข้อ 1–14) · ต้องผ่าน ≥ 12/14 และผ่านข้อ 3, 6, 8 ทุกตัว</td></tr>')
    star=' <span class="must">บังคับ</span>' if n in MUST else ''
    cells=''.join(f'<td class="{"ok" if r["C"][i]["ok"] else "no"}"><div>{"✓" if r["C"][i]["ok"] else "✗"} {e(r["C"][i]["v"])}</div></td>' for r in rank)
    mx.append(f'<tr><td class="crit"><b>{n}. {e(m)}</b>{star}<div class="muted">{e(cat)} · {e(th)} · {e(per)}</div></td>{cells}</tr>')
mx.append('<tr class="tot"><td><b>คุณภาพผ่าน</b></td>'+''.join(f'<td>{badge(r["qp"],f"{r["q"]}/14")}</td>' for r in rank)+'</tr>')
mx.append('<tr class="tot"><td><b>ราคาผ่าน</b></td>'+''.join(f'<td>{badge(r["pp"])}</td>' for r in rank)+'</tr>')
mx.append('<tr class="tot"><td><b>ผลตัดสิน</b></td>'+''.join(f'<td><span class="badge {DEC[r["dec"]][0]}">{DEC[r["dec"]][1]}</span></td>' for r in rank)+'</tr>')
# per-stock fin table
def fintable(s):
    rows=s['rows']
    def line(lbl,f): return f'<tr><td>{lbl}</td>'+''.join(f'<td>{f(x)}</td>' for x in rows)+'</tr>'
    o=['<div class="tblwrap"><table class="fin"><tr><th>FY</th>'+''.join(f'<th>{x["y"]}</th>' for x in rows)+'</tr>']
    o.append(line('รายได้ ($B)',lambda x:f'{x["rev"]:.1f}'))
    o.append(line('Gross margin',lambda x:f'{x["gm"]:.1f}%'))
    o.append(line('Op. margin',lambda x:f'{x["om"]:.1f}%'))
    o.append(line('กำไรสุทธิ GAAP',lambda x:f'{x["ni"]:.1f}'))
    o.append(line('กำไรสุทธิ (ตัด one-off)',lambda x:f'<b>{x["nia"]:.1f}</b>' if x['adj'] else f'{x["nia"]:.1f}'))
    o.append(line('EPS (ตัด one-off)',lambda x:f'{x["epsa"]:.2f}'))
    o.append(line('ROE',lambda x:f'{x["roe"]:.0f}%'))
    o.append(line('ROIC',lambda x:f'{x["roic"]:.0f}%' if x['roic'] is not None else '–'))
    o.append(line('OCF',lambda x:f'{x["ocf"]:.1f}'))
    o.append(line('Capex',lambda x:f'{x["capex"]:.1f}'))
    o.append(line('FCF',lambda x:f'<span style="color:var(--{"pos" if x["fcf"]>=0 else "neg"})">{x["fcf"]:.1f}</span>'))
    o.append(line('หนี้ทางการเงิน',lambda x:f'{x["debt"]:.1f}'))
    o.append(line('หุ้น diluted (พันล้าน)',lambda x:f'{x["dil"]:.2f}'))
    o.append('</table></div>')
    adj=[f'FY{x["y"]}: {"บวกกลับ" if ADJ>0 else "หักออก"} ${abs(ADJ):.1f}B ({x["adj"]})' for x in rows if x['adj'] for ADJ in [x['nia']-x['ni']]]
    if adj: o.append('<p class="muted">รายการ one-off ที่ปรับ: '+'; '.join(adj)+'</p>')
    return ''.join(o)
NOTE={
'AAPL':'คุณภาพผ่าน 12/14 พอดี ตกข้อ 1 (gross margin ขึ้นจาก 38% เป็น 47–49% แกว่งเกิน ±5 จุด ซึ่งเป็นการแกว่งขึ้น ไม่ใช่ลง) และข้อ 5 (D/E 0.71 เพราะ Apple ซื้อหุ้นคืนจนส่วนของผู้ถือหุ้นต่ำ ไม่ใช่เพราะกู้มาก หนี้ ÷ กำไรแค่ 0.6 ปี) ราคาแพงที่สุดในกลุ่ม P/V 2.37',
'MSFT':'คุณภาพผ่าน 12/14 ตกข้อ 9 และ 10 เพราะ capex AI พุ่ง (FY2026 capex $116B, TTM $136B) FCF จึงเหลือ 72% ของกำไร ถ้า capex ชุดนี้สร้างรายได้ได้จริงจะกลับมาผ่าน ราคาใกล้มูลค่า Graham (P/V 0.96) แต่ยังไม่ถึงราคาซื้อ',
'GOOGL':'คุณภาพผ่าน 12/14 ตกข้อ 9 และ 10 จาก capex เช่นกัน (TTM $160B) FCF TTM เหลือเพียง ~$20B ทำให้ P/FCF สูงถึง 181 เท่า กำไรสุทธิช่วงหลังมีกำไรจากการตีมูลค่าเงินลงทุน (เช่น SpaceX, Anthropic) ปนอยู่ จึงใช้ EPS ปรับแล้วจากรายงานรายสัปดาห์แทน',
'AMZN':'คุณภาพไม่ผ่าน 7/14 และตกข้อบังคับ 3 (ROE ≥15% แค่ 7 ปี) กับข้อ 8 (FCF ติดลบปี 2021–2022 และ TTM ติดลบอีกครั้ง −$47B จาก capex $215B) margin ต่ำเพราะธุรกิจค้าปลีก ข้อ 11 ผ่านหลังตัดขาดทุน Rivian ปี 2022 ออก',
'META':'คุณภาพสูงสุดในกลุ่ม 13/14 ตกแค่ข้อ 10 (capex 76% ของกำไร) SBC 10% ของรายได้ แต่ผ่านข้อ 14 เพราะ Zuckerberg ถือหุ้นราว 13% กำไรปี 2025 บวกกลับภาษีครั้งเดียว $15.9B แล้ว',
'NVDA':'คุณภาพ 13/14 ตกข้อ 1 (gross margin จาก 57% ไป 75% แกว่งเกิน ±5) ข้อ 15 ผ่านตามตัวเลข (P/V 0.66) แต่ <b>ตามกฎ C ของ Eak ห้ามใช้ Graham กับ NVDA</b> เพราะ EPS โตเกิน 40%/ปี ทั้ง 3 และ 5 ปี และยังมีประเด็นกฎ D ค้างอยู่ ข้อ 16 (EY 5.5% < 6.1%) และ 17 (P/FCF 25 เท่า) ไม่ผ่าน จึงยังไม่ใช่สัญญาณซื้อ',
'TSLA':'คุณภาพไม่ผ่าน 5/14 ตกข้อบังคับทั้ง 3, 6 และ 8 margin ต่ำ ขาดทุน 4 ใน 10 ปี (2016–2019) FCF ติดลบ 3 ปี ราคาสูงกว่ามูลค่า Graham 24 เท่า ผ่านแค่ข้อ $1 เพราะราคาหุ้นขึ้นมาก',
}
cards=''.join(f'<div class="card"><h3>{s["t"]} · {s["name"]} <span class="badge {DEC[r["dec"]][0]}">{DEC[r["dec"]][1]}</span></h3><p>{NOTE[s["t"]]}</p><div class="chart fcf">{fcf_small(s)}</div><div class="legend"><span><i style="background:var(--s3)"></i>FCF ($B)</span><span><i style="background:var(--s2)"></i>กำไรสุทธิตัด one-off</span></div>{fintable(s)}</div>' for r in rank for s in [S[r['t']]])
legend=''.join(f'<span><i style="background:{COL[t]}"></i>{t}</span>' for t in COL)
pre=''.join(f'{r["t"]} ${r["ext"]:.2f} · ' for r in rank).rstrip(' · ')
doc=f'''<!doctype html>
<html lang="th"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>เกณฑ์ Buffett 7 นางฟ้า</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=IBM+Plex+Sans+Thai:wght@400;500;600;700&family=Roboto+Mono&display=swap" rel="stylesheet">
<style>
:root{{color-scheme:dark;--bg:#111217;--surface-1:#181b1f;--surface-2:#22252b;--border:#2c3037;--grid:#24272e;--text-primary:#d8d9e3;--text-secondary:#a4a7b3;--text-muted:#7b7f8c;
--s1:#73bf69;--s2:#ff9830;--s3:#5794f2;--pos:#73bf69;--neg:#f2495c;--good:#73bf69;--good-bg:#1b2e1d;--warn:#fade2a;--warn-bg:#332f12;--bad:#ff7383;--bad-bg:#3a1a20;--brand:linear-gradient(90deg,#f05a28,#fbca0a)}}
*{{box-sizing:border-box}}html{{background:var(--bg)}}
body{{margin:0;background:var(--bg);color:var(--text-primary);font-family:Inter,"IBM Plex Sans Thai","Leelawadee UI",system-ui,sans-serif;line-height:1.55;font-size:14px}}
body::before{{content:"";display:block;height:3px;background:var(--brand)}}
.wrap{{max-width:1440px;margin:0 auto;padding:16px 16px 64px}}a{{color:#6e9fff}}
h1{{font-size:20px;font-weight:500;line-height:1.3;margin:0 0 6px;padding:12px 14px;background:var(--surface-1);border:1px solid var(--border);border-radius:4px}}
h1::before{{content:"▦  Dashboards / Investing / ";display:block;font-size:12px;font-weight:400;color:var(--text-muted);margin-bottom:2px}}
h2{{font-size:15px;font-weight:500;margin:28px 0 6px;padding:6px 2px;border-bottom:1px solid var(--border)}}
h2::before{{content:"⌄";display:inline-block;color:var(--text-muted);margin-right:8px;transform:translateY(-3px)}}
h3{{font-size:13.5px;font-weight:500;margin:0 0 8px}}.card>h3:first-child{{margin:-14px -14px 10px;padding:7px 14px;border-bottom:1px solid var(--grid)}}
p{{margin:6px 0}}.sub{{color:var(--text-secondary)}}.muted{{color:var(--text-muted);font-size:12.5px}}
.card{{background:var(--surface-1);border:1px solid var(--border);border-radius:4px;padding:14px;margin-top:10px}}
.grid3{{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:8px}}
.grid2{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,520px),1fr));gap:8px}}.grid2 .card{{margin-top:0;min-width:0}}
.tile{{background:var(--bg);border:1px solid var(--grid);border-radius:4px;padding:10px 12px}}.tile .big{{font-size:28px;font-weight:500;line-height:1.3;margin:4px 0}}
.tblwrap{{overflow-x:auto;-webkit-overflow-scrolling:touch}}
table{{border-collapse:collapse;width:100%;font-size:13px;font-variant-numeric:tabular-nums}}
th,td{{padding:7px 10px;border-bottom:1px solid var(--grid);text-align:right;white-space:nowrap}}
th{{color:#6e9fff;font-weight:500;font-size:12px;background:var(--surface-1);border-bottom:1px solid var(--border)}}
td:first-child,th:first-child{{text-align:left}}tr:hover td{{background:rgba(204,204,220,.05)}}
.badge{{display:inline-block;padding:1px 7px;border-radius:2px;font-size:12px;font-weight:500;white-space:nowrap}}
.b-good{{background:var(--good-bg);color:var(--good)}}.b-warn{{background:var(--warn-bg);color:var(--warn)}}.b-bad{{background:var(--bad-bg);color:var(--bad)}}
.matrix td{{text-align:left;vertical-align:top;font-size:12.5px;white-space:normal;min-width:130px}}
.matrix td.crit{{min-width:220px;position:sticky;left:0;background:var(--surface-1);z-index:1}}
.matrix td.ok div{{color:var(--good)}}.matrix td.no{{background:rgba(242,73,92,.08)}}.matrix td.no div{{color:var(--bad)}}
.matrix tr.sep td{{background:var(--surface-2);color:var(--text-secondary);font-size:12px;font-weight:500}}
.matrix tr.tot td{{border-top:1px solid var(--border)}}
.must{{font-size:10.5px;color:var(--warn);border:1px solid rgba(250,222,42,.4);border-radius:2px;padding:0 4px;margin-left:4px}}
.legend{{display:flex;flex-wrap:wrap;gap:14px;font-size:12px;color:var(--text-secondary);margin:6px 0 4px}}.legend i{{display:inline-block;width:14px;height:4px;border-radius:2px;margin-right:6px;vertical-align:3px}}
svg{{display:block;width:100%;height:auto}}svg text{{font-family:inherit}}
.fcf{{max-width:380px}}.fin td,.fin th{{font-size:12px;padding:5px 8px}}
ul{{margin:6px 0;padding-left:20px}}li{{margin:3px 0}}
</style></head><body><div class="wrap">
<h1>7 นางฟ้า เทียบเกณฑ์สไตล์ Buffett 20 ข้อ</h1>
<p class="sub">จัดทำ 4 ธ.ค. 2026 · ราคาปิดตลาดปกติ 3 ธ.ค. 2026 (Yahoo) · พันธบัตรสหรัฐ 10 ปี {tnx:.2f}% · งบจาก SEC 10-K/10-Q ย้อนหลัง 10 ปีงบ</p>
<p class="muted">ราคาก่อนตลาดเปิด 4 ธ.ค. (ไม่ใช้ตัดสิน): {pre}</p>

<h2>สรุปผล</h2>
<div class="grid3">{tiles}</div>
<div class="card"><p><b>ยังไม่มีตัวไหนผ่านครบทั้งคุณภาพและราคา</b> 5 ตัวผ่านด่านคุณภาพ (META, NVDA, MSFT, GOOGL, AAPL) จึงเข้า watchlist รอราคา ส่วน AMZN และ TSLA ไม่ผ่านด่านคุณภาพเพราะตกข้อบังคับ ผลนี้ตรงกับรายงานรายสัปดาห์ตามกฎ A–D ที่ยังไม่มีสัญญาณซื้อเต็ม</p>
<p class="muted">ข้อสังเกตใหญ่: MSFT, GOOGL, META และ AMZN ตกข้อ 9–10 เหมือนกัน เพราะ capex ด้าน AI ช่วง 2025–2026 กิน FCF ไปมาก เกณฑ์ Buffett จะลงโทษช่วงที่ลงทุนหนักแบบนี้ ถ้ารายได้จาก AI ตามมาทัน ตัวเลขข้อ 9–10 จะดีขึ้นเอง</p></div>

<h2>อันดับ</h2>
<div class="card tblwrap"><table><tr><th>หุ้น</th><th>คุณภาพ (1–14)</th><th>ข้อบังคับ 3/6/8</th><th>ราคา (15–17)</th><th>ราคาปิด</th><th>ราคาที่ผ่านด่านราคา</th><th>ผล</th></tr>{"".join(rk)}</table>
<p class="muted">เรียงตามผลตัดสิน แล้วตามจำนวนข้อคุณภาพที่ผ่าน แล้วตาม P/V · "ราคาที่ผ่านด่านราคา" คือราคาสูงสุดที่ผ่านข้อ 15 และอีกอย่างน้อย 1 ข้อพร้อมกัน (คิดจาก EPS, FCF TTM และพันธบัตรวันนี้) ตัวเลขในวงเล็บคือระยะห่างจากราคาปิด</p></div>

<div class="grid2">
<div class="card"><h3>จำนวนข้อคุณภาพที่ผ่าน (จาก 14)</h3><div class="chart">{bar_quality()}</div></div>
<div class="card"><h3>ราคา ÷ มูลค่า Graham (ข้อ 15)</h3><div class="chart">{bar_pv()}</div><p class="muted">TSLA P/V 23.6 เกินขอบกราฟ</p></div>
</div>

<h2>ตารางผ่าน/ไม่ผ่าน ข้อ 1–17</h2>
<div class="card tblwrap"><table class="matrix"><tr><th>เกณฑ์</th>{hdr}</tr>{"".join(mx)}</table></div>
<div class="card"><h3>ข้อ 18–20 เป็นกฎของพอร์ต ไม่ได้วัดรายตัว</h3><ul>
<li><b>18. จำนวนหุ้น 5–10 ตัว ไม่เกิน 25% ต่อตัว:</b> ถ้าซื้อตามเกณฑ์นี้ จะต้องรอให้มีหุ้นผ่านทั้งสองด่านก่อน ระหว่างนั้นเงินอยู่ใน IVV ตามกฎเดิมของ Eak</li>
<li><b>19. ไม่ใช้เงินกู้ในพอร์ต:</b> ตรงกับแนวทางเดิม</li>
<li><b>20. ขายเมื่อไม่ผ่านข้อ 1–14 อย่างน้อย 2 ข้อ ติดกัน 2 ปี:</b> ใช้ทบทวนปีละครั้งกับตัวที่ถืออยู่ เข้มกว่ากฎเดิมที่ดูประตูคุณภาพ 2 ไตรมาสติด</li></ul></div>

<h2>แนวโน้ม 10 ปี</h2>
<div class="grid2">
<div class="card"><h3>Gross margin (ข้อ 1)</h3><div class="legend">{legend}</div><div class="chart">{line_chart('gm','Gross margin',40,'%',(0,100))}</div></div>
<div class="card"><h3>Operating margin (ข้อ 2)</h3><div class="legend">{legend}</div><div class="chart">{line_chart('om','Operating margin',15,'%',(-20,80))}</div></div>
<div class="card"><h3>ROE จากกำไรตัด one-off (ข้อ 3)</h3><div class="legend">{legend}</div><div class="chart">{line_chart('roe','ROE',15,'%',(-50,200))}</div><p class="muted">AAPL ROE สูงมาก (150–200%) เพราะซื้อหุ้นคืนจนส่วนของผู้ถือหุ้นเล็ก กราฟตัดที่ 200%</p></div>
<div class="card"><h3>ROIC (ข้อ 4)</h3><div class="legend">{legend}</div><div class="chart">{line_chart('roic','ROIC',12,'%',(-30,120))}</div><p class="muted">ตัดกราฟที่ −30% ถึง 120%</p></div>
</div>

<h2>รายละเอียดรายตัว</h2>
{cards}

<h2>วิธีคำนวณและข้อจำกัด</h2>
<div class="card"><ul>
<li><b>แหล่งข้อมูล:</b> งบจาก SEC XBRL (10-K, 10-Q) ปีงบล่าสุด 10 ปี (AAPL ถึง ก.ย. 2026, MSFT ถึง มิ.ย. 2026, NVDA ถึง ม.ค. 2026, ที่เหลือถึง ธ.ค. 2025) ค่า TTM ถึงไตรมาส ก.ย. 2026 · NVDA ใช้ไตรมาส ต.ค. 2026 จากข่าวผลประกอบการ 17 พ.ย. 2026 เพราะ 10-Q ยังไม่ขึ้นใน SEC · ราคา Yahoo · Capex NVDA ปีงบ 2017–2021 กรอกจาก 10-K เพราะ XBRL ไม่มีแท็กมาตรฐาน</li>
<li><b>ตัด one-off ออกจากกำไร:</b> MSFT FY2018 ภาษี TCJA +$13.7B · GOOGL 2017 ภาษี TCJA +$9.9B · AAPL FY2024 ภาษี EU +$10.2B · AMZN 2022 ขาดทุน Rivian +$10.0B (หลังภาษีโดยประมาณ) · META 2025 ภาษีครั้งเดียว +$15.9B · TSLA 2023 กลับรายการสำรองภาษี −$5.9B</li>
<li><b>ข้อ 15 ใช้มูลค่า Graham จากรายงานรายสัปดาห์ 30 พ.ย. 2026</b> (V = EPS × (8.5+2g) × 4.4/Y, Y = 6.12%) ไม่ได้ใช้ DCF · EPS ในข้อ 6 และ 16 ใช้ EPS ปรับ one-off ชุดเดียวกัน (เช่น NVDA $8.30, MSFT $17.52)</li>
<li><b>ข้อ 1</b> ผ่านเมื่อค่าเฉลี่ย ≥40% และทุกปีอยู่ห่างจากค่าเฉลี่ยไม่เกิน 5 จุด · AMZN คิด gross margin จากรายได้ลบต้นทุนขาย (ไม่รวมค่า fulfillment)</li>
<li><b>ข้อ 2</b> ใช้ค่าเฉลี่ย 10 ปี · <b>ข้อ 3</b> ROE = กำไรตัด one-off ÷ ส่วนของผู้ถือหุ้นเฉลี่ยต้น-ปลายปี · <b>ข้อ 4</b> ROIC = EBIT × (1 − อัตราภาษีจริง) ÷ (ส่วนของผู้ถือหุ้น + หนี้ − เงินสด)</li>
<li><b>ข้อ 5–6</b> หนี้ = หนี้ระยะยาว + หนี้ระยะสั้นที่มีดอกเบี้ย ณ งบล่าสุด ไม่รวมหนี้สัญญาเช่า · ข้อ 6 ใช้หนี้ทั้งหมด (เข้มกว่าหนี้ระยะยาวอย่างเดียว) ÷ กำไรตัด one-off รายปี</li>
<li><b>ข้อ 7</b> AAPL เลิกเปิดเผยดอกเบี้ยจ่ายแยกตั้งแต่ปีงบ 2024 จึงใช้ตัวเลขปีงบ 2023 ($3.9B) ยังห่างเกณฑ์มาก</li>
<li><b>ข้อ 9–10</b> ใช้ผลรวม 5 ปีล่าสุด FCF = เงินสดจากการดำเนินงาน − capex · <b>ข้อ 11</b> CAGR 10 ช่วงปี จาก EPS ปรับ one-off · <b>ข้อ 12</b> (มูลค่าตลาดวันนี้ − มูลค่าตลาด ณ สิ้นปีงบ 5 ปีก่อน) ÷ ผลรวม (กำไร − เงินปันผล) 5 ปี · <b>ข้อ 13</b> หุ้น diluted เฉลี่ย</li>
<li><b>ข้อ 14</b> สัดส่วน insider เป็นค่าประมาณจากข้อมูลสาธารณะ (Zuckerberg ~13%, Musk ~13%, Bezos ~8–9%, Page+Brin ~6%, Huang ~3.5%) ดึงจาก Yahoo ไม่ได้ในรอบนี้ แต่มีผลกับ GOOGL และ META เท่านั้น ซึ่งห่างเกณฑ์ 1% มาก</li>
<li><b>ข้อ 16</b> owner earnings ใช้ FCF TTM ÷ มูลค่าตลาด · <b>ข้อ 17</b> มูลค่าตลาด ÷ FCF TTM</li>
<li>ตัวเลขเกณฑ์สรุปมาจากแนวที่ Buffett พูดและเขียน บางข้อเป็นการตีความที่นิยมใช้ ไม่ใช่ตัวเลขที่ Buffett กำหนดเอง · ไม่ใช่คำแนะนำการลงทุน</li>
</ul></div>
</div></body></html>'''
open('/home/user/investing/output/reports/2026-12-04-buffett-mag7.html','w').write(doc)
print(len(doc))
