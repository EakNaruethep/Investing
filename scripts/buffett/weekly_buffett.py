#!/usr/bin/env python3
"""Weekly step: Buffett-style 20-row check (rows 1-17 are measurable) as a second opinion.

Fetches 10+ years of annual statements from SEC XBRL companyfacts and monthly prices (with
splits) from Yahoo, then writes data/buffett.json with the raw numbers each row needs.
The pass/fail rows are computed by evaluate(); refresh_weekly.py calls it again with the live
price so rows 12, 15, 16 and 17 always use the price at report time.

This is a second opinion only. Eak's buy signal stays the two-tier rule A-D in CLAUDE.md.
Decision rule of the Buffett check (2026-12-04 report): quality rows 1-14 need >= 12/14 and
the mandatory rows 3, 6 and 8 must pass; price needs row 15 plus row 16 or 17.

Standard library only.  Run from the repo root:  python3 scripts/buffett/weekly_buffett.py
"""
import json, os, re, sys, time, urllib.request
from datetime import date, datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, 'data', 'buffett.json')
REPORT = os.path.join(ROOT, 'output', 'reports', 'weekly-report.html')
UA = 'investing-weekly-report research script contact@example.com'  # SEC asks for a UA with contact
B = 1e9

CIK = {'AAPL': 320193, 'MSFT': 789019, 'GOOGL': 1652044, 'AMZN': 1018724, 'META': 1326801,
       'NVDA': 1045810, 'TSLA': 1318605, 'MU': 723125}
# Not covered: TSM files 20-F in IFRS/TWD and SPCX has no SEC filings.
NOT_COVERED = {'TSM': 'TSMC ยื่นงบ 20-F แบบ IFRS สกุลเงินบาทไต้หวัน ไม่อยู่ใน SEC us-gaap จึงยังไม่ได้ตรวจ',
               'SPCX': 'SpaceX ไม่มีงบใน SEC จึงตรวจไม่ได้'}
# One-off after-tax net income adjustments ($bn, added to GAAP NI) keyed by fiscal-year label.
ADJ = {'MSFT': {'2018': (13.7, 'ภาระภาษี TCJA ครั้งเดียว')},
       'GOOGL': {'2017': (9.9, 'ภาระภาษี TCJA ครั้งเดียว')},
       'AAPL': {'2024': (10.2, 'ภาษีคดี EU State Aid ครั้งเดียว')},
       'AMZN': {'2022': (10.0, 'ขาดทุนจากราคาหุ้น Rivian (หลังภาษีโดยประมาณ)')},
       'META': {'2025': (15.93, 'ตั้งสำรองภาษีเงินได้รอตัดบัญชี (OBBBA) ครั้งเดียว')},
       'TSLA': {'2023': (-5.93, 'กลับรายการสำรองภาษี (กำไรพิเศษ)')}}
# Gaps in the XBRL data, filled from the 10-K text ($bn / $ per share)
CAPEX_FILL = {'NVDA': {'2016': 0.153, '2017': 0.176, '2018': 0.593, '2019': 0.600, '2020': 0.489, '2021': 1.128}}
EPS_FILL = {'GOOGL': {'2015': 1.142}}
# Insider ownership % (proxy statements; update by hand when a new proxy comes out)
INSIDER = {'AAPL': 0.1, 'MSFT': 0.03, 'GOOGL': 6.0, 'AMZN': 8.5, 'META': 13.0, 'NVDA': 3.5, 'TSLA': 13.0}

