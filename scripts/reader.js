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
    show(item,selector.value);
}
selector.addEventListener("change",async()=>{
    const mode=selector.value;
    document.body.dataset.vision=mode;
    selector.disabled=true;
    try {
        // Yield between charts so the reader can scroll while switching palettes.
        for(const chart of charts) {
            await show(chart,mode);
            if (charts.indexOf(chart)%5===4) await new Promise(requestAnimationFrame);
        }
        document.getElementById("status").textContent="Đã cập nhật "+charts.length+" hình";
    } finally {
        selector.disabled=false;
        selector.focus({preventScroll:true});
    }
});
document.addEventListener("DOMContentLoaded",()=>{
    const cards=document.querySelector(".story-kpi")?.closest("section");
    const panels=document.querySelector(".panels");
    if(cards && panels) document.getElementById("part-0").after(cards,panels);
    const toc=document.getElementById("contents");
    document.querySelectorAll('main a[href="#contents"]').forEach(a=>{
        a.addEventListener("click",()=>{
            if(toc.hidden) document.getElementById("fast").click();
        });
    });
    const sections=[...document.querySelectorAll("h2[id]")];
    const links=[...document.querySelectorAll("nav a")];
    function active() {
        const current=sections.filter(s=>!s.hidden && s.getBoundingClientRect().top<175).at(-1)||sections[0];
        for(const link of links){
            if(link.hash==="#"+current.id)link.setAttribute("aria-current","location");
            else link.removeAttribute("aria-current");
        }
    }
    addEventListener("scroll",active,{passive:true});
    active();
    document.getElementById("fast").onclick=()=>{
        document.body.classList.toggle("quick");
        const quick=document.body.classList.contains("quick");
        document.getElementById("fast").textContent=quick?"Đọc đầy đủ":"Đọc nhanh";
        document.getElementById("fast").setAttribute("aria-pressed",String(quick));
        const stop=new Set([1,2,3,4,5,6,10,12,14]);
        let hidden=false;
        for(const node of document.querySelector("main").children) {
            if(node.matches("h2[id]")) hidden=quick && stop.has(Number(node.id.split("-")[1]));
            if(node===toc || (node.matches("h3") && /^(7\.3|9\.3)\./.test(node.textContent))) hidden=quick;
            if(node.matches("p") && node.querySelector('a[href="#contents"]') && node.children.length===1)
                node.classList.add("return-link");
            node.hidden=hidden || (quick && node.classList.contains("return-link"));
        }
        for (const link of links) link.hidden=quick && stop.has(Number(link.hash.split("-")[1]));
        if(!quick)requestAnimationFrame(()=>charts.forEach(c=>Plotly.Plots.resize(c.el)));
        window.scrollTo(0,0);
        active();
    };
});

