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
[1,"11,08 điểm %","Mức tăng tỷ trọng điện tái tạo của Việt Nam từ 2010 đến 2024."],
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
[12,"Kiểm tra demo","Đổi năm, thử quốc gia thiếu dữ liệu và đối chiếu dự báo với bảng xuất."]
];
const final = [
[1,"2010–2024","Tỷ lệ điện tái tạo Việt Nam tăng, trong khi tổng CO₂ tăng từ 141 lên 357 Mt."],
[4,"223 mã ISO","CO₂ có độ phủ đến 2025. Điện dùng năm 2024 để so sánh, GDP dừng ở 2022."],
[2,"Hai vai trò","Quản lý so sánh quốc gia. Chuyên viên kiểm tra độ phủ, sai số và độ nhạy.","Hai vai trò cùng đọc một bộ dữ liệu"],
[11,"Ba chế độ","Vị trí, tên nhóm và chiều dài thanh giữ thông tin khi màu thay đổi."],
[16,"439,34 Gt","Lượng CO₂ Mỹ phát thải tích lũy đến 2025. Trung Quốc đứng đầu riêng năm 2025."],
[18,"+10,31%","CO₂ theo tiêu dùng của Mỹ tăng trong 1990–2022, dù CO₂ lãnh thổ giảm 1,25%."],
[23,"Đức","GDP tăng 93,97% và CO₂ lãnh thổ giảm 36,48% trong 1990–2022."],
[22,"0,061%","Sai lệch tái tạo thấp hơn ngưỡng này trong cả 168 quan sát."],
[20,"42,28%","Tỷ trọng điện tái tạo của Việt Nam năm 2024 cao nhất trong sáu nước."],
[21,"484 g/kWh","Cường độ carbon điện Việt Nam năm 2024, giảm từ 554 g/kWh năm 2019."],
[26,"204 mã","H = 143,62 và ε² = 0,708. Phân phối khác nhau giữa các nhóm thu nhập."],
[28,"1.216 Mt","MAE trung bình của mô hình bậc hai, thấp hơn khoảng 7,5% so với giữ nguyên."],
[29,"36,83 Gt","Dự báo 2035 nếu huấn luyện từ 2000. Đổi mốc sang 2005 cho 39,00 Gt."],
[30,"Demo","Đổi năm 1995 sang 2025, xem Việt Nam và kiểm tra mức thiếu của từng chỉ tiêu."],
[13,"7 ô","Nội suy bảy ô không giải quyết được các khoảng trống kéo dài."],
[1,"Ba chỉ tiêu","Theo dõi tỷ trọng tái tạo, cường độ carbon của điện và tổng CO₂.","Việt Nam cần theo dõi cả điện và tổng phát thải"]
];
function label(slide,value,x,y,w,h,pt,bold,color){
  const box=slide.shapes.add({geometry:"textbox",position:{left:x,top:y,width:w,height:h},fill:"none",line:{fill:"none",width:0,style:"solid"}});
  box.text=value;
  box.text.style={typeface:"Arial",fontSize:pt+"pt",bold,color,verticalAlignment:"middle",autoFit:"none",wrap:"square"};
}
function picture(slide,path,alt,x,y,w,h){
  const data=fs.readFileSync(path);
  const iw=data.readUInt32BE(16),ih=data.readUInt32BE(20),k=Math.min(w/iw,h/ih);
  slide.images.add({blob:data,contentType:"image/png",alt,fit:"contain",position:{left:x+(w-iw*k)/2,top:y+(h-ih*k)/2,width:iw*k,height:ih*k}});
}
async function build(kind,rows){
 const pres=Presentation.create({slideSize:{width:1280,height:720}});
 const dir=".tmp/"+kind;
 fs.mkdirSync(dir,{recursive:true});
 fs.mkdirSync("slides",{recursive:true});
 for(const [i,[num,stat,detail,override]] of rows.entries()){
   const slide=pres.slides.add(), t=topics[num-1], cover=i===0;
   const navy="#102E49", teal="#006B62";
   slide.background.fill=cover?"#F0F6F6":"#FFFFFF";
   label(slide,"SGU26     /     "+(kind==="final"?"CUỐI KỲ":"GIỮA KỲ")+"      •      "+(cover?"CHUYỂN DỊCH NĂNG LƯỢNG VÀ PHÁT THẢI CO₂":t.section.toUpperCase()),50,24,1030,36,13,true,teal);
   label(slide, String(i+1).padStart(2,"0"),1160,24,80,36,13,true,teal);
   label(slide,override||t.title,50,73,1180,110,cover?32:28,true,navy);
   const file=t.key==="demo"?"demo/overview-1366.png":t.key==="wire"?"docs/wireframe.png":"docs/figures/"+t.key.padStart(2,"0")+".png";
   const wide = !cover && [4,7,11,16,26,28,29].includes(num);
   if(wide){
     picture(slide,file,t.title,52,175,1176,365);
     label(slide,stat,52,545,300,82,21,true,teal);
     label(slide,detail,365,545,840,82,17,false,navy);
   } else {
   picture(slide,file,t.title,50,190,805,425);
   label(slide,stat,886,204,357,107,stat.length>13?22:28,true,teal);
   label(slide,detail,886,317,346,275,18,false,navy);
   }
   label(slide,"Năng lượng và CO₂     /     OWID CO₂, OWID Energy và World Bank     •     Bản lưu 14/12/2026",50,645,1180,40,12,false,"#44596B");
   slide.speakerNotes.text=[detail,...t.notes].join("\n\n");
   const png=await pres.export({slide,format:"png",scale:1});
   fs.writeFileSync(dir+"/"+String(i+1).padStart(2,"0")+".png",Buffer.from(await png.arrayBuffer()));
 }
 const file=await PresentationFile.exportPptx(pres);
 await file.save("slides/"+kind+".pptx");
}
(async()=>{await build("midterm",midterm);await build("final",final)})().catch(e=>{console.error(e);process.exitCode=1});