TAGS = {
    'rev': ['Revenues', 'RevenueFromContractWithCustomerExcludingAssessedTax', 'SalesRevenueNet',
            'RevenueFromContractWithCustomerIncludingAssessedTax'],
    'gp': ['GrossProfit'],
    'cogs': ['CostOfRevenue', 'CostOfGoodsAndServicesSold', 'CostOfGoodsSold'],
    'op': ['OperatingIncomeLoss'],
    'ni': ['NetIncomeLoss'],
    'pretax': ['IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest',
               'IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments',
               'IncomeLossFromContinuingOperationsBeforeIncomeTaxesDomestic'],
    'tax': ['IncomeTaxExpenseBenefit'],
    'int': ['InterestExpense', 'InterestExpenseNonoperating', 'InterestExpenseDebt', 'InterestExpenseNet'],
    'ocf': ['NetCashProvidedByUsedInOperatingActivities', 'NetCashProvidedByUsedInOperatingActivitiesContinuingOperations'],
    'capex': ['PaymentsToAcquirePropertyPlantAndEquipment', 'PaymentsToAcquireProductiveAssets'],
    'sbc': ['ShareBasedCompensation', 'AllocatedShareBasedCompensationExpense'],
    'div': ['PaymentsOfDividendsCommonStock', 'PaymentsOfDividends'],
    'eps': ['EarningsPerShareDiluted'],
    'dil': ['WeightedAverageNumberOfDilutedSharesOutstanding'],
    'eq': ['StockholdersEquity'],
    'ltd_nc': ['LongTermDebtNoncurrent', 'LongTermDebtAndCapitalLeaseObligations'],
    'ltd_c': ['LongTermDebtCurrent', 'LongTermDebtAndCapitalLeaseObligationsCurrent'],
    'ltd': ['LongTermDebt'],
    'cp': ['CommercialPaper', 'ShortTermBorrowings'],
    'cash': ['CashAndCashEquivalentsAtCarryingValue'],
}
INSTANT = {'eq', 'ltd_nc', 'ltd_c', 'ltd', 'cp', 'cash'}

# n, category, measure, threshold, period  (rows 18-20 are portfolio rules, not per stock)
CRIT = [(1, 'quality', 'Gross margin', '≥ 40% และแกว่งไม่เกิน ±5 จุด', '10 ปี'),
        (2, 'quality', 'Operating margin', '≥ 15% (เฉลี่ย)', '10 ปี'),
        (3, 'quality', 'ROE', '≥ 15% อย่างน้อย 8 ใน 10 ปี', '10 ปี'),
        (4, 'quality', 'ROIC', '≥ 12%', 'เฉลี่ย 5 ปี'),
        (5, 'debt', 'D/E', '≤ 0.5', 'ล่าสุด'),
        (6, 'debt', 'หนี้ ÷ กำไรสุทธิ', '≤ 3 ปี', 'ล่าสุด'),
        (7, 'debt', 'EBIT ÷ ดอกเบี้ย', '≥ 8 เท่า', 'TTM'),
        (8, 'cash', 'FCF เป็นบวก', '≥ 9 ใน 10 ปี', '10 ปี'),
        (9, 'cash', 'FCF ÷ กำไรสุทธิ', '≥ 80%', 'รวม 5 ปี'),
        (10, 'cash', 'Capex ÷ กำไรสุทธิ', '≤ 50%', 'รวม 5 ปี'),
        (11, 'growth', 'EPS CAGR', '≥ 7% และไม่มีปีขาดทุน', '10 ปี'),
        (12, 'mgmt', 'ทดสอบ $1', '≥ 1.0', '5 ปี'),
        (13, 'mgmt', 'จำนวนหุ้น (dilution)', '≤ +1%/ปี', '5 ปี'),
        (14, 'mgmt', 'Insider หรือ SBC ÷ รายได้', 'ถือ ≥ 1% หรือ SBC ≤ 5%', 'ล่าสุด'),
        (15, 'price', 'ราคา ≤ 70% ของมูลค่า Graham', 'P/V ≤ 0.70', 'ราคาล่าสุด'),
        (16, 'price', 'Earnings yield เทียบพันธบัตร 10 ปี', '≥ 10Y + 1 จุด หรือ owner yield ≥ 6%', 'ราคาล่าสุด'),
        (17, 'price', 'P/FCF', '≤ 20 เท่า', 'ราคาล่าสุด')]
MUST = (3, 6, 8)


def D(s):
    return date.fromisoformat(s)


def http_json(url, ua='Mozilla/5.0'):
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': ua, 'Accept-Encoding': 'identity'})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except Exception as ex:
            err = ex
            time.sleep(2 * (attempt + 1))
    raise RuntimeError(f'{url}: {err}')


def yahoo_monthly(sym):
    """Monthly closes (date, close) and splits [(date, ratio)] for the last 15 years."""
    r = http_json(f'https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range=15y&interval=1mo&events=split')
    r = r['chart']['result'][0]
    px = [(datetime.fromtimestamp(t, timezone.utc).date().isoformat(), c)
          for t, c in zip(r['timestamp'], r['indicators']['quote'][0]['close']) if c]
    sp = [(datetime.fromtimestamp(int(v['date']), timezone.utc).date().isoformat(), v['numerator'] / v['denominator'])
          for v in (r.get('events', {}).get('splits') or {}).values()]
    return px, sorted(sp)


def splitadj(splits, filed, v, kind):
    f = 1.0
    for sd, ratio in splits:
        if D(filed) < D(sd):
            f *= ratio
    return v / f if kind == 'eps' else v * f


