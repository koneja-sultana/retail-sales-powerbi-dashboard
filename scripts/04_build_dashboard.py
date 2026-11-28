"""Build dashboard/dashboard.html: one self-contained Plotly page with a fiscal-year dropdown.

All numbers are computed from the DuckDB star schema (same v_sales view as the SQL files).
Open dashboard.html directly in a browser. Add #FY2019 etc. to the URL to preselect a year.
"""
import json
import sys
from pathlib import Path

import pandas as pd
from plotly.offline import get_plotlyjs

sys.path.insert(0, str(Path(__file__).resolve().parent))
from importlib import import_module


def add_mobile(html):
    """Insert the shared mobile CSS/JS (scripts/mobile_snippet.html) before the closing </body>."""
    snip = (Path(__file__).resolve().parent / "mobile_snippet.html").read_text(encoding="utf-8")
    i = html.rfind("</body>")
    return html[:i] + snip + html[i:]

ROOT = Path(__file__).resolve().parents[1]
con = import_module("03_run_sql").connect()
YEARS = ["FY2018", "FY2019", "FY2020"]
MAXDOY = con.execute("SELECT MAX(fiscal_doy) FROM v_sales WHERE fiscal_year='FY2020'").fetchone()[0]


def q(sql):
    return con.execute(sql).df()


# Monthly series with rolling 3-month average (complete months only)
monthly = q("""
WITH m AS (SELECT month_start, fiscal_year, SUM(revenue) revenue, SUM(gross_profit) gp
           FROM v_sales GROUP BY 1,2)
SELECT month_start, fiscal_year, revenue, gp,
       AVG(revenue) OVER (ORDER BY month_start ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) AS roll3_avg,
       COUNT(*) OVER (ORDER BY month_start ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) AS n,
       CASE WHEN month_start=(SELECT MAX(month_start) FROM m) THEN 0 ELSE 1 END AS complete
FROM m ORDER BY month_start""")
monthly["label"] = pd.to_datetime(monthly.month_start).dt.strftime("%b %Y")
monthly.loc[monthly.n < 3, "roll3_avg"] = None
monthly = monthly[monthly.complete == 1]


def where(fy):
    return "" if fy == "All" else f"WHERE fiscal_year = '{fy}'"


def kpis(fy):
    r = q(f"""SELECT SUM(revenue) revenue, SUM(gross_profit) gp, COUNT(DISTINCT sales_order) orders
              FROM v_sales {where(fy)}""").iloc[0]
    out = dict(revenue=r.revenue, gp=r.gp, margin=100 * r.gp / r.revenue, orders=int(r.orders),
               aov=r.revenue / r.orders)
    # YoY: FY2019 vs FY2018 full year; FY2020 and "All" use FY2020 vs FY2019 like for like
    # (both cut at fiscal day MAXDOY = 15 Jun) because the data ends on 15 Jun 2020.
    lfl = lambda y: q(f"SELECT SUM(revenue) v FROM v_sales WHERE fiscal_year='{y}' AND fiscal_doy<={MAXDOY}").v[0]
    full = lambda y: q(f"SELECT SUM(revenue) v FROM v_sales WHERE fiscal_year='{y}'").v[0]
    if fy == "FY2018":
        out["yoy"], out["yoy_note"] = None, "no prior year"
    elif fy == "FY2019":
        out["yoy"], out["yoy_note"] = 100 * (full("FY2019") / full("FY2018") - 1), "vs FY2018"
    else:
        out["yoy"] = 100 * (lfl("FY2020") / lfl("FY2019") - 1)
        out["yoy_note"] = "FY2020 vs FY2019, same days (to 15 Jun)"
    return out


