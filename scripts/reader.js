// The original payload stays untouched when changing vision mode.
const charts = [];
const selector = document.getElementById("vision");
function color(rgb, mode) {
    let [r,g,b] = rgb;
    if (mode === "grayscale") {
        const y = Math.round(.2126*r+.7152*g+.0722*b);
        return [y,y,y];
    }
    return [.625*r+.375*g,.70*r+.30*g,.30*g+.70*b].map(Math.round);
}
function recolor(text, mode) {
    if (mode === "normal") return text;
    return text.replace(/#[0-9a-f]{6}\b|rgba?\([\d.,\s]+\)/gi, token => {
        if (token.startsWith("#")) {
            return "#"+color(token.slice(1).match(/../g).map(v=>parseInt(v,16)),mode)
                .map(v=>v.toString(16).padStart(2,"0")).join("");
        }
        const values=token.slice(token.indexOf("(")+1,-1).split(",").map(Number);
        return (values.length===4?"rgba(":"rgb(")+color(values,mode).concat(values.slice(3)).join(",")+")";
    });
}
function show(item, mode) {
    const spec = JSON.parse(item.audit ? item.source : recolor(item.source,mode));
    // The best text color may change when a heatmap is recolored.
    if(spec.data[0]?.type==="heatmap"){
        const scale=spec.data[0].colorscale;
        for(const a of spec.layout.annotations){
            if(!a.name?.startsWith("cell-")) continue;
            const level=Number(a.name.slice(5));
            const j=Math.max(1,scale.findIndex(([stop])=>stop>=level));
            const [lo,c0]=scale[j-1], [hi,c1]=scale[j];
            const rgb=hex=>hex.slice(1).match(/../g).map(c=>parseInt(c,16)/255);
            const end=rgb(c1);
            const luminance=rgb(c0).reduce((sum,v,i)=>{
                const c=v+(end[i]-v)*(level-lo)/(hi-lo);
                return sum+[.2126,.7152,.0722][i]*(c<=.04045?c/12.92:((c+.055)/1.055)**2.4);
            },0);
            a.font.color=luminance>.179?"#000000":"#ffffff";
        }
    }
    if (spec.layout.height) item.el.style.height=spec.layout.height+"px";
    const config = {responsive:true,displaylogo:false,scrollZoom:false};
    return Plotly.react(item.el,spec.data,spec.layout,config);
}
function draw(id, audit) {
    const node=document.getElementById(id);
    const item={el:node,source:document.getElementById(id+"-data").textContent,audit};
    charts.push(item);
}

