"""Build the short Thai phone-notification text for the latest daily run.

Reads the newest rows of data/price_history.csv and the buy prices in
data/watchlist.json. Prints the message (title on the first line).
Used by .github/workflows/daily-notify.yml, which posts it as a GitHub
issue comment (GitHub app push) and, if the NTFY_TOPIC secret is set, to ntfy.
"""
import csv
import json
import os
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
URL = 'https://eaknaruethep.github.io/Investing/output/reports/daily-report.html'


def main():
    with open(os.path.join(ROOT, 'data', 'price_history.csv'), encoding='utf-8-sig') as f:
        rows = list(csv.DictReader(f))
    last = rows[-1]['date']
    rows = [r for r in rows if r['date'] == last]
    W = json.load(open(os.path.join(ROOT, 'data', 'watchlist.json'), encoding='utf-8'))
    st = {s['t']: s for s in W['stocks']}
    sig, hit, near, gaps = [], [], [], []
    for r in rows:
        t, p, s = r['ticker'], float(r['price']), r['status']
        b = st.get(t, {}).get('buy')
        if s in ('t1', 't2'):
            sig.append(f"{t} ${p:.2f} ({'ระดับ 1 ซื้อเต็ม' if s == 't1' else 'ระดับ 2 ซื้อ 1/3'})")
        elif s == 'blocked':
            why = []
            if st[t].get('flag'):
                why.append('ข้อ C')
            if st[t].get('hold'):
                why.append('ข้อ D')
            if not st[t].get('gate') and not why:
                why.append('ข้อ B')
            hit.append(f"{t} ${p:.2f} ต่ำกว่าราคาซื้อ ${b:.2f} แต่ติด{' และ '.join(why) or 'เงื่อนไขอื่น'}")
        elif b and p > b:
            g = (1 - b / p) * 100
            (near if g <= 10 else gaps).append((g, t, p, b))
    lines = []
    lines.append('🟢 มีสัญญาณซื้อ: ' + ', '.join(sig) if sig else 'ไม่มีสัญญาณซื้อระดับ 1 หรือ 2')
    lines += hit
    if near:
        lines.append('ใกล้ราคาซื้อ (≤10%): ' + ', '.join(f'{t} ต้องลงอีก {g:.0f}%' for g, t, p, b in sorted(near)))
    elif gaps:
        g, t, p, b = min(gaps)
        lines.append(f'ใกล้สุด: {t} ${p:.2f} ต้องลงอีก {g:.0f}% ถึง ${b:.2f}')
    try:
        age = (datetime.strptime(last[:10], '%Y-%m-%d') - datetime.strptime(W['builtAt'][:10], '%Y-%m-%d')).days
        if age > 8:
            lines.append(f'⚠️ ราคาซื้อเก่า {age} วัน')
    except Exception:
        pass
    title = ('🟢 สัญญาณซื้อ ' if sig else 'รายวัน ') + last
    print(title)
    print('\n'.join(lines))
    print(URL)


if __name__ == '__main__':
    main()