def block(fy):
    cat = q(f"""SELECT category, SUM(revenue) revenue, 100.0*SUM(gross_profit)/SUM(revenue) margin
                FROM v_sales {where(fy)} GROUP BY 1 ORDER BY 2 DESC""")
    prod = q(f"""SELECT product, category, SUM(revenue) revenue, 100.0*SUM(gross_profit)/SUM(revenue) margin
                 FROM v_sales {where(fy)} GROUP BY 1,2 ORDER BY 3 DESC LIMIT 10""")
    ter = q(f"""SELECT country, channel, SUM(revenue) revenue FROM v_sales {where(fy)} GROUP BY 1,2""")
    order = ter.groupby("country").revenue.sum().sort_values().index.tolist()
    mm = monthly if fy == "All" else monthly[monthly.fiscal_year == fy]
    return dict(
        kpi=kpis(fy),
        months=dict(x=mm.label.tolist(), rev=mm.revenue.round(0).tolist(),
                    roll=[None if pd.isna(v) else round(v) for v in mm.roll3_avg]),
        cat=dict(x=cat.category.tolist(), rev=cat.revenue.round(0).tolist(), margin=cat.margin.round(1).tolist()),
        prod=dict(x=prod["product"].tolist()[::-1], rev=prod.revenue.round(0).tolist()[::-1],
                  margin=prod.margin.round(1).tolist()[::-1]),
        ter=dict(order=order, **{ch: [round(float(ter[(ter.country == c) & (ter.channel == ch)].revenue.sum()))
                                      for c in order] for ch in ["Reseller", "Internet"]}),
    )


data = {fy: block(fy) for fy in ["All"] + YEARS}
table = q("""SELECT fiscal_year, SUM(revenue) revenue, SUM(gross_profit) gp, COUNT(DISTINCT sales_order) orders
             FROM v_sales GROUP BY 1 ORDER BY 1""").to_dict("records")

