import json, datetime as dt
SC='/tmp/claude-0/-home-user/e7b4799d-bab2-5dfe-a170-f29e50a497a8/scratchpad/'
R=json.load(open(SC+'work/raw.json')); tnx=R['tnx']
res=[]
for s in R['stocks']:
    if s['t']=='NVDA':  # Q3 FY27 (Oct 25 2026) from 8-K press release, 10-Q not yet in SEC XBRL
        s['ttm'].update(asof='2026-10-25',ocf=102.719+122.675-66.530,capex=6.042+8.856-4.758,op=130.387+194.791-86.088)
        s['bal'].update(end='2026-10-25',debt=32.371,eq=266.666)
    r=s['rows']; L=r[-1]; l5=r[-5:]; b5=r[-6]
    dil=L['dil']; mc=s['price']*dil
    ni_norm=s['W']['eps']*dil
    fcf_t=s['ttm']['ocf']-s['ttm']['capex']
    gm=[x['gm'] for x in r]; gavg=sum(gm)/10
    om=[x['om'] for x in r]; oavg=sum(om)/10
    roeok=sum(1 for x in r if x['roe']>=15)
    roic5=sum(x['roic'] for x in l5 if x['roic'] is not None)/5
    de=s['bal']['debt']/s['bal']['eq']
    dni=s['bal']['debt']/ni_norm
    cov=s['ttm']['op']/s['ttm']['int'] if s['ttm']['int'] else 999
    fpos=sum(1 for x in r if x['fcf']>0)
    fni=sum(x['fcf'] for x in l5)/sum(x['nia'] for x in l5)
    cni=sum(x['capex'] for x in l5)/sum(x['nia'] for x in l5)
    losses=sum(1 for x in r if x['nia']<0)
    e0=s['eps0']; e1=L['epsa']
    cagr=((e1/e0)**(1/10)-1)*100 if e0 and e0>0 and e1>0 else None
    # $1 test
    fyend=dt.date.fromisoformat(b5['end'])
    px=[p for d,p in s['pxm'] if dt.date.fromisoformat(d)<=fyend][-1]
    mc0=px*b5['dil']; ret=sum(x['nia']-x['div'] for x in l5)
    dollar=(mc-mc0)/ret
    dilc=((L['dil']/b5['dil'])**(1/5)-1)*100
    sbcr=L['sbc']/L['rev']*100
    V=s['W']['V']; buy=s['W']['buy']; pv=s['price']/V
    ey=s['W']['eps']/s['price']*100; oy=fcf_t/mc*100
    pf=mc/fcf_t if fcf_t>0 else None
    C=[
     dict(n=1,v=f"เฉลี่ย {gavg:.1f}% (ต่ำสุด {min(gm):.1f} สูงสุด {max(gm):.1f})",ok=gavg>=40 and max(gm)-gavg<=5 and gavg-min(gm)<=5,x=gavg),
     dict(n=2,v=f"เฉลี่ย {oavg:.1f}% (ต่ำสุด {min(om):.1f}%)",ok=oavg>=15,x=oavg),
     dict(n=3,v=f"{roeok}/10 ปี ≥15%",ok=roeok>=8,x=roeok),
     dict(n=4,v=f"{roic5:.1f}%",ok=roic5>=12,x=roic5),
     dict(n=5,v=f"{de:.2f}",ok=de<=0.5,x=de),
     dict(n=6,v=f"{dni:.2f} ปี",ok=dni<=3,x=dni),
     dict(n=7,v=f"{cov:.0f} เท่า",ok=cov>=8,x=cov),
     dict(n=8,v=f"{fpos}/10 ปี",ok=fpos>=9,x=fpos),
     dict(n=9,v=f"{fni*100:.0f}%",ok=fni>=0.8,x=fni*100),
     dict(n=10,v=f"{cni*100:.0f}%",ok=cni<=0.5,x=cni*100),
     dict(n=11,v=(f"{cagr:.1f}%/ปี" if cagr is not None else "คำนวณไม่ได้")+f", ขาดทุน {losses} ปี",ok=cagr is not None and cagr>=7 and losses==0,x=cagr),
     dict(n=12,v=f"{dollar:.1f} เท่า",ok=dollar>=1,x=dollar),
     dict(n=13,v=f"{dilc:+.1f}%/ปี",ok=dilc<=1,x=dilc),
     dict(n=14,v=f"SBC {sbcr:.1f}% · insider ~{s['insider']}%",ok=sbcr<=5 or s['insider']>=1,x=sbcr),
     dict(n=15,v=f"P/V {pv:.2f} (ราคาซื้อ ${buy:.0f})",ok=s['price']<=buy,x=pv),
     dict(n=16,v=f"EY {ey:.1f}% vs {tnx+1:.1f}% · OE {oy:.1f}%",ok=ey>=tnx+1 or oy>=6,x=ey),
     dict(n=17,v=(f"{pf:.0f} เท่า" if pf else "FCF ติดลบ"),ok=pf is not None and pf<=20,x=pf),
    ]
    q=sum(c['ok'] for c in C[:14]); must=all(C[i-1]['ok'] for i in (3,6,8))
    qp=q>=12 and must; pp=C[14]['ok'] and (C[15]['ok'] or C[16]['ok'])
    dec='ซื้อ' if qp and pp else ('watchlist' if qp else 'ข้าม')
    res.append(dict(t=s['t'],name=s['name'],C=C,q=q,must=must,qp=qp,pp=pp,dec=dec,price=s['price'],ext=s['ext'],mc=mc,V=V,buy=buy,fcf_t=fcf_t,ni_norm=ni_norm))
    print(s['t'],'Q',q,'must',must,'price',pp,dec)
    for c in C: print('  ',c['n'],'✓' if c['ok'] else '✗',c['v'])
json.dump(res,open(SC+'work/res.json','w'),indent=1,default=str)
