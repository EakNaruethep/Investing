# Weekly report (every Monday 08:30 Thai time)

Weekly full review of Eak's watchlist with the two-tier Graham buy rules. Work in the root of this repository and follow CLAUDE.md exactly (method, weights, rules A–D). Write the report in Thai. This analyses a method; it is not investment advice, and never execute trades.

Stocks: AAPL, MSFT, GOOGL, AMZN, META, NVDA, TSLA, TSM (ADR, USD), SpaceX (SPCX) and Micron (MU, added 2027-01-01).

**Micron is a memory-cycle stock.** Its formula value and buy price come from peak EPS, so always say they must not be used as a target while rule C blocks it. Keep the card `#mu-deep` in `tab-stocks` current: last-quarter results, the EPS-cycle chart, the EPS scenario table, TrendForce contract prices, and news. If Yahoo has not published its newest quarter, add it to `scripts/backtest/q_MU.csv`.

**Every number must be the latest available when the run starts.** Decide on the latest regular-session price: the last close, or the live price while the US market is open (Yahoo chart API `meta.regularMarketPrice`, as `scripts/dashboard/price_watch.py` `quote()` does). Pre-market and after-hours trades may be shown beside it as a small note only, never used for a decision. Compute % change against the previous trading day's close from `range=1mo&interval=1d`. Do not use `meta.chartPreviousClose`. Use the latest financial statements and news.

