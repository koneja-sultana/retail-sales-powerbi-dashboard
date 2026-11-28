"""Create notebooks/analysis.ipynb (then execute with nbconvert, see README)."""
from pathlib import Path
import nbformat as nbf

nb = nbf.v4.new_notebook()
C = []
md = lambda s: C.append(nbf.v4.new_markdown_cell(s.strip()))
code = lambda s: C.append(nbf.v4.new_code_cell(s.strip()))

md("""# Retail Sales KPI analysis (AdventureWorks Sales sample)
Personal portfolio project using public data (Microsoft AdventureWorks Sales sample, MIT licence).

This notebook reads the CSVs written by `scripts/03_run_sql.py` in `outputs/`. The SQL behind each table is in `sql/`.
Fiscal year runs July to June. Data ends 15 Jun 2020, so FY2020 and June 2020 are partial. "Like for like" (lfl) cuts every year at the same fiscal day.""")
code("""
import pandas as pd, matplotlib.pyplot as plt
from pathlib import Path
OUT = Path('..') / 'outputs'
rd = lambda n: pd.read_csv(OUT / f'{n}.csv')
BLUE, ORANGE, GRAY = '#257de0', '#f47230', '#9a9a9a'
plt.rcParams.update({'axes.spines.top': False, 'axes.spines.right': False, 'figure.dpi': 110, 'axes.grid': True,
                     'grid.color': '#e6e6e6', 'axes.axisbelow': True})
money = lambda x, p=None: f'${x/1e6:.0f}M'
pd.options.display.float_format = '{:,.2f}'.format
pd.options.display.width = 200
""")
md("## Q1. Revenue, gross profit and margin by year and month")
code("""
y = rd('q1_yearly'); y""")
md("""Revenue grew from $23.9M in FY2018 to $34.1M in FY2019 (+42.8%) and $51.9M in FY2020 to 15 June (+57.6% like for like).
Gross margin fell from 12.7% to 10.9% in FY2019 and recovered to 11.2% in FY2020.""")
code("""
m = rd('q1_monthly'); m['month_start'] = pd.to_datetime(m.month_start); m = m[m.is_complete_month == 1]
fig, ax = plt.subplots(1, 2, figsize=(13, 4))
ax[0].bar(m.month_start, m.revenue, width=20, color=BLUE); ax[0].yaxis.set_major_formatter(money)
ax[0].set_title('Monthly revenue climbs year on year'); ax[0].set_ylabel('Revenue')
ax[1].plot(m.month_start, m.margin_pct, color=BLUE, lw=2); ax[1].axhline(0, color=GRAY, lw=1)
ax[1].set_title('Monthly gross margin % swings with the channel mix'); ax[1].set_ylabel('Gross margin %')
plt.tight_layout(); plt.show()
m[['month_start', 'revenue', 'margin_pct', 'yoy_pct']].tail(12)""")
md("## Q2. Products and categories")
code("""
display(rd('q2_category_summary'))
display(rd('q2_top_products_revenue')); display(rd('q2_top_products_margin'))""")
md("""Bikes are 86.2% of revenue at an 11.1% margin. Accessories are 1.2% of revenue at a 49.9% margin.
The ten biggest products by revenue are all bikes (Mountain-200 and Road-250/150). The highest-margin products with at least $100K revenue are helmets, a hydration pack and a bike rack (40% to 48%).""")
code("""
g = rd('q2_category_growth'); display(g.pivot(index='category', columns='fiscal_year', values='yoy_pct_lfl'))
s = rd('q2_subcategory_growth'); s[s.fy2020_lfl >= 1_000_000]""")
md("""Every category grew in FY2020 on a like-for-like basis (Bikes +57.6%, Components +34.4%, Clothing +76.8%, Accessories +750%). The small categories start from a tiny base.
Inside Bikes, Road Bikes fell 10.5% in FY2020 while Mountain Bikes grew 31.2% and Touring Bikes became a $14.2M line. Road Frames fell 28.6%.
Several subcategories (Wheels, Forks, Tights, Headsets and others) have no FY2020 sales at all, so the sample does not show a like-for-like trend for them.""")
md("## Q3. Territory and channel")
code("""
display(rd('q3_growth_contribution')); display(rd('q3_channel_year'))""")
code("""
c = rd('q3_country_year'); p = c.pivot(index='country', columns='fiscal_year', values='revenue').sort_values('FY2020')
p.plot.barh(figsize=(8, 4), color=[GRAY, '#8fbdf0', BLUE]); plt.gca().xaxis.set_major_formatter(money)
plt.title('Every country grew, the United States is still half of revenue'); plt.xlabel('Revenue'); plt.ylabel(''); plt.show()""")
md("""The United States is the largest market (50.5% of FY2020 revenue, down from 66.4% in FY2018) and still added the most (31.5% of like-for-like growth).
The other five countries together contributed 68.5% of FY2020 growth. Australia grew 169.9% and Germany 494.6% from low bases.
Resellers are 68% to 82% of revenue each year but earn about zero gross profit (margin -0.1%, 4.1% and -1.9% by year). Internet sales earn about 40% to 42%.""")
md("## Q4. Average order value and units per order")
code("""
display(rd('q4_year_total')); display(rd('q4_year_channel'))""")
code("""
a = rd('q4_monthly'); a['month_start'] = pd.to_datetime(a.month_start); a = a[a.is_complete_month == 1]
fig, ax = plt.subplots(1, 2, figsize=(13, 4))
ax[0].plot(a.month_start, a.aov, color=BLUE, lw=2); ax[0].set_title('Average order value falls as small internet orders multiply'); ax[0].set_ylabel('AOV ($)')
ax[1].plot(a.month_start, a.orders, color=BLUE, lw=2); ax[1].set_title('Orders per month'); plt.tight_layout(); plt.show()""")
md("""AOV fell from $7,461 (FY2018) to $7,191 and then $2,206 (FY2020). Orders rose from 3,198 to 23,519.
The cause is mix. Internet orders went from 2,459 to 21,717 and their AOV fell from $3,079 to $720. Reseller AOV stayed near $20K to $22K, with about 63 units per order since FY2019.""")
md("## Q5. Rolling 3-month revenue and YTD vs prior YTD")
code("""
r = rd('q5_rolling_ytd'); r['month_start'] = pd.to_datetime(r.month_start)
r[['month_start', 'revenue', 'rolling_3m', 'rolling_3m_yoy_pct', 'ytd', 'pytd', 'ytd_vs_pytd_pct']].tail(12)""")
code("""
rc = r[r.is_complete_month == 1]
plt.figure(figsize=(9, 4)); plt.plot(rc.month_start, rc.rolling_3m, color=ORANGE, lw=2.5); plt.gca().yaxis.set_major_formatter(money)
plt.title('Rolling 3-month revenue: $13.7M at May 2020 vs $7.96M a year earlier'); plt.ylabel('3-month revenue'); plt.show()""")
md("""At May 2020 the rolling 3-month revenue was $13.70M, up 72.1% on May 2019. Fiscal YTD to May 2020 was $48.41M against $31.22M a year earlier (+55.1%).
June 2020 has only 15 days of data, so its YTD comparison (+52.3%) understates the like-for-like figure (+57.6%).""")
md("## Q6. Customer concentration (Pareto)")
code("""
display(rd('q6_concentration_summary')); display(rd('q6_decile_share'))""")
code("""
pr = rd('q6_reseller_pareto')
plt.figure(figsize=(7, 4.5)); plt.plot(pr.cum_pct_of_resellers, pr.cum_pct_of_revenue, color=BLUE, lw=2.5)
plt.plot([0, 100], [0, 100], color=GRAY, ls='--'); plt.axvline(10, color=GRAY, lw=1)
plt.xlabel('% of resellers (largest first)'); plt.ylabel('% of reseller revenue'); plt.title('Top 10% of resellers = 43% of reseller revenue'); plt.show()""")
md("""The top 10% of resellers (64 of 635) bring 43.2% of reseller revenue and the top 20% bring 66.7%. The largest single reseller is 1.1%.
Among internet customers, the top 10% (1,849 of 18,484) bring 40.3% and the bottom half only 2.0%.
This is a moderate, not an extreme, Pareto: no single account is a risk, but the long tail of the bottom 50% adds under 5% of revenue.""")
nb["cells"] = C
nb["metadata"]["kernelspec"] = {"display_name": "Python 3", "language": "python", "name": "python3"}
Path(__file__).resolve().parents[1].joinpath("notebooks", "analysis.ipynb").write_text(nbf.writes(nb))