def annual(facts, key, splits):
    """{fy_end: value} from 10-K filings, first tag in TAGS[key] that has the year wins."""
    merged = {}
    for tag in TAGS[key]:
        if tag not in facts.get('us-gaap', {}):
            continue
        u = list(facts['us-gaap'][tag]['units'].values())[0]
        best = {}
        for e in u:
            if e.get('form') not in ('10-K', '10-K/A'):
                continue
            if key in INSTANT:
                if 'start' in e:
                    continue
            else:
                if 'start' not in e or not 340 <= (D(e['end']) - D(e['start'])).days <= 380:
                    continue
            if e['end'] not in best or e['filed'] > best[e['end']]['filed']:
                best[e['end']] = e
        for k, e in best.items():
            v = e['val']
            if key in ('eps', 'dil'):
                v = splitadj(splits, e['filed'], v, key)
            merged.setdefault(k, v)
    return merged


def ttm(facts, key):
    """Trailing-12-month value: last fiscal year + year-to-date - prior year-to-date."""
    res = []
    for tag in TAGS[key]:
        if tag not in facts.get('us-gaap', {}):
            continue
        u = list(facts['us-gaap'][tag]['units'].values())[0]
        best = {}
        for e in u:
            if 'start' not in e or e.get('form') not in ('10-K', '10-Q', '10-K/A', '10-Q/A'):
                continue
            k = (e['start'], e['end'])
            if k not in best or e['filed'] > best[k]['filed']:
                best[k] = e
        fys = [e for (s, en), e in best.items() if 340 <= (D(en) - D(s)).days <= 380]
        if not fys:
            continue
        fy = max(fys, key=lambda e: e['end'])
        nxt = [e for (s, en), e in best.items() if abs((D(s) - D(fy['end'])).days - 1) <= 7 and D(en) > D(fy['end'])]
        if not nxt:
            res.append((fy['val'], fy['end']))
            continue
        cur = max(nxt, key=lambda e: e['end'])
        L = (D(cur['end']) - D(cur['start'])).days
        pri = [e for (s, en), e in best.items()
               if abs((D(s) - D(fy['start'])).days) <= 7 and abs((D(en) - D(fy['start'])).days - L) <= 7]
        res.append((fy['val'] + cur['val'] - pri[0]['val'], cur['end']) if pri else (fy['val'], fy['end']))
    if not res:
        return None, None
    return max(res, key=lambda r: r[1])


def latest_inst(facts, tags):
    for tag in tags:
        if tag not in facts.get('us-gaap', {}):
            continue
        best = None
        for e in list(facts['us-gaap'][tag]['units'].values())[0]:
            if 'start' in e or e.get('form') not in ('10-K', '10-Q'):
                continue
            if best is None or (e['end'], e['filed']) > (best['end'], best['filed']):
                best = e
        if best:
            return best
    return None


