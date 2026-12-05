import json, datetime as dt, sys
sys.path.insert(0,'/tmp/claude-0/-home-user/e7b4799d-bab2-5dfe-a170-f29e50a497a8/scratchpad/work')
from extract import get, TAGS, splitadj, SPLITS
B=1e9
SC='/tmp/claude-0/-home-user/e7b4799d-bab2-5dfe-a170-f29e50a497a8/scratchpad/'
W={s['t']:s for s in json.load(open('/home/user/investing/data/watchlist.json'))['stocks']}
TICK='AAPL MSFT GOOGL AMZN META NVDA TSLA'.split()
NAME={'AAPL':'Apple','MSFT':'Microsoft','GOOGL':'Alphabet','AMZN':'Amazon','META':'Meta','NVDA':'Nvidia','TSLA':'Tesla'}
# one-off after-tax NI adjustments ($B, added to GAAP NI), keyed by FY end year label
ADJ={'MSFT':{'2018':(13.7,'ภาระภาษี TCJA ครั้งเดียว')},
     'GOOGL':{'2017':(9.9,'ภาระภาษี TCJA ครั้งเดียว')},
     'AAPL':{'2024':(10.2,'ภาษีคดี EU State Aid ครั้งเดียว')},
     'AMZN':{'2022':(10.0,'ขาดทุนจากราคาหุ้น Rivian (หลังภาษีโดยประมาณ)')},
     'META':{'2025':(15.93,'ตั้งสำรองภาษีเงินได้รอตัดบัญชี (OBBBA) ครั้งเดียว')},
     'TSLA':{'2023':(-5.93,'กลับรายการสำรองภาษี (กำไรพิเศษ)')}}
NVDA_CAPEX={'2017':0.176,'2018':0.593,'2019':0.600,'2020':0.489,'2021':1.128,'2016':0.153}
GOOGL_EPS2015=1.142
INSIDER={'AAPL':0.1,'MSFT':0.03,'GOOGL':6.0,'AMZN':8.5,'META':13.0,'NVDA':3.5,'TSLA':13.0}
AAPL_INT_LAST=3.93  # FY2023, last disclosed
def D(s): return dt.date.fromisoformat(s)
def lab(end):  # FY label = year of FY end (NVDA Jan end -> that year)
    return end[:4]
def ttm(facts,tags,t,kind=None):
    res=[r for r in (ttm1(facts,tag,t,kind) for tag in tags) if r[0] is not None]
    if not res: return None,None,None
    return max(res,key=lambda r:(r[2],r[1]))
def ttm1(facts,tag,t,kind=None):
    for tag in [tag]:
        if tag not in facts['us-gaap']: continue
        u=list(facts['us-gaap'][tag]['units'].values())[0]
        best={}
        for e in u:
            if 'start' not in e or e.get('form') not in('10-K','10-Q','10-K/A','10-Q/A'):continue
            k=(e['start'],e['end'])
            if k not in best or e['filed']>best[k]['filed']: best[k]=e
        fys=[e for (s,en),e in best.items() if 340<=(D(en)-D(s)).days<=380]
        if not fys: continue
        fy=max(fys,key=lambda e:e['end'])
        nxt=[e for (s,en),e in best.items() if abs((D(s)-D(fy['end'])).days-1)<=7 and D(en)>D(fy['end'])]
        val=lambda e: splitadj(t,e['filed'],e['val'],kind) if kind else e['val']
        if not nxt: return val(fy),fy['end'],fy['end']
        cur=max(nxt,key=lambda e:e['end'])
        L=(D(cur['end'])-D(cur['start'])).days
        pri=[e for (s,en),e in best.items() if abs((D(s)-D(fy['start'])).days)<=7 and abs((D(en)-D(fy['start'])).days-L)<=7]
        if not pri: return val(fy),fy['end'],fy['end']
        return val(fy)+val(cur)-val(pri[0]),cur['end'],fy['end']
    return None,None,None
def latest_inst(facts,tags):
    best=None
    for tag in tags:
        if tag not in facts['us-gaap']: continue
        u=list(facts['us-gaap'][tag]['units'].values())[0]
        for e in u:
            if 'start' in e or e.get('form') not in('10-K','10-Q'):continue
            if best is None or e['end']>best['end'] or (e['end']==best['end'] and e['filed']>best['filed']): best=dict(e,tag=tag)
        if best: return best
    return best
def pxm(t):
    r=json.load(open(SC+'px/'+t+'.json'))['chart']['result'][0]
    return [(dt.datetime.utcfromtimestamp(a).date(),c) for a,c in zip(r['timestamp'],r['indicators']['quote'][0]['close']) if c]
def live(t):
    r=json.load(open(SC+'px/'+t+'_live.json'))['chart']['result'][0]
    m=r['meta'];ts=r['timestamp'];c=r['indicators']['quote'][0]['close']
    last=[(a,b) for a,b in zip(ts,c) if b][-1]
    return m['regularMarketPrice'],m['regularMarketTime'],last[1],last[0]