Steps
1. Copy the current `output/reports/weekly-report.html` to `archive/<yyyy-mm-dd>/weekly-report.html` (use today's date).
2. Run `python3 scripts/buffett/weekly_buffett.py`. It downloads 10 years of annual statements from SEC (data.sec.gov) and writes `data/buffett.json`, the Buffett 20-row check used as a second opinion. If a stock fails to download it keeps last week's numbers and says so; mention that in the summary.
3. Write a new `output/reports/weekly-report.html` by editing the current one. **Keep its tabbed layout** (Eak asked for it on 2026-12-05): the page is split into `<section class="tab" id="..." data-label="...">` blocks under `<nav id="tabbar">`, in this order:
   - `tab-sum` สรุป (summary, always first): the signal banner, counts and signal table (A–D), the narrative callout "อ่านสถานะแบบเล่าเรื่อง", the distance-to-buy chart (`#sumdist`) and the Buffett second-opinion table (`#sumbuf`). Rewrite the narrative every week; one bullet per stock, and add one bullet on where the Buffett check agrees or disagrees with Eak's signal and why (name the failing Buffett rows).
   - `tab-a` A ราคาและมูลค่า (Graham value, buy price, P/V chart, one-off EPS adjustments) · `tab-b` B คุณภาพ เงินสด หนี้ (quality gates, cash-flow history and the quarterly evidence table, debt) · `tab-cd` C·D สูตรและความเสี่ยง (rule C/D table, management, macro, short/long view, risk map) · `tab-rules` กฎรวม Eak + Buffett (the combined rules matrix `#bxtbl`) · `tab-stocks` รายตัว (per-stock cards, revenue sources) · `tab-method` วิธีคิดและคะแนน (decision steps, hold/sell, alerts, weighted score, limits of the formula, sources).
   - Do not write the tab bar, the tab CSS, the Buffett tables or the `const B={...}` block yourself: `refresh_weekly.py` owns the blocks between `/*TABS-CSS:START*/…/*TABS-CSS:END*/` and `<!--WEEKLY-JS:START-->…<!--WEEKLY-JS:END-->` and rewrites them every run. Keep the empty containers `#tabbar`, `#sumdist`, `#sumbuf`, `#sumbufnote`, `#bxtbl`, `#bxnote`, and keep `window.SIGR=R;window.SIGD=Dx;` after the signal table script, which the summary and rules tab read.
   - **The buy signal is Eak's two-tier rule A–D only.** The Buffett check is a second opinion and never changes a signal, a gate or a score. Do not change CLAUDE.md or the buy/sell rules unless Eak asks. Rows 10 (capex) and 13 (dilution) are shown as suggested additions only.
   - Content for each section follows the reference format `archive/2026-11-24/2026-11-16-graham-mag7-valuation.html`:
   - Visual style: Grafana-style dark dashboard. Copy the `<style>` block and the Google Fonts link from the current `output/reports/weekly-report.html` unchanged (the CSS is also in `scripts/dashboard/grafana_weekly.css`). Charts must use the CSS variables, not fixed colours; the P/V bars use threshold colours (green ≤ 0.70, yellow ≤ 1.00, red above).
   - Prices with their timestamps, and Moody's Aaa (latest monthly value of the FRED series AAA). Y = max(Aaa, 4.4%).
   - TTM EPS with one-off items removed, explaining each adjustment in the appendix. g = min(15%, 0.75 × 3-year growth). V = EPS × (8.5 + 2g) × 4.4 / Y. Buy price = 0.70 V.
   - Quality gates q, cf and bs from the latest 4 quarters, and the old weighted score (25/25/20/15/15).
   - Rule C: EPS growth over 40%/yr on BOTH the 3-year and 5-year CAGR, or a loss in the last 3 years.
   - Rule D: search the news for events whose probability cannot be judged.
   - **Every key claim links to its evidence.** A claim that drives a signal or a gate (for example "FCF ติดลบ 2 ไตรมาสล่าสุด", "หนี้สุทธิสูง", "ขาดทุน", a one-off item removed from EPS, a rule D event) is written as `<a class="ev" href="#<id>">claim</a>` and the id must point at a table row, chart or card in this report that shows the numbers behind it. Use `#ev-fcf-<TICKER>` for cash-flow claims (the quarterly cash-flow table in tab B, rows `id="ev-fcf-<TICKER>"`), `#bstbl` for debt, `#adjtbl` for EPS adjustments and `#stock-<TICKER>` for the per-stock card. Keep the `ev(t, text)` helper in the script, which links the gate reasons (`gw`) automatically. Never state a number in a claim that the evidence does not show; if the data contradicts a claim, change the claim. A link whose target is missing shows struck through in red.
   - Keep the per-stock JavaScript data object `S={...}` with the same field names (name, price, eps, g, V, buy, pv, vs, q, cf, bs, total, total1, gate, gw, flag, fw, na, …). Keep the texts `Aaa ต.ค. <year> = <value>%` (use the month actually used) and `ราคาปิด <date and time>`, because scripts read them.
4. Update `data/d_holds.json`. It is a JSON object `{ticker: "one-line Thai reason"}` listing only the stocks currently blocked by rule D.
5. Run `python3 scripts/dashboard/refresh_weekly.py` last of all edits to the report: it writes the live price, P/V, value score and both totals into the S block and the price timestamp into the header, re-evaluates the Buffett rows at the live price and the live 10-year yield (rows 12, 15–17), writes the tab layout and the Buffett blocks (it prints `BUFFETT ...` lines and `WARNING weekly layout` if a tab or container is missing; fix and re-run), and refreshes the quarterly cash-flow evidence table (last 5 quarters of OCF, capex and FCF from Yahoo). Read its `WARNING claim vs data` lines: fix every claim it flags and run it again. Then run `python3 scripts/dashboard/build_watchlist.py`, then `python3 scripts/dashboard/price_watch.py`. Check that `data/watchlist.json` matches the report's values and buy prices.
6. Commit everything you changed (including `data/buffett.json`), with a short message, and push to `main`.
7. Finish with a short Thai summary covering:
   - any tier-1 or tier-2 signals
   - the Buffett second opinion in one line (which stocks it calls buy or watchlist, and any disagreement with Eak's signal)
   - stocks within 10% of their buy price
   - changes since last week
   - anything you could not verify

Keep only these two reports in `output/reports/`: `daily-report.html` and `weekly-report.html`. Do not change CLAUDE.md or the backtest scripts.
