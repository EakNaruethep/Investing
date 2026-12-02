"""DCA day-of-month effect backtest (Eak, 2026-12-02).

Hypothesis: many people DCA into IVV/VOO (or gold) on fixed days of the month,
so some days might be up 80-90% of the time.

Downloads 10 years of daily prices from Yahoo (adjusted close, so dividends are
included), then measures for each ticker:
  * win rate / mean return by calendar day of month (1..31)
  * win rate / mean return by trading day of month (first 10 and last 10)
  * exact two-sided binomial test vs the ticker's own base up-day rate,
    with Bonferroni and Benjamini-Hochberg corrections
  * stability: win rate of each trading day in each year
  * out-of-sample: pick the best day in the first 5 years, check it in the last 5
  * turn-of-month window (TD-1..TD+3) return per month vs the rest of the month

Usage: python3 scripts/backtest/dca_day_effect.py  ->  writes output JSON to stdout path
"""
import json, math, sys, time, urllib.request
from datetime import datetime, timezone
import pandas as pd

TICKERS = ["IVV", "VOO", "SPY", "GLD", "IAU"]
START = datetime(2016, 12, 1, tzinfo=timezone.utc)
END = datetime(2026, 12, 2, tzinfo=timezone.utc)


def fetch(t):
    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{t}"
           f"?period1={int(START.timestamp())}&period2={int(END.timestamp())}"
           f"&interval=1d&events=div,split")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    for i in range(4):
        try:
            r = json.load(urllib.request.urlopen(req, timeout=30))["chart"]["result"][0]
            break
        except Exception:
            time.sleep(2 ** i)
    ts = r["timestamp"]
    adj = r["indicators"]["adjclose"][0]["adjclose"]
    idx = pd.to_datetime(ts, unit="s", utc=True).tz_convert("America/New_York").normalize().tz_localize(None)
    s = pd.Series(adj, index=idx, name=t).dropna()
    return s[~s.index.duplicated(keep="last")]


def binom_p(k, n, p):
    """Exact two-sided binomial p-value (sum of outcomes no more likely than k)."""
    if n == 0:
        return 1.0
    pk = [math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(n + 1)]
    obs = pk[k] * (1 + 1e-9)
    return min(1.0, sum(x for x in pk if x <= obs))


def welch_t(a, b):
    ma, mb = a.mean(), b.mean()
    va, vb = a.var(ddof=1), b.var(ddof=1)
    t = (ma - mb) / math.sqrt(va / len(a) + vb / len(b))
    p = math.erfc(abs(t) / math.sqrt(2))  # normal approx, two-sided
    return {"t": float(t), "p": float(p)}


def bh(pvals):
    m = len(pvals)
    order = sorted(range(m), key=lambda i: pvals[i])
    q = [0.0] * m
    prev = 1.0
    for rank in range(m, 0, -1):
        i = order[rank - 1]
        prev = min(prev, pvals[i] * m / rank)
        q[i] = prev
    return q


def group_stats(df, key, base):
    rows = []
    for k, g in df.groupby(key):
        n = len(g)
        w = int((g.ret > 0).sum())
        rows.append({"k": int(k), "n": n, "wins": w, "win": w / n,
                     "mean": float(g.ret.mean()), "median": float(g.ret.median()),
                     "p": binom_p(w, n, base)})
    qs = bh([r["p"] for r in rows])
    m = len(rows)
    for r, q in zip(rows, qs):
        r["q_bh"] = q
        r["p_bonf"] = min(1.0, r["p"] * m)
    return rows


