// NODE_PATH must contain the local @oai/artifact-tool installation.
const fs = require("node:fs");
const {Presentation, PresentationFile} = require("@oai/artifact-tool");
const topics = [];
for(const line of fs.readFileSync("scripts/report_content.txt","utf8").trim().split(/\r?\n/)){
  if(line.includes("|")){
    const [section,title,key] = line.split("|");
    topics.push({section,title,key,notes:[]});
  } else topics.at(-1).notes.push(line);
}
const midterm = [
[1,"2010–2024","Tỷ trọng điện tái tạo của Việt Nam tăng 11,08 điểm phần trăm. Tổng CO₂ thay đổi thế nào?","Điện tái tạo tăng, CO₂ Việt Nam có giảm?","12"],
[2,"Hai mốc đo","So sánh lượng phát thải trong năm với phần tích lũy từ đầu chuỗi."],
[3,"Hai loại biến thiên","Tách khác biệt giữa các nước khỏi độ bất định của trung bình."],
[4,"8.028 dòng","Ghép hai bảng theo thực thể và năm, giữ 223 mã từ 1990 đến 2025."],
[5,"Tấn mỗi người","Bản đồ dùng tỷ lệ để so sánh nơi có quy mô dân số khác nhau."],
[6,"17 mã","Các mã chưa phân loại vẫn được giữ cho phân tích từng quốc gia."],
[7,"Thứ hạng","Dùng đường để theo dõi vị trí qua các năm. Dùng thanh để đo khoảng cách."],
[8,"Bốn KPI","Thanh bên điều chỉnh quốc gia và năm. Bản đồ và xếp hạng chia sẻ cùng ngữ cảnh."],
[9,"Trước","Nhiều màu cùng cạnh tranh sự chú ý. Nhãn nghiêng làm chậm việc đọc tên."],
[10,"Sau","Thanh ngang, nhãn trực tiếp và một màu nhấn giúp nhận ra nước dẫn đầu."],
[11,"Ba chế độ","Kiểm tra màu gốc, mô phỏng deuteranopia và bản in xám."],
[12,"Kiểm tra demo","Đổi năm, thử quốc gia thiếu dữ liệu và đối chiếu dự báo với notebook."]
];
// Slide 1–9 follow the five-minute story. The remaining slides support questions.
const final = [
[1,"2010–2024","Việt Nam sản xuất ngày càng nhiều điện tái tạo. Tổng phát thải sẽ đi theo hướng nào?","Điện tái tạo tăng, CO₂ Việt Nam có giảm?","cover","0:00 · Mời người nghe dự đoán. Đợi ba giây trước khi chuyển trang."],
[1,"4,48 lần","Điện tái tạo tăng từ 28,62 lên 128,36 TWh. Cùng kỳ, CO₂ lãnh thổ tăng từ 140,98 lên 357,45 triệu tấn.","Cả điện tái tạo và tổng CO₂ đều tăng","12","0:20 · Chỉ vào hai đường Việt Nam. Điện là một phần của nền kinh tế."],
[20,"Đối chiếu","Hai tỷ trọng tăng gần bằng nhau. Tốc độ tăng CO₂ tính từ hai mức phát thải ban đầu khác nhau.","CO₂ Việt Nam tăng nhanh hơn mức chung của thế giới","compare","0:40 · Đọc từng hàng theo chiều ngang. Tốc độ tăng không cho biết nước nào phát thải nhiều hơn."],
[20,"42,28%","Việt Nam có tỷ trọng cao nhất năm 2024. Malaysia tăng nhiều nhất từ 2010, với 14,27 điểm phần trăm.","Trong sáu nước ASEAN, ai dẫn đầu về điện tái tạo?","15","1:05 · Phân biệt mức cuối kỳ với mức tăng. Hỏi liệu sản lượng điện hóa thạch có giảm."],
[21,"52,92%","Điện hóa thạch chiếm 52,92% phần sản lượng tăng thêm, dù tỷ trọng của nguồn này giảm.","Việt Nam sản xuất thêm 211,86 TWh điện","power","1:30 · Một TWh bằng một tỷ kWh. Lấy 112,12 chia cho 211,86. Mẫu số là phần tăng thêm, không phải tổng điện năm 2024."],
[21,"75,3%","CO₂ từ than tăng 162,916 triệu tấn trên toàn nền kinh tế. Tổng CO₂ tăng ròng 216,473 triệu tấn.","Than đóng góp nhiều nhất vào mức tăng CO₂","26","2:25 · Đọc từ cột đầu đến cột cuối. Than dùng trong công nghiệp cũng nằm trong số này. Không quy toàn bộ cho điện than."],
[30,"Cả nền kinh tế","Số liệu gồm cả than dùng trong công nghiệp. Cần dữ liệu theo ngành để tính riêng phần phát thải từ điện than.","Có thể quy toàn bộ mức tăng từ than cho ngành điện?","demo","3:00 · Mở Câu chuyện, chọn chương 4. Nếu mất kết nối, quay lại hình phân rã ở trang 6. Dữ liệu chưa tách than theo ngành."],
[21,"484,32 g CO₂e/kWh","Cường độ phát thải vòng đời năm 2024 thấp hơn mức 553,89 năm 2019 nhưng cao hơn mức 450,72 năm 2010.","Cường độ phát thải điện đã giảm so với năm nào?","27","3:30 · Đọc theo g CO₂e/kWh. So sánh với 553,89 năm 2019 và 450,72 năm 2010."],
[1,"Kết luận","Tỷ trọng điện tái tạo tăng, nhưng cả sản lượng điện hóa thạch và tổng phát thải CO₂ đều tăng.","Việt Nam từ 2010 đến 2024 qua ba con số","close","4:15 · Nhắc lại đơn vị và phạm vi của từng số. Dừng ở đây để nhận câu hỏi."],
[4,"8.028 dòng","223 mã quốc gia và vùng lãnh thổ. Độ phủ cho phép so sánh CO₂ đến 2025, điện đến 2024 và GDP đến 2022."],
[2,"Hai vai trò","Nhà quản lý so sánh thứ hạng. Chuyên viên kiểm tra độ phủ và độ nhạy của kết quả.","Ai cần đọc biểu đồ này và để làm gì?"],
[11,"Ba chế độ","Nhãn và chiều dài thanh vẫn thể hiện thứ hạng khi màu thay đổi."],
[18,"+10,31%","CO₂ theo tiêu dùng của Mỹ tăng trong 1990–2022, dù CO₂ lãnh thổ giảm 1,25%."],
[22,"168 quan sát","Sai lệch khi tính lại tổng CO₂ từ bốn thành phần Kaya đều dưới 0,061%."],
[26,"204 mã","Phân phối CO₂ bình quân đầu người khác nhau giữa bốn nhóm thu nhập năm 2025."],
[29,"36,83 Gt","Đổi năm bắt đầu từ 2000 sang 2005 cho kết quả 39,00 Gt. Kiểm tra ngoài mẫu chỉ tới sáu năm.","Dự báo CO₂ năm 2035 nhạy với năm bắt đầu","25"]
];
const tables = {
 compare:[["Thay đổi từ 2010 đến 2024","Việt Nam","Thế giới"],["Tỷ trọng điện tái tạo (điểm phần trăm)","+11,08","+12,21"],["Tổng CO₂ lãnh thổ (%)","+153,55","+15,97"]],
 power:[["Sản lượng (TWh)","2010","2024","Tăng thêm"],["Điện tái tạo","28,62","128,36","+99,74"],["Điện hóa thạch","63,10","175,22","+112,12"],["Tổng cộng","91,72","303,58","+211,86"]],
 close:[["Chỉ tiêu","Thay đổi hoặc đóng góp"],["Tỷ trọng điện tái tạo","+11,08 điểm phần trăm"],["Sản lượng điện hóa thạch","+112,12 TWh"],["Mức tăng CO₂ từ than trên toàn nền kinh tế","75,3% mức tăng ròng CO₂"]]
};
function evidence(slide,key){
 const values=tables[key], rows=values.length, columns=values[0].length;
 const table=slide.tables.add({rows,columns,left:60,top:210,width:1160,height:295,
   columnWidths:{compare:[620,270,270],power:[410,230,230,290],close:[690,470]}[key],values});
 values.forEach((row,r)=>row.forEach((_,c)=>{
   const cell=table.getCell(r,c);
   cell.fill=r===0?"#102E49":r%2?"#EDF6F5":"#FFFFFF";
   cell.text.style={typeface:"Arial",fontSize:"19pt",bold:!r||c>0,color:!r?"#FFFFFF":c?"#006B62":"#102E49",alignment:c?"right":"left",verticalAlignment:"middle"};
 }));
}
function label(slide,value,x,y,w,h,pt,bold,color){
  const box=slide.shapes.add({geometry:"textbox",position:{left:x,top:y,width:w,height:h},fill:"none",line:{fill:"none",width:0,style:"solid"}});
  box.text=value;
  box.text.style={typeface:"Arial",fontSize:pt+"pt",bold,color,verticalAlignment:"middle",autoFit:"none",wrap:"square"};
}
function picture(slide,path,alt,x,y,w,h){
  const data=fs.readFileSync(path);
  const jpg=path.endsWith(".jpg");
  const iw=jpg?1280:data.readUInt32BE(16),ih=jpg?720:data.readUInt32BE(20),k=Math.min(w/iw,h/ih);
  slide.images.add({blob:data,contentType:jpg?"image/jpeg":"image/png",alt,fit:"contain",position:{left:x+(w-iw*k)/2,top:y+(h-ih*k)/2,width:iw*k,height:ih*k}});
}
async function build(kind,rows){
 const pres=Presentation.create({slideSize:{width:1280,height:720}});
 const dir=".tmp/"+kind;
 fs.mkdirSync(dir,{recursive:true});
 fs.mkdirSync("slides",{recursive:true});
 for(const [i,[num,stat,detail,override,key,cue]] of rows.entries()){
   const slide=pres.slides.add(), t=topics[num-1], cover=i===0;
   const navy="#102E49", teal="#006B62";
   slide.background.fill=cover?"#F0F6F6":"#FFFFFF";
   label(slide,"SGU26     /     "+(kind==="final"?"CUỐI KỲ":"GIỮA KỲ")+"      •      "+(cover?"CHUYỂN DỊCH NĂNG LƯỢNG VÀ PHÁT THẢI CO₂":(kind==="final"?(i>=9?"PHỤ LỤC    /    "+t.section.toUpperCase():"VIỆT NAM    /    2010–2024"):t.section.toUpperCase())),50,24,1030,36,13,true,teal);
   if(!cover) label(slide, String(i+1).padStart(2,"0"),1160,24,80,36,13,true,teal);
   label(slide,override||t.title,50,73,1180,110,cover?32:28,true,navy);
   const file=key==="demo"?"demo/story-4.png":key?"docs/figures/"+key+".png":t.key==="demo"?"demo/overview-1366.png":t.key==="wire"?"docs/wireframe.png":"docs/figures/"+t.key.padStart(2,"0")+".png";
   const wide = !cover && [4,7,11,16,26,28,29].includes(num);
   if(key==="cover"){
     label(slide,stat,50,238,600,90,36,true,teal);
     label(slide,detail,50,332,625,210,24,false,navy);
     picture(slide,"assets/images/vietnam_wind_baclieu.jpg","Điện gió Bạc Liêu",717,196,506,394);
   } else if(tables[key]){
     evidence(slide,key);
     label(slide,detail,50,530,1170,103,19,false,navy);
   } else if(wide){
     picture(slide,file,override||t.title,52,175,1176,365);
     label(slide,stat,52,545,300,82,21,true,teal);
     label(slide,detail,365,545,840,82,17,false,navy);
   } else {
   picture(slide,file,override||t.title,50,190,805,425);
   label(slide,stat,886,204,357,107,stat.length>13?22:28,true,teal);
   label(slide,detail,886,317,346,275,18,false,navy);
   }
   label(slide,key==="cover"?"Ảnh điện gió Bạc Liêu, Wikimedia Commons (CC BY-SA 3.0)":"Năng lượng và CO₂     /     OWID CO₂, OWID Energy và World Bank     •     Bản lưu 14/12/2026",50,645,1180,40,11,false,"#44596B");
   slide.speakerNotes.text=[...(cue?[cue]:t.notes),key==="cover"?"https://commons.wikimedia.org/wiki/File:Bạc_Liêu_windpower_farm.jpg":kind==="final"&&i<9?"Notebook §5.4 · OWID Energy và OWID CO₂, Việt Nam 2010–2024.":"Our World in Data · CO₂ and Energy, World Bank, 14/12/2026"].join("\n\n");
   const png=await pres.export({slide,format:"png",scale:1});
   fs.writeFileSync(dir+"/"+String(i+1).padStart(2,"0")+".png",Buffer.from(await png.arrayBuffer()));
 }
 const file=await PresentationFile.exportPptx(pres);
 await file.save("slides/"+kind+".pptx");
}
(async()=>{await build("midterm",midterm);await build("final",final)})().catch(e=>{console.error(e);process.exitCode=1});