HTML = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Retail Sales KPI Dashboard - AdventureWorks</title>
<style>
:root{color-scheme:light;--surface:#fff;--page:#f6f7f9;--text:#191919;--muted:#666;--grid:#e6e6e6;
 --s1:#257de0;--s2:#f47230;--gray:#b9b9b9;--card:#fff;--line:#dcdcdc}
@media (prefers-color-scheme:dark){:root{color-scheme:dark;--surface:#191919;--page:#101010;--text:#efefef;
 --muted:#9c9c9c;--grid:#2d2d2d;--s1:#338ced;--s2:#e76624;--gray:#6b6b6b;--card:#191919;--line:#333}}
*{box-sizing:border-box}
body{margin:0;background:var(--page);color:var(--text);font:14px/1.45 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
.wrap{max-width:1280px;margin:0 auto;padding:20px}
header{display:flex;justify-content:space-between;align-items:flex-end;flex-wrap:wrap;gap:12px;margin-bottom:16px}
h1{font-size:22px;margin:0}.sub{color:var(--muted);font-size:13px;margin-top:2px}
label{font-size:12px;color:var(--muted);display:block;margin-bottom:2px}
select{font:inherit;padding:6px 10px;border:1px solid var(--line);border-radius:6px;background:var(--card);color:var(--text)}
.kpis{display:grid;grid-template-columns:repeat(6,1fr);gap:12px;margin-bottom:16px}
.kpi{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:12px 14px}
.kpi .l{font-size:12px;color:var(--muted)}.kpi .v{font-size:26px;font-weight:600;margin-top:2px;font-variant-numeric:tabular-nums}
.kpi .n{font-size:11px;color:var(--muted);min-height:15px}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:12px}
.card{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:12px 14px}
.card.wide{grid-column:1/-1}
.card h2{font-size:15px;margin:0 0 2px}.card p{font-size:12px;color:var(--muted);margin:0 0 4px}
.chart{height:340px}.chart.short{height:300px}
details{margin-top:12px;font-size:13px}table{border-collapse:collapse;margin-top:8px}
td,th{padding:4px 12px;border-bottom:1px solid var(--line);text-align:right}th:first-child,td:first-child{text-align:left}
footer{color:var(--muted);font-size:12px;margin-top:14px}
@media(max-width:900px){.kpis{grid-template-columns:repeat(2,1fr)}.grid{grid-template-columns:1fr}}
</style></head><body><div class="wrap">
<header><div><h1>Retail Sales KPI Dashboard</h1>
<div class="sub">AdventureWorks Sales sample. Fiscal year runs July to June. Data ends 15 Jun 2020, so FY2020 is 11.5 months.</div></div>
<div><label for="fy">Fiscal year</label><select id="fy"><option>All</option><option>FY2018</option><option>FY2019</option><option>FY2020</option></select></div></header>
<section class="kpis" id="kpis"></section>
<section class="grid">
<div class="card wide"><h2 id="t1"></h2><p>Monthly revenue (bars) and rolling 3-month average (line). Same axis. June 2020 is left out because the month is incomplete.</p><div id="c1" class="chart"></div></div>
<div class="card"><h2 id="t2"></h2><p>Revenue by category. Label shows gross margin %.</p><div id="c2" class="chart short"></div></div>
<div class="card"><h2 id="t3"></h2><p>Top 10 products by revenue. Label shows gross margin %.</p><div id="c3" class="chart short"></div></div>
<div class="card wide"><h2 id="t4"></h2><p>Revenue by country and channel.</p><div id="c4" class="chart short"></div></div>
</section>
<details><summary>Table view of the headline numbers</summary><table id="tbl"></table></details>
<footer>Personal portfolio project using public data. Data: Microsoft AdventureWorks Sales sample (MIT licence). Revenue = Sales Amount. Gross profit = Sales Amount - Total Product Cost.</footer>
</div>
<script>__PLOTLY__</script>
<script>
const D=__DATA__, T=__TABLE__;
const css=n=>getComputedStyle(document.documentElement).getPropertyValue(n).trim();
const money=v=>v>=1e6?'$'+(v/1e6).toFixed(2)+'M':v>=1e3?'$'+(v/1e3).toFixed(0)+'K':'$'+v.toFixed(0);
const sel=document.getElementById('fy');
function layout(extra){const c={text:css('--text'),muted:css('--muted'),grid:css('--grid')};
 return Object.assign({paper_bgcolor:'rgba(0,0,0,0)',plot_bgcolor:'rgba(0,0,0,0)',margin:{l:60,r:20,t:10,b:40},
  font:{color:c.text,size:12},xaxis:{gridcolor:c.grid,linecolor:c.grid,tickfont:{color:c.muted}},
  yaxis:{gridcolor:c.grid,zeroline:false,tickfont:{color:c.muted},tickprefix:'$',separatethousands:true},
  legend:{orientation:'h',y:1.12,x:0},hoverlabel:{font:{size:12}}},extra||{});}
function render(){
 const fy=sel.value,d=D[fy],k=d.kpi,s1=css('--s1'),s2=css('--s2'),gray=css('--gray');
 history.replaceState(null,'','#'+fy);
 const yoy=k.yoy===null?'n/a':(k.yoy>=0?'+':'')+k.yoy.toFixed(1)+'%';
 const cards=[['Revenue',money(k.revenue),''],['Gross profit',money(k.gp),''],['Margin %',k.margin.toFixed(1)+'%','gross profit / revenue'],
  ['Orders',k.orders.toLocaleString(),'distinct sales orders'],['Avg order value','$'+Math.round(k.aov).toLocaleString(),'revenue / orders'],
  ['Revenue YoY %',yoy,k.yoy_note]];
 document.getElementById('kpis').innerHTML=cards.map(c=>`<div class="kpi"><div class="l">${c[0]}</div><div class="v">${c[1]}</div><div class="n">${c[2]}</div></div>`).join('');
 document.getElementById('t1').textContent=fy==='All'?'Revenue stepped up each year and is still climbing':'Monthly revenue and rolling 3-month average, '+fy;
 const tot=d.cat.rev.reduce((a,b)=>a+b,0),bm=d.cat.margin.indexOf(Math.max(...d.cat.margin));
 document.getElementById('t2').textContent=d.cat.x[0]+' bring '+Math.round(100*d.cat.rev[0]/tot)+'% of revenue; '+d.cat.x[bm]+' earn the best margin ('+d.cat.margin[bm]+'%)';
 const nb=d.prod.x.length, ter=d.ter, tt=ter.order.map((c,i)=>ter.Reseller[i]+ter.Internet[i]), ti=tt.indexOf(Math.max(...tt)), gt=tt.reduce((a,b)=>a+b,0);
 document.getElementById('t3').textContent='Top 10 products: '+money(d.prod.rev.reduce((a,b)=>a+b,0))+' of '+money(tot)+' revenue';
 document.getElementById('t4').textContent=ter.order[ti]+' leads with '+Math.round(100*tt[ti]/gt)+'% of revenue; reseller share there is '+Math.round(100*ter.Reseller[ti]/tt[ti])+'%';
 Plotly.react('c1',[{type:'bar',x:d.months.x,y:d.months.rev,name:'Monthly revenue',marker:{color:s1},hovertemplate:'%{x}<br>Revenue %{y:$,.0f}<extra></extra>'},
  {type:'scatter',mode:'lines',x:d.months.x,y:d.months.roll,name:'Rolling 3M average',line:{color:s2,width:2.5},connectgaps:false,hovertemplate:'%{x}<br>Rolling 3M avg %{y:$,.0f}<extra></extra>'}],
  layout({bargap:.25,margin:{l:60,r:20,t:10,b:70},xaxis:{tickangle:-45,gridcolor:css('--grid'),tickfont:{color:css('--muted')},nticks:fy==='All'?18:12}}),{displayModeBar:false,responsive:true,scrollZoom:false});
 Plotly.react('c2',[{type:'bar',orientation:'h',y:d.cat.x.slice().reverse(),x:d.cat.rev.slice().reverse(),marker:{color:s1},
  text:d.cat.x.map((c,i)=>money(d.cat.rev[i])+'  |  margin '+d.cat.margin[i]+'%').reverse(),textposition:'outside',cliponaxis:false,
  hovertemplate:'%{y}<br>Revenue %{x:$,.0f}<extra></extra>'}],
  layout({margin:{l:90,r:150,t:10,b:30},xaxis:{gridcolor:css('--grid'),tickprefix:'$',tickfont:{color:css('--muted')}},yaxis:{tickfont:{color:css('--text')}}}),{displayModeBar:false,responsive:true,scrollZoom:false});
 Plotly.react('c3',[{type:'bar',orientation:'h',y:d.prod.x,x:d.prod.rev,marker:{color:s1},text:d.prod.rev.map((v,i)=>money(v)+'  |  '+d.prod.margin[i]+'%'),
  textposition:'outside',cliponaxis:false,hovertemplate:'%{y}<br>Revenue %{x:$,.0f}<extra></extra>'}],
  layout({margin:{l:170,r:110,t:10,b:30},xaxis:{gridcolor:css('--grid'),tickprefix:'$',tickfont:{color:css('--muted')}},yaxis:{tickfont:{color:css('--text')},automargin:true}}),{displayModeBar:false,responsive:true,scrollZoom:false});
 Plotly.react('c4',[['Reseller',s1],['Internet',s2]].map(([n,c])=>({type:'bar',orientation:'h',name:n,y:d.ter.order,x:d.ter[n],marker:{color:c,line:{color:css('--surface'),width:2}},
  hovertemplate:'%{y}<br>'+n+' %{x:$,.0f}<extra></extra>'})),
  layout({barmode:'stack',margin:{l:110,r:20,t:10,b:30},xaxis:{gridcolor:css('--grid'),tickprefix:'$',tickfont:{color:css('--muted')}},yaxis:{tickfont:{color:css('--text')}}}),{displayModeBar:false,responsive:true,scrollZoom:false});
}
document.getElementById('tbl').innerHTML='<tr><th>Fiscal year</th><th>Revenue</th><th>Gross profit</th><th>Orders</th></tr>'+
 T.map(r=>`<tr><td>${r.fiscal_year}</td><td>${money(r.revenue)}</td><td>${money(r.gp)}</td><td>${r.orders.toLocaleString()}</td></tr>`).join('');
const h=location.hash.slice(1); if(D[h]) sel.value=h;
sel.addEventListener('change',render); render();
matchMedia('(prefers-color-scheme: dark)').addEventListener('change',render);
</script></body></html>"""

html = (HTML.replace("__PLOTLY__", get_plotlyjs())
        .replace("__DATA__", json.dumps(data, default=float))
        .replace("__TABLE__", json.dumps(table, default=float)))
html = add_mobile(html)
out = ROOT / "dashboard" / "dashboard.html"
out.write_text(html, encoding="utf-8")
print(f"wrote {out} ({out.stat().st_size / 1e6:.1f} MB)")