def analyse(s):
    df = pd.DataFrame({"px": s})
    df["ret"] = df.px.pct_change()
    df = df.dropna()
    df["ym"] = df.index.to_period("M")
    df["dom"] = df.index.day
    df["year"] = df.index.year
    df["td"] = df.groupby("ym").cumcount() + 1
    df["tdr"] = df.groupby("ym").td.transform("max") - df.td + 1  # 1 = last trading day
    # drop the partial first/last month for trading-day counting
    full = df[(df.ym > df.ym.min()) & (df.ym < df.ym.max())]
    base = float((df.ret > 0).mean())

    cal = group_stats(df, "dom", base)
    tdf = group_stats(full[full.td <= 10], "td", base)
    tdl = group_stats(full[full.tdr <= 10], "tdr", base)
    # positions: -10..-1 then +1..+10 in calendar order
    td_all = [dict(r, label=f"-{r['k']}") for r in sorted(tdl, key=lambda r: -r["k"])] + \
             [dict(r, label=f"+{r['k']}") for r in tdf]

    # yearly stability heat map for trading-day positions
    years = sorted(full.year.unique())
    heat = []
    for lab, sub in [(f"-{k}", full[full.tdr == k]) for k in range(10, 0, -1)] + \
                    [(f"+{k}", full[full.td == k]) for k in range(1, 11)]:
        heat.append({"label": lab, "years": [
            round(float((sub[sub.year == y].ret > 0).mean()), 3) if (sub.year == y).any() else None
            for y in years]})

    # out-of-sample: best calendar day and best TD position in first half
    mid = df.index[0] + (df.index[-1] - df.index[0]) / 2
    a, b = df[df.index < mid], df[df.index >= mid]
    fa, fb = full[full.index < mid], full[full.index >= mid]
    def best(d, key, filt=None):
        g = d.groupby(key).ret.apply(lambda x: (x > 0).mean())
        return int(g.idxmax()), float(g.max())
    def winof(d, key, k):
        x = d[d[key] == k].ret
        return float((x > 0).mean()), len(x)
    oos = {}
    k, wa = best(a, "dom"); wb, nb = winof(b, "dom", k)
    oos["cal"] = {"day": k, "in": wa, "out": wb, "n_out": nb,
                  "base_in": float((a.ret > 0).mean()), "base_out": float((b.ret > 0).mean())}
    fa2 = fa[(fa.td <= 10)]
    k, wa = best(fa2, "td"); wb, nb = winof(fb, "td", k)
    oos["td_first"] = {"day": k, "in": wa, "out": wb, "n_out": nb}
    fa3 = fa[(fa.tdr <= 10)]
    k, wa = best(fa3, "tdr"); wb, nb = winof(fb, "tdr", k)
    oos["td_last"] = {"day": k, "in": wa, "out": wb, "n_out": nb}

    # turn-of-month window: last TD of month m + first 3 TDs of month m+1
    full = full.copy()
    full["tom"] = (full.tdr == 1) | (full.td <= 3)
    lr = (1 + full.ret).apply(math.log)
    tom_total = float(math.exp(lr[full.tom].sum()) - 1)
    rest_total = float(math.exp(lr[~full.tom].sum()) - 1)
    tom_days, rest_days = int(full.tom.sum()), int((~full.tom).sum())
    # window win rate: group windows
    full["win_id"] = full.ym.astype(str)
    w_ids = []
    for ym, g in full.groupby("ym"):
        pass
    # build windows explicitly
    months = sorted(full.ym.unique())
    windows = []
    for i in range(len(months) - 1):
        m0, m1 = months[i], months[i + 1]
        r = pd.concat([full[(full.ym == m0) & (full.tdr == 1)].ret,
                       full[(full.ym == m1) & (full.td <= 3)].ret])
        windows.append(float((1 + r).prod() - 1))
    # random 4-day windows elsewhere for comparison
    rets = full.ret.values
    rnd = [float((1 + pd.Series(rets[i:i + 4])).prod() - 1) for i in range(0, len(rets) - 4)]
    tom = {"days": tom_days, "rest_days": rest_days,
           "tom_total": tom_total, "rest_total": rest_total,
           "tom_mean_day": float(full[full.tom].ret.mean()),
           "rest_mean_day": float(full[~full.tom].ret.mean()),
           "win_windows": float(sum(x > 0 for x in windows) / len(windows)),
           "n_windows": len(windows),
           "mean_window": float(sum(windows) / len(windows)),
           "win_any4": float(sum(x > 0 for x in rnd) / len(rnd)),
           "t_mean_diff": welch_t(full[full.tom].ret, full[~full.tom].ret),
           "mean_any4": float(sum(rnd) / len(rnd))}
    # cumulative growth: TOM only vs buy & hold
    eq_tom = (1 + full.ret.where(full.tom, 0)).cumprod()
    eq_bh = (1 + full.ret).cumprod()
    step = 5
    curve = {"dates": [d.strftime("%Y-%m-%d") for d in full.index[::step]],
             "tom": [round(x, 4) for x in eq_tom.values[::step]],
             "bh": [round(x, 4) for x in eq_bh.values[::step]]}

    # "hot" day-year cells (>=80% up in one year, ~12 obs) and whether they persist next year
    hot, follow = 0, []
    cells = 0
    for row in heat:
        ys = row["years"]
        for i, v in enumerate(ys):
            if v is None:
                continue
            cells += 1
            if v >= 0.8:
                hot += 1
                if i + 1 < len(ys) and ys[i + 1] is not None:
                    follow.append(ys[i + 1])
    persist = {"cells": cells, "hot": hot,
               "next_mean": float(sum(follow) / len(follow)) if follow else None,
               "next_n": len(follow),
               "next_ge80": int(sum(v >= 0.8 for v in follow))}

    # weekday for context
    wd = group_stats(df.assign(wd=df.index.weekday), "wd", base)

    return {"start": df.index[0].strftime("%Y-%m-%d"), "end": df.index[-1].strftime("%Y-%m-%d"),
            "n": len(df), "base": base, "base_mean": float(df.ret.mean()),
            "cal": cal, "td": td_all, "heat": heat, "years": [int(y) for y in years],
            "oos": oos, "tom": tom, "persist": persist, "curve": curve, "weekday": wd,
            "max_cal": max(r["win"] for r in cal), "max_td": max(r["win"] for r in td_all)}


def main(out):
    res = {"generated": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), "tickers": {}}
    for t in TICKERS:
        s = fetch(t)
        res["tickers"][t] = analyse(s)
        r = res["tickers"][t]
        print(f"{t}: {r['start']}..{r['end']} n={r['n']} base={r['base']:.3f} "
              f"maxcal={r['max_cal']:.3f} maxtd={r['max_td']:.3f} "
              f"minq_cal={min(x['q_bh'] for x in r['cal']):.3f} minq_td={min(x['q_bh'] for x in r['td']):.3f}",
              file=sys.stderr)
    json.dump(res, open(out, "w"))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "dca_day_effect.json")