def collect(t):
    facts = http_json(f'https://data.sec.gov/api/xbrl/companyfacts/CIK{CIK[t]:010d}.json', UA)['facts']
    px, splits = yahoo_monthly(t)
    data = {k: annual(facts, k, splits) for k in TAGS}
    allends = sorted(data['ni'])
    ends = allends[-10:]
    rows, prev_eq = [], data['eq'].get(allends[-11]) if len(allends) > 10 else None
    for e in ends:
        y = e[:4]
        g = lambda k: data[k].get(e)
        rev = g('rev')
        gp = g('gp') or (rev - g('cogs') if g('cogs') else None)
        ni = g('ni')
        adj = ADJ.get(t, {}).get(y, (0, ''))
        nia = ni + adj[0] * B
        capex = g('capex') or CAPEX_FILL.get(t, {}).get(y, 0) * B
        ocf = g('ocf')
        debt = max(g('ltd') or 0, (g('ltd_nc') or 0) + (g('ltd_c') or 0)) + (g('cp') or 0)
        eq = g('eq')
        eqavg = (eq + prev_eq) / 2 if prev_eq else eq
        prev_eq = eq
        pt, tx = g('pretax'), g('tax')
        tr = min(max(tx / pt, 0), 0.35) if pt and pt > 0 and tx is not None else 0.21
        op = g('op')
        ic = eq + debt - (g('cash') or 0)
        dil = g('dil') or (ni / g('eps') if g('eps') else None)
        rows.append(dict(y=y, end=e, rev=rev / B, gp=gp / B if gp else None, op=op / B, ni=ni / B, nia=nia / B, adj=adj[1],
                         ocf=ocf / B, capex=capex / B, fcf=(ocf - capex) / B, eq=eq / B, debt=debt / B,
                         sbc=(g('sbc') or 0) / B, div=(g('div') or 0) / B, dil=dil / B if dil else None,
                         epsa=nia / dil if dil else None,
                         gm=gp / rev * 100 if gp else None, om=op / rev * 100, roe=nia / eqavg * 100,
                         roic=op * (1 - tr) / ic * 100 if ic > 0 else None))
    e0 = allends[-11] if len(allends) > 10 else allends[0]
    eps0 = data['eps'].get(e0) or EPS_FILL.get(t, {}).get(e0[:4])
    tt = {k: ttm(facts, k) for k in ('ocf', 'capex', 'op', 'int', 'rev', 'sbc')}
    eql = latest_inst(facts, ['StockholdersEquity'])
    bal_end = eql['end']
    def at(tags):
        # the first tag may be one the company stopped using (e.g. MU), so try each in turn
        for tag in tags:
            x = latest_inst(facts, [tag])
            if x and x['end'] == bal_end:
                return x['val']
        return 0
    debt = max(at(['LongTermDebt']), at(['LongTermDebtNoncurrent', 'LongTermDebtAndCapitalLeaseObligations'])
               + at(['LongTermDebtCurrent', 'LongTermDebtAndCapitalLeaseObligationsCurrent'])) \
        + at(['CommercialPaper', 'ShortTermBorrowings'])
    # market value 5 fiscal years ago, for the $1 test
    b5 = rows[-6]
    px0 = [p for d, p in px if D(d) <= D(b5['end'])][-1]
    return dict(rows=rows, eps0=eps0, y0=e0[:4], ttm_asof=tt['ocf'][1],
                ttm={k: (v[0] or 0) / B for k, v in tt.items()}, bal_end=bal_end, debt=debt / B, eq=eql['val'] / B,
                mc0=px0 * b5['dil'], insider=INSIDER.get(t), splits=splits)


def evaluate(r, price, tnx, eps, V, buy):
    """All 17 rows for one stock. r = data/buffett.json entry; price live; eps/V/buy from the S block."""
    rows = r['rows']
    L, l5 = rows[-1], rows[-5:]
    dil = L['dil']
    mc = price * dil
    gm = [x['gm'] for x in rows if x['gm'] is not None]
    gavg = sum(gm) / len(gm) if gm else 0
    om = [x['om'] for x in rows]
    oavg = sum(om) / len(om)
    roeok = sum(1 for x in rows if x['roe'] >= 15)
    ro = [x['roic'] for x in l5 if x['roic'] is not None]
    roic5 = sum(ro) / len(ro) if ro else 0
    de = r['debt'] / r['eq'] if r['eq'] > 0 else 99
    ni_norm = eps * dil if eps else L['nia']
    dni = r['debt'] / ni_norm if ni_norm > 0 else 99
    tt = r['ttm']
    cov = tt['op'] / tt['int'] if tt['int'] else 999
    fpos = sum(1 for x in rows if x['fcf'] > 0)
    nia5 = sum(x['nia'] for x in l5)
    fni = sum(x['fcf'] for x in l5) / nia5 if nia5 > 0 else -1
    cni = sum(x['capex'] for x in l5) / nia5 if nia5 > 0 else 9
    losses = sum(1 for x in rows if x['nia'] < 0)
    e0, e1 = r['eps0'], L['epsa']
    n = len(rows)
    cagr = ((e1 / e0) ** (1 / n) - 1) * 100 if e0 and e0 > 0 and e1 and e1 > 0 else None
    retained = sum(x['nia'] - x['div'] for x in l5)
    dollar = (mc - r['mc0']) / retained if retained > 0 else 0
    dilc = ((L['dil'] / rows[-6]['dil']) ** (1 / 5) - 1) * 100
    sbcr = L['sbc'] / L['rev'] * 100
    fcf_t = tt['ocf'] - tt['capex']
    pv = price / V if V else 99
    ey = eps / price * 100 if eps else 0
    oy = fcf_t / mc * 100
    pf = mc / fcf_t if fcf_t > 0 else None
    C = [
        (f"เฉลี่ย {gavg:.1f}% (ต่ำสุด {min(gm):.1f} สูงสุด {max(gm):.1f})" if gm else 'ไม่มีข้อมูล',
         bool(gm) and gavg >= 40 and max(gm) - gavg <= 5 and gavg - min(gm) <= 5),
        (f"เฉลี่ย {oavg:.1f}% (ต่ำสุด {min(om):.1f}%)", oavg >= 15),
        (f"{roeok}/{n} ปี ≥15%", roeok >= 8),
        (f"{roic5:.1f}%", roic5 >= 12),
        (f"{de:.2f}", de <= 0.5),
        (f"{dni:.2f} ปี", dni <= 3),
        (f"{cov:.0f} เท่า" if cov < 999 else 'ไม่มีดอกเบี้ยจ่ายในงบ', cov >= 8),
        (f"{fpos}/{n} ปี", fpos >= 9),
        (f"{fni * 100:.0f}%", fni >= 0.8),
        (f"{cni * 100:.0f}%", cni <= 0.5),
        ((f"{cagr:.1f}%/ปี" if cagr is not None else 'คำนวณไม่ได้') + f", ขาดทุน {losses} ปี",
         cagr is not None and cagr >= 7 and losses == 0),
        (f"{dollar:.1f} เท่า", dollar >= 1),
        (f"{dilc:+.1f}%/ปี", dilc <= 1),
        (f"SBC {sbcr:.1f}% · insider " + (f"~{r['insider']}%" if r['insider'] is not None else 'ไม่มีข้อมูล'),
         sbcr <= 5 or (r['insider'] or 0) >= 1),
        (f"P/V {pv:.2f} (ราคาซื้อ ${buy:,.0f})" if V else 'ไม่มีมูลค่า Graham', bool(V) and price <= buy),
        (f"EY {ey:.1f}% vs {tnx + 1:.1f}% · OE {oy:.1f}%", ey >= tnx + 1 or oy >= 6),
        (f"{pf:.0f} เท่า" if pf else 'FCF ติดลบ', pf is not None and pf <= 20),
    ]
    q = sum(ok for _, ok in C[:14])
    must = all(C[i - 1][1] for i in MUST)
    qp = q >= 12 and must
    pp = C[14][1] and (C[15][1] or C[16][1])
    dec = 'buy' if qp and pp else ('watch' if qp else 'skip')
    return dict(C=[dict(n=i + 1, v=v, ok=bool(ok)) for i, (v, ok) in enumerate(C)], q=q, must=must, qp=qp, pp=pp,
                dec=dec, fail=[i + 1 for i, (_, ok) in enumerate(C[:14]) if not ok])


