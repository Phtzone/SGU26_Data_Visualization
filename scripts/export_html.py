"""Build a self-contained reader from the executed notebook, including local map data."""
from pathlib import Path
from html import escape
import json
import re

import mistune
import nbformat
from plotly.offline import get_plotlyjs

root = Path(__file__).resolve().parents[1]
source = next((root / "notebooks").glob("*.ipynb"))
nb = nbformat.read(source, as_version=4)
markdown = mistune.create_markdown(plugins=["table"])


def render_markdown(content):
    fragment = markdown(content)
    return re.sub(r'<h2>([0-9]+)\.', r'<h2 id="part-\1">\1.', fragment)


html = ["""<!doctype html><html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>SGU26 · Chuyển dịch năng lượng</title>
<style>body{font:18px/1.55 Arial;color:#142944;max-width:1180px;margin:auto;padding:30px}
h2{margin-top:60px;border-bottom:2px solid #08766c}h1{font-size:42px}table{border-collapse:collapse}
td,th{padding:6px;border-bottom:1px solid #c7d4da}th{background:#e9f4f6}
pre,section{overflow:auto}details{color:#36517a}figure{margin:30px 0;min-width:1080px}
a{color:#07685f;text-underline-offset:3px}h2{scroll-margin-top:64px;padding-bottom:8px}
nav{position:sticky;top:0;background:#12314b;padding:10px 16px;overflow:auto;white-space:nowrap;z-index:20}
nav a{color:white;font-size:15px;margin-right:24px;text-decoration:none}nav a:hover{text-decoration:underline}
p,li{max-width:92ch}summary{cursor:pointer;font-size:15px}details{margin-top:22px}
section,table{margin-bottom:16px}table{font-size:16px;max-width:100%}
th,td{padding:8px 12px}th{text-align:left}td{vertical-align:top}
table.dataframe td,table.dataframe th{text-align:right;font-variant-numeric:tabular-nums}
table.dataframe tbody th:first-child{text-align:left}table.dataframe{min-width:60%}
@media(max-width:800px){body{padding:12px;font-size:16px}h1{font-size:30px}table{display:block;overflow:auto}}
@media print{nav{display:none}details{display:none}figure{break-inside:avoid}}</style><body>""",
        "<script>", get_plotlyjs(), "</script><script>window.PlotlyGeoAssets={topojson:{world_110m:",
        (root / "static/world_110m.json").read_text(encoding="utf8"), "}};</script>"]
links = [(0,"Tóm tắt"),(1,"Câu hỏi"),(2,"Dữ liệu"),(3,"EDA"),(4,"Người dùng"),(5,"Bố cục"),
         (6,"Thiết kế"),(7,"Toàn cầu"),(8,"ASEAN"),(9,"Kaya"),(10,"Thống kê"),(11,"Dự báo"),
         (12,"Đánh giá"),(13,"Kết luận"),(14,"Nguồn")]
html.append('<nav aria-label="Mục lục">' + ''.join(
    f'<a href="#part-{i}">{label}</a>' for i,label in links) + '</nav>')
index = 0
for cell in nb.cells:
    if cell.cell_type == "markdown":
        html.append(render_markdown(cell.source))
        continue
    if cell.execution_count is None:
        raise ValueError("Execute the notebook first")
    html.append("<details><summary>Mã phân tích</summary><pre>"+escape(cell.source)+"</pre></details>")
    for out in cell.outputs:
        if out.output_type == "error":
            raise ValueError(out.ename)
        data = out.get("data", {})
        fig = data.get("application/vnd.plotly.v1+json")
        if fig:
            payload = json.dumps(fig, ensure_ascii=False).replace("</", "<\\/")
            html.append(f'<section><figure id="f{index}"></figure></section><script>Plotly.newPlot("f{index}",{payload})</script>')
            index += 1
        elif "text/markdown" in data:
            html.append(markdown(data["text/markdown"]))
        elif "text/html" in data and "<table" in data["text/html"] and "<script" not in data["text/html"]:
            html.append("<section>"+data["text/html"]+"</section>")
        elif out.output_type == "stream" or "text/plain" in data:
            html.append("<pre>"+escape(out.get("text", data.get("text/plain","")))+"</pre>")
source.with_suffix(".html").write_text("\n".join(html)+"</body></html>", encoding="utf8")
print(index, "figures")