// Move existing cards between chapters and the academic reader, preserving their original order.
document.addEventListener("DOMContentLoaded",()=>{
    const byId=id=>document.getElementById(id);
    const {chapters,actions}=JSON.parse(byId("narrative").textContent);
    const guide=byId("guide"), book=byId("book"), toggle=byId("fast");
    const nav=byId("story-nav"), bookNav=byId("book-nav");
    const homes=new Map();
    const material=new Map();
    const node=(tag,content,cls)=>{
        const el=document.createElement(tag);
        if(content) el.textContent=content;
        if(cls) el.className=cls;
        return el;
    };
    const link=(text,hash,cls)=>{
        const el=node("a",text,cls);
        el.href="#"+hash;
        return el;
    };
    book.querySelectorAll("[data-figure],[data-block]").forEach(el=>{
        const mark=document.createComment("original position");
        el.before(mark);
        homes.set(el,mark);
        material.set(el.dataset.figure || el.dataset.block,el);
    });
    chapters.forEach((c,i)=>{
        const a=link("", "story-"+(i+1));
        a.append(node("b","0"+(i+1)),node("span",c.label));
        a.setAttribute("aria-label",c.label);
        nav.append(a);
    });
    let step=0, revision=0, savedHash="part-0", savedScroll=null;
    function build(){
        const c=chapters[step];
        guide.append(node("div","VIỆT NAM   /   2010–2024     •     HỒI 0"+(step+1)+" / 05","eyebrow"),
                     node("h1",c.title),node("p",c.lead,"lead"));
        if(step===0) guide.append(material.get("opening"));
        if(step===2) guide.append(material.get("split"));
        if(step===4){
            const list=node("ol",null,"actions");
            actions.forEach(text=>list.append(node("li",text)));
            guide.append(material.get("closing"),list);
        }
        for(const name of c.figures){
            guide.append(material.get(name));
            if(name==="coal") guide.append(node("p",c.note,"limit"));
        }
        guide.append(node("p",c.takeaway,"takeaway"));
        if(step===1) guide.append(node("p",c.note,"limit"));
        if(c.question) guide.append(node("p",c.question,"bridge"));
        const footer=node("footer");
        if(step) footer.append(link("← Quay lại","story-"+step));
        footer.append(link("Xem bằng chứng",c.target));
        if(step<4) footer.append(link("Tiếp theo →","story-"+(step+2),"next"));
        else footer.append(link("Xem lại câu chuyện","story-1"),link("Khám phá dữ liệu →","contents","next"));
        guide.append(footer,node("small","Nguồn · Our World in Data, CO₂ và Energy · Bản lưu 14/12/2026"));
    }
    function active(){
        if(book.hidden) return;
        const section=[...book.querySelectorAll("h2[id]")].filter(h=>h.getBoundingClientRect().top<170).at(-1);
        for(const a of bookNav.children){
            if(a.hash==="#"+(section?.id || "part-0")) a.setAttribute("aria-current","location");
            else a.removeAttribute("aria-current");
        }
    }
    async function refresh(){
        const id=++revision;
        window.readerReady=false;
        for(const item of charts){
            if(id!==revision) return;
            if(!item.el.getClientRects().length) continue;
            if(item.mode!==selector.value){
                item.mode=selector.value;
                await show(item,selector.value);
            }else if(item.width!==item.el.clientWidth){
                await Plotly.relayout(item.el,{autosize:true});
            }
            item.width=item.el.clientWidth;
        }
        if(id===revision) window.readerReady=true;
    }
    async function route(){
        const hash=location.hash.slice(1);
        const match=/^story-([1-5])$/.exec(hash);
        const story=!!match || !hash || !book.contains(byId(hash));
        if(match) step=Number(match[1])-1;
        for(const [el,mark] of homes) if(guide.contains(el)) mark.after(el);
        guide.replaceChildren();
        nav.hidden=guide.hidden=!story;
        bookNav.hidden=book.hidden=story;
        toggle.textContent=story?"Phân tích chuyên sâu":"Câu chuyện 5 phút";
        toggle.setAttribute("aria-pressed",String(story));
        if(story){
            build();
            [...nav.children].forEach((a,i)=>i===step?a.setAttribute("aria-current","step"):a.removeAttribute("aria-current"));
        }
        const target=story?guide.querySelector("h1"):byId(hash);
        target.tabIndex=-1;
        if (revision) target.focus({preventScroll:true});
        if(story) window.scrollTo(0,0);
        if(!story) {
            // The first two figures return from a wide stage to the two-column notebook.
            for(const item of charts.slice(0,2)) item.width=0;
        }
        const done=refresh();
        const routeId=revision;
        await done;
        if(routeId!==revision) return;
        if(!story){
            if(savedScroll!==null && hash===savedHash) window.scrollTo(0,savedScroll);
            else target.scrollIntoView();
            savedScroll=null;
        }
        active();
    }
    selector.addEventListener("change",async()=>{
        document.body.dataset.vision=selector.value;
        selector.disabled=true;
        try{
            await refresh();
            byId("status").textContent="Đã đổi chế độ màu";
        }finally{
            selector.disabled=false;
            selector.focus({preventScroll:true});
        }
    });
    guide.addEventListener("click",event=>{
        const a=event.target.closest("a");
        if(a && !a.hash.startsWith("#story-")) savedScroll=null;
    });
    toggle.onclick=()=>{
        if(book.hidden) location.hash=savedHash;
        else{
            savedHash=location.hash.slice(1);
            savedScroll=window.scrollY;
            location.hash="story-"+(step+1);
        }
    };
    addEventListener("hashchange",route);
    addEventListener("scroll",active,{passive:true});
    route();
});