def s_block(h):
    i = h.find('S={')
    if i < 0:
        return None
    i += 2
    depth = 0
    for k in range(i, len(h)):
        depth += {'{': 1, '}': -1}.get(h[k], 0)
        if depth == 0:
            return json.loads(h[i:k + 1])


def main():
    S = s_block(open(REPORT, encoding='utf-8').read()) or {}
    out = dict(builtAt=datetime.now(timezone(timedelta(hours=7))).strftime('%Y-%m-%d %H:%M'),
               source='SEC XBRL companyfacts (งบประจำปี 10 ปี + TTM จาก 10-Q) · ราคารายเดือนและ split จาก Yahoo',
               crit=[dict(n=n, cat=c, m=m, th=th, per=p) for n, c, m, th, p in CRIT], must=list(MUST),
               notCovered=NOT_COVERED, stocks={})
    failed = []
    for t in CIK:
        try:
            out['stocks'][t] = collect(t)
            r = out['stocks'][t]
            print(f"{t:5} FY{r['rows'][0]['y']}-{r['rows'][-1]['y']} TTM to {r['ttm_asof']} debt {r['debt']:.1f} eq {r['eq']:.1f}")
        except Exception as ex:  # keep last week's data for this stock rather than dropping it
            failed.append(t)
            print(f'{t}: {ex}', file=sys.stderr)
    if failed and os.path.exists(OUT):
        old = json.load(open(OUT, encoding='utf-8'))
        for t in failed:
            if t in old.get('stocks', {}):
                out['stocks'][t] = dict(old['stocks'][t], stale=True)
    json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'wrote {OUT}; failed: {failed or "none"}')
    # quick look with the report's last price
    for t, r in out['stocks'].items():
        s = S.get(t, {})
        if s.get('price'):
            ev = evaluate(r, s['price'], 4.1, s.get('eps'), s.get('V'), s.get('buy'))
            print(f"  {t:5} quality {ev['q']}/14 must {ev['must']} price {ev['pp']} -> {ev['dec']} fail {ev['fail']}")


if __name__ == '__main__':
    main()