tny=live('^TNX')[0]
out={'tnx':tny,'stocks':[]}
for t in TICK:
    data,facts=get(t)
    ends=sorted(data['ni'])[-10:]
    yrs=[lab(e) for e in ends]
    g=lambda k,e: data[k].get(e)
    rows=[]
    prev_eq=data['eq'].get(sorted(data['ni'])[-11]) if len(data['ni'])>10 else None
    for e,y in zip(ends,yrs):
        rev=g('rev',e); cogs=g('cogs',e); gp=g('gp',e) or (rev-cogs if cogs else None)
        ni=g('ni',e); adj=ADJ.get(t,{}).get(y,(0,''))
        nia=ni+adj[0]*B
        capex=g('capex',e)
        if t=='NVDA' and not capex: capex=NVDA_CAPEX[y]*B
        ocf=g('ocf',e)
        debt=max(g('ltd',e) or 0,(g('ltd_nc',e) or 0)+(g('ltd_c',e) or 0))+(g('cp',e) or 0)
        eq=g('eq',e); eqavg=(eq+prev_eq)/2 if prev_eq else eq; prev_eq=eq
        pt=g('pretax',e); tx=g('tax',e)
        tr=min(max(tx/pt,0),0.35) if pt and pt>0 and tx is not None else 0.21
        op=g('op',e)
        nopat=op*(1-tr)
        ic=eq+debt-(g('cash',e) or 0)
        eps=g('eps',e); dil=g('dil',e)
        if not dil and eps: dil=ni/eps
        epsa=nia/dil if dil else None
        rows.append(dict(y=y,end=e,rev=rev/B,gp=gp/B,op=op/B,ni=ni/B,nia=nia/B,adj=adj[1],ocf=ocf/B,capex=capex/B,fcf=(ocf-capex)/B,
          eq=eq/B,debt=debt/B,int=(g('int',e) or 0)/B,sbc=(g('sbc',e) or 0)/B,div=(g('div',e) or 0)/B,bb=(g('buyback',e) or 0)/B,
          eps=eps,epsa=epsa,dil=dil/B if dil else None,gm=gp/rev*100,om=op/rev*100,roe=nia/eqavg*100,roic=nopat/ic*100 if ic>0 else None,cash=(g('cash',e) or 0)/B))
    # eps base for 10y CAGR: the year before window
    allends=sorted(data['ni'])
    e0=allends[-11]; eps0=data['eps'].get(e0) or (GOOGL_EPS2015 if t=='GOOGL' else None)
    ni0=data['ni'][e0]/B
    # TTM
    ocf_t,asof,_=ttm(facts,TAGS['ocf'],t)
    cap_t,_,_=ttm(facts,TAGS['capex'],t)
    ni_t,_,_=ttm(facts,TAGS['ni'],t)
    op_t,_,_=ttm(facts,TAGS['op'],t)
    int_t,_,_=ttm(facts,TAGS['int'],t)
    rev_t,_,_=ttm(facts,TAGS['rev'],t)
    sbc_t,_,_=ttm(facts,TAGS['sbc'],t)
    # one-off in TTM window
    adj_t=0
    if t=='META': adj_t=15.93  # Q3-2025 charge still inside TTM? check below
    dl=latest_inst(facts,['LongTermDebt']); dnc=latest_inst(facts,['LongTermDebtNoncurrent','LongTermDebtAndCapitalLeaseObligations']); dc=latest_inst(facts,['LongTermDebtCurrent','LongTermDebtAndCapitalLeaseObligationsCurrent'])
    cpl=latest_inst(facts,['CommercialPaper','ShortTermBorrowings']); eql=latest_inst(facts,['StockholdersEquity'])
    bal_end=eql['end']
    def at(x): return x['val'] if x and x['end']==bal_end else 0
    debt_l=max(at(dl),at(dnc)+at(dc))+at(cpl)
    dilq=latest_inst(facts,[])  # placeholder
    price,ptime,ext,extt=live(t)
    out['stocks'].append(dict(t=t,name=NAME[t],rows=rows,eps0=eps0,ni0=ni0,y0=lab(e0),
      ttm=dict(asof=asof,ocf=ocf_t/B,capex=cap_t/B,ni=ni_t/B,op=op_t/B,int=(int_t or 0)/B,rev=rev_t/B,sbc=(sbc_t or 0)/B),
      bal=dict(end=bal_end,debt=debt_l/B,eq=eql['val']/B),price=price,ptime=ptime,ext=ext,extt=extt,
      W=dict(V=W[t]['V'],buy=W[t]['buy'],eps=W[t]['eps'],g=W[t]['g'],flag=W[t]['flag'],flagNote=W[t]['flagNote'],hold=W[t]['hold']),
      insider=INSIDER[t],pxm=[(str(a),b) for a,b in pxm(t)]))
json.dump(out,open(SC+'work/raw.json','w'),indent=1,default=str)
for s in out['stocks']:
    print(s['t'],s['ttm'],s['bal'],s['price'],s['ext'])
