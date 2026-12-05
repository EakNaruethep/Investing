import json, sys, datetime as dt
SEC='/tmp/claude-0/-home-user/e7b4799d-bab2-5dfe-a170-f29e50a497a8/scratchpad/sec/'
SPLITS={'AAPL':[('2020-08-31',4)],'NVDA':[('2021-07-20',4),('2024-06-10',10)],
 'GOOGL':[('2022-07-18',20)],'AMZN':[('2022-06-06',20)],'TSLA':[('2020-08-31',5),('2022-08-25',3)],'MSFT':[],'META':[]}
TAGS={
 'rev':['Revenues','RevenueFromContractWithCustomerExcludingAssessedTax','SalesRevenueNet','RevenueFromContractWithCustomerIncludingAssessedTax'],
 'gp':['GrossProfit'],
 'cogs':['CostOfRevenue','CostOfGoodsAndServicesSold','CostOfGoodsSold'],
 'op':['OperatingIncomeLoss'],
 'ni':['NetIncomeLoss'],
 'pretax':['IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest','IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments','IncomeLossFromContinuingOperationsBeforeIncomeTaxesDomestic'],
 'tax':['IncomeTaxExpenseBenefit'],
 'int':['InterestExpense','InterestExpenseNonoperating','InterestExpenseDebt','InterestExpenseNet'],
 'ocf':['NetCashProvidedByUsedInOperatingActivities','NetCashProvidedByUsedInOperatingActivitiesContinuingOperations'],
 'capex':['PaymentsToAcquirePropertyPlantAndEquipment','PaymentsToAcquireProductiveAssets'],
 'sbc':['ShareBasedCompensation','AllocatedShareBasedCompensationExpense'],
 'div':['PaymentsOfDividendsCommonStock','PaymentsOfDividends'],
 'buyback':['PaymentsForRepurchaseOfCommonStock'],
 'eps':['EarningsPerShareDiluted'],
 'dil':['WeightedAverageNumberOfDilutedSharesOutstanding'],
 'eq':['StockholdersEquity'],
 'ltd_nc':['LongTermDebtNoncurrent','LongTermDebtAndCapitalLeaseObligations'],
 'ltd_c':['LongTermDebtCurrent','LongTermDebtAndCapitalLeaseObligationsCurrent'],
 'ltd':['LongTermDebt'],
 'cp':['CommercialPaper','ShortTermBorrowings'],
 'cash':['CashAndCashEquivalentsAtCarryingValue'],
}
INSTANT={'eq','ltd_nc','ltd_c','ltd','cp','cash'}
def d(s): return dt.date.fromisoformat(s)
def splitadj(t,filed,v,kind):
    f=1
    for sd,r in SPLITS[t]:
        if d(filed)<d(sd): f*=r
    return v/f if kind=='eps' else v*f
def series(facts,tag,key,t,instant):
    for ns in ('us-gaap',):
        if tag not in facts[ns]: continue
        units=facts[ns][tag]['units']
        u=list(units.values())[0]
        out={}
        for e in u:
            if e.get('form') not in ('10-K','10-K/A'): continue
            if instant:
                if 'start' in e: continue
            else:
                if 'start' not in e: continue
                L=(d(e['end'])-d(e['start'])).days
                if not 340<=L<=380: continue
            k=e['end']
            if k not in out or e['filed']>out[k]['filed']: out[k]=e
        res={}
        for k,e in out.items():
            v=e['val']
            if key in('eps','dil'): v=splitadj(t,e['filed'],v,key)
            res[k]=v
        return res
    return {}
def get(t):
    facts=json.load(open(SEC+t+'.json'))['facts']
    data={}
    for key,tags in TAGS.items():
        merged={}
        for tag in tags:
            s=series(facts,tag,key,t,key in INSTANT)
            for k,v in s.items(): merged.setdefault(k,v)  # first tag priority
        data[key]=merged
    return data,facts
if __name__=='__main__':
    t=sys.argv[1]
    data,_=get(t)
    ends=sorted(data['ni'])[-11:]
    for key in TAGS:
        print(key.ljust(8),' '.join(f"{(data[key].get(e) or 0)/ (1 if key=='eps' else 1e9):9.2f}" for e in ends))
    print('ends',ends)
