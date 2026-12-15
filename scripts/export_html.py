"""Build a self-contained reader from the executed notebook, including local map data."""
from pathlib import Path
from html import escape
import json
import sys
import re

import mistune
import nbformat
from plotly.offline import get_plotlyjs

root = Path(__file__).resolve().parents[1]
source = Path(sys.argv[1]) if len(sys.argv)>1 else root/"notebooks/SGU26_Global_Energy_CO2_Visualization.ipynb"
nb = nbformat.read(source, as_version=4)
markdown = mistune.create_markdown(plugins=["table"])


def render_markdown(content):
    content = re.sub(r'<a id="(power|coal)"></a>', r'[[anchor-\1]]', content)
    content = content.replace('<a id="contents"></a>', '')
    content = re.sub(r'<a id="part-\d+"></a>', '', content)
    fragment = markdown(content).replace("<h3>Mục lục chuyên sâu", '<h3 id="contents">Mục lục chuyên sâu')
    fragment = re.sub(r'<p>\[\[anchor-(power|coal)\]\]</p>', r'<span id="\1"></span>',fragment)
    return re.sub(r'<h2>([0-9]+)\.', r'<h2 id="part-\1">\1.', fragment)


html = ["""<!doctype html><html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>SGU26 · Chuyển dịch năng lượng</title>
<style>""", (root / "scripts/reader.css").read_text(encoding="utf8"), "</style><body>",
        "<script>", get_plotlyjs(), "</script><script>window.PlotlyGeoAssets={topojson:{world_110m:",
        (root / "static/world_110m.json").read_text(encoding="utf8"), "}};</script>"]
links = [(0,"Tóm tắt"),(1,"Câu hỏi"),(2,"Dữ liệu"),(3,"EDA"),(4,"Người dùng"),(5,"Bố cục"),
         (6,"Thiết kế"),(7,"Toàn cầu"),(8,"ASEAN"),(9,"Kaya"),(10,"Thống kê"),(11,"Dự báo"),
         (12,"Đánh giá"),(13,"Kết luận"),(14,"Nguồn")]
html.append("""<header><div class="tools"><strong>SGU26　/　NĂNG LƯỢNG & CO₂</strong>
<span role="status" id="status"></span><button id="fast" aria-pressed="true">Phân tích chuyên sâu</button>
<label for="vision">Thị giác</label><select id="vision"><option value="normal">Màu gốc</option>
<option value="deuteranopia">Deuteranopia</option><option value="grayscale">In xám</option></select></div>""")
html.append('<nav id="book-nav" hidden aria-label="Mục lục">' + ''.join(
    f'<a href="#part-{i}">{label}</a>' for i,label in links) + '</nav><nav id="story-nav" aria-label="Năm hồi"></nav></header><main><article id="guide"></article><article id="book" hidden>')
html.extend(["<script>", (root/"scripts/reader.js").read_text(encoding="utf8"), "</script>"])
index = 0
chapters = []
actions = []
figure_keys = {0:"trends", 1:"world", 15:"asean", 17:"mix", 18:"coal", 19:"intensity"}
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
        meta = out.get("metadata", {})
        if "chapters" in meta:
            chapters = meta["chapters"]
        if "actions" in meta:
            actions = meta["actions"]
        fig = data.get("application/vnd.plotly.v1+json")
        if fig:
            layout = fig["layout"]
            title = layout.get("title", {}).pop("text", "")
            heading, _, caption = (re.sub("<[^>]*>", "", part) for part in title.partition("<br>"))
            layout.setdefault("margin", {})["t"] = 60
            annotations = layout.get("annotations", [])
            source_label = next((a["text"] for a in annotations if a.get("name") == "source"), "")
            layout["annotations"] = [a for a in annotations if a.get("name") != "source"]
            layout["margin"]["b"] = 70
            audit = "deuteranopia" in heading.lower()
            wide = len(layout.get("annotations", [])) > 4 or any(t["type"] in ("parcoords", "splom") for t in fig["data"])
            payload = json.dumps(fig, ensure_ascii=False).replace("</", "<\\/")
            key = figure_keys.get(index, f"plot-{index}")
            if index == 0:
                html.append('<div class="panels">')
            if key == "world":
                html.append('<span id="world" style="position:absolute"></span>')
            html.append(f'<section data-figure="{key}" class="card {"wide" if wide and index>1 else ""}" tabindex="0" aria-label="{escape(heading)}">'
                        f'<h3>{escape(heading)}</h3><small id="caption-{index}">{escape(caption)}</small>'
                        f'<figure aria-describedby="caption-{index}" aria-label="{escape(heading)}" id="f{index}"></figure>'
                        f'<small class="source">{escape(source_label)}</small></section>'
                        f'<script type="application/json" id="f{index}-data">{payload}</script>'
                        f'<script>draw("f{index}",{json.dumps(audit)})</script>')
            if index == 1:
                html.append('</div>')
            index += 1
        elif "text/markdown" in data:
            html.append(markdown(data["text/markdown"]))
        elif meta.get("story_block") or "chapters" in meta:
            block = meta.get("story_block", "opening")
            html.append(f'<section data-block="{block}">'+data["text/html"]+"</section>")
        elif "text/html" in data and "<table" in data["text/html"] and "<script" not in data["text/html"]:
            html.append("<section>"+data["text/html"]+"</section>")
        elif out.output_type == "stream" or "text/plain" in data:
            html.append("<pre>"+escape(out.get("text", data.get("text/plain","")))+"</pre>")
if len(chapters) != 5 or index != 30 or not actions:
    raise ValueError("Expected a fully executed five-chapter notebook with 30 plots")
payload = json.dumps({"chapters":chapters,"actions":actions}, ensure_ascii=False).replace("</","<\\/")
html.append(f'</article></main><script type="application/json" id="narrative">{payload}</script></body></html>')
source.with_suffix(".html").write_text("\n".join(html), encoding="utf8")
print(index, "figures")
