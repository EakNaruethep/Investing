"""Build the HTML report for dca_day_effect.py.

python3 scripts/backtest/dca_day_effect.py /tmp/dca.json
python3 scripts/backtest/build_dca_report.py /tmp/dca.json archive/2026-12-02-dca-day-effect.html
"""
import json, re, sys

src, out = sys.argv[1], sys.argv[2]
data = json.load(open(src))
# reuse the house style of the earlier backtest report
style = re.search(r"<style>(.*?)</style>", open("archive/2026-11-18-graham-backtest-5y.html", encoding="utf-8").read(), re.S).group(1)

html = open("scripts/backtest/dca_template.html", encoding="utf-8").read()
html = html.replace("/*__STYLE__*/", style).replace("__DATA__", json.dumps(data, separators=(",", ":")))
open(out, "w", encoding="utf-8").write(html)
print("wrote", out, len(html))
