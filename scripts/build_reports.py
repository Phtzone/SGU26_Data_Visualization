"""Build native Word reports from the reviewed 2026 snapshot and exported notebook plots."""
import json
from pathlib import Path
from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from PIL import Image

root = Path(__file__).resolve().parents[1]
navy, teal, gray = '132E4C', '006C64', '44596B'
topics = []
for line in (root/'scripts/report_content.txt').read_text(encoding='utf8').splitlines():
    if '|' in line:
        section, title, fig = line.split('|')
        topics.append(dict(section=section,title=title,fig=fig,body=[]))
    else:
        topics[-1]['body'].append(line)


def text(p, value, size=12, color=navy, bold=False):
    r = p.add_run(value)
    r.font.name = "Arial"
    r.font.size = Pt(size)
    r.bold = bold
    r.font.color.rgb = RGBColor.from_string(color)
    return r


def para(value, size=12, color=navy, bold=False, before=0, after=9, new=False, heading=False):
    p = doc.add_paragraph(style='Heading 1' if heading else 'Normal')
    p.paragraph_format.page_break_before = new
    p.paragraph_format.space_before = Pt(before)
    p.paragraph_format.space_after = Pt(after)
    p.paragraph_format.line_spacing = 1.15
    text(p,value,size,color,bold)
    return p


def figure(key):
    file = root/('demo/overview-1366.png' if key=='demo' else f'docs/figures/{key.zfill(2)}.png')
    with Image.open(file) as img:
        w,h=img.size
    p=doc.add_paragraph()
    p.alignment=1
    p.add_run().add_picture(str(file),width=Cm(min(17.4,8.8*w/h)))


def wireframe():
    table=doc.add_table(rows=6,cols=5)
    table.style='Table Grid'
    for i in range(6):
        table.rows[i].height=Cm(1.05)
    table.cell(0,0).merge(table.cell(5,0)).text='Bộ lọc\n\nNăm\nNước\nGiai đoạn\nMàu\n\nTải CSV'
    for j,s in enumerate(['CO₂','CO₂/người','Quốc gia','Điện sạch'],1):
        table.cell(0,j).text=s
    for j,s in enumerate(['Bản đồ thế giới','Xếp hạng quốc gia','Năm và tích lũy','Xu hướng và dự báo','Nguồn và giới hạn'],1):
        table.cell(j,1).merge(table.cell(j,4)).text=s
    for row in table.rows:
        for cell in row.cells:
            for p in cell.paragraphs:
                p.alignment=1
                for r in p.runs:r.font.size=Pt(10)


for kind,kicker,n in [('midterm','GIỮA KỲ',12),('final','CUỐI KỲ',len(topics))]:
    folder=root/'reports'/kind
    folder.mkdir(exist_ok=True,parents=True)
    doc=Document()
    sec=doc.sections[0]
    sec.page_width,sec.page_height=Cm(21),Cm(29.7)
    sec.top_margin,sec.bottom_margin=Cm(2.2),Cm(2.1)
    sec.left_margin=sec.right_margin=Cm(1.8)
    text(sec.header.paragraphs[0],'SGU26     /     TRỰC QUAN HÓA DỮ LIỆU                                     BÁO CÁO '+kicker,9,teal,True)
    foot=sec.footer.paragraphs[0]
    text(foot,'SGU26     •     Năng lượng và phát thải CO₂                                            ',10,gray)
    field=OxmlElement('w:fldSimple')
    field.set(qn('w:instr'),'PAGE')
    foot._p.append(field)
    para('BÁO CÁO '+kicker+'     /     2026',13,teal,True,before=50)
    para('Chuyển dịch năng lượng\nvà phát thải CO₂',32,navy,True,after=20)
    para('Việt Nam trong bối cảnh toàn cầu và năm nền kinh tế ASEAN khác',16,gray,after=26)
    figure('10')
    para('Tỷ trọng điện tái tạo trong sản lượng điện năm 2024. Nguồn dữ liệu OWID Energy.',10,gray)
    para('Câu hỏi nghiên cứu',14,teal,True,before=16)
    para('Khi điện tái tạo chiếm tỷ trọng lớn hơn, tổng phát thải có giảm? Câu trả lời thay đổi thế nào khi xét thêm thương mại và tăng trưởng kinh tế?',14)
    para('Mục lục',23,navy,True,new=True,heading=True)
    for i,t in enumerate(topics[:n],3):
        para(f"{i:02}     {t['title']}",10.5 if n>12 else 12,navy,False,after=4 if n>12 else 10)
    para(f'{n+3:02}     Tài liệu tham khảo và phụ lục',11,teal,True)
    for j,t in enumerate(topics[:n],1):
        para(f"{j:02}    /    {t['section'].upper()}",11,teal,True,new=True)
        para(t['title'],21,navy,True,after=12,heading=True)
        para(t['body'][0],13,navy,True)
        if t['fig']=='wire':
            wireframe()
        else:
            figure(t['fig'])
        source={'wire':'Phác thảo bố cục Streamlit','demo':'Ảnh chụp ứng dụng ở 1366 × 768 px'}.get(t['fig'],'Dữ liệu OWID CO₂ và Energy, nhóm thu nhập theo World Bank')
        para(f'Hình {j:02}. {source}.',9.5,gray,after=12)
        para(t['body'][1])
        para(t['body'][2])
    para('Tài liệu tham khảo và phụ lục',21,navy,True,new=True,heading=True)
    for ref in [
        'Our World in Data. (2026a). CO₂ and greenhouse gas emissions [Bộ dữ liệu]. https://github.com/owid/co2-data',
        'Our World in Data. (2026b). Energy [Bộ dữ liệu]. https://github.com/owid/energy-data',
        'World Bank. (2026). Country API [Bảng phân loại thu nhập]. Truy xuất ngày 14/12/2026 từ https://api.worldbank.org/v2/country?format=json&per_page=400',
        'Knaflic, C. N. (2015). Storytelling with data: A data visualization guide for business professionals. Wiley.',
        'Chen, C., Härdle, W., & Unwin, A. (Eds.). (2008). Handbook of data visualization. Springer. https://doi.org/10.1007/978-3-540-33037-0',
        'Hyndman, R. J., & Athanasopoulos, G. (2021). Forecasting: Principles and practice (3rd ed.). OTexts. https://otexts.com/fpp3/tscv.html',
        'Kruskal, W. H., & Wallis, W. A. (1952). Use of ranks in one-criterion variance analysis. Journal of the American Statistical Association, 47(260), 583–621. https://doi.org/10.1080/01621459.1952.10483441']:
        para(ref,11)
    para('Cách đối chiếu',15,teal,True,before=12)
    para('Mở notebook HTML để đọc giá trị khi di chuột. Các bảng tra gốc nằm trong data/reference. Tệp data/manifest.json ghi mã kiểm tra dữ liệu. Mục kiểm thử có các phép đối chiếu tổng nhóm, năm dự báo và sai số Kaya.')
    para('Bản chụp dữ liệu ngày 14/12/2026. Các hình minh họa và kết quả thống kê được tính từ cùng bản lưu. Dấu phẩy trong văn bản tiếng Việt là dấu thập phân. Biểu đồ tương tác dùng định dạng số tiếng Anh.',11,gray)
    doc.save(folder/f'{kind}.docx')
    print(kind,n+3)
