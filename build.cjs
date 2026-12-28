// Offline documentation build and command routing smoke test. Run with Node.js.
const fs=require('node:fs'),assert=require('node:assert/strict')
process.chdir(__dirname)
const read=p=>fs.readFileSync(p,'utf8')
const html=read('index.html'),md=read('PROJECT.md'),research=read('RESEARCH.md')
assert(html.includes('</script></html>'))
const nodes={}
const doc={querySelector:k=>nodes[k]??={style:{},children:Array.from({length:40},()=>({classList:{add(){}},scrollIntoView(){}})),scrollIntoView(){},showModal(){},close(){}},documentElement:{},addEventListener(){}}
const script=html.split('<script>')[1].split('</script>')[0]
new Function('document','location','assert','md',script+
'\nassert.equal(total,333); assert.equal(catalog.length,30);assert.equal(num(),17);for(ar of [true,false]){for(const [i,c] of catalog.entries()){pick(i);assert(phases[c.phase]);c.tools.forEach((s,j)=>{assert(md.includes(s.replace("/"," • ")));command(j);assert.equal(active,j)})} for(let i=0;i<4;i++){scene(i);assert(!/NaN|undefined/.test(svg.innerHTML));assert(svg.innerHTML.includes("<path"))}}')(doc,{search:''},assert,md)
console.log('PASS 30 tabs / 333 routes x 2 languages / 4 sample views • headless logic only')
const esc=s=>s.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;')
function inline(s){return esc(s).replace(/!\[(.*?)\]\((.*?)\)/g,'<img alt="$1" src="$2">').replace(/\[(.*?)\]\((.*?)\)/g,'<a href="$2">$1</a>').replace(/\*\*(.+?)\*\*/g,'<b>$1</b>').replace('href="RESEARCH.md"','href="#research"')}
function page(s){
let table=false,out=''
for(let line of s.split(/\r?\n/)){
if(line.startsWith('|')){
if(!table)out+='<table>'
table=true
if(!line.startsWith('|---'))out+='<tr>'+line.split('|').slice(1,-1).map(v=>'<td>'+inline(v)+'</td>').join('')+'</tr>'
continue}
if(table){out+='</table>';table=false}
let h=line.match(/^(#{1,3}) (.*)$/)
if(h)out+='<h'+h[1].length+'>'+inline(h[2])+'</h'+h[1].length+'>'
else if(line.trim())out+='<p>'+inline(line)+'</p>'
}return out}
for(const lang of ['AR','EN'])assert(fs.statSync('Preview-'+lang+'.png').size>300000)
fs.writeFileSync('Plan.html','<!doctype html><html lang="ar" dir="rtl"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>ZAYED • خطة الاستوديو</title><style>body{font:17px/1.85 Segoe UI,Tahoma;margin:0 auto;max-width:1100px;padding:20px;color:#22394a}h1,h2{background:#142433;color:white;padding:14px;border-radius:9px}h3,a,b{color:#00695f}h3{border-top:1px solid #bed9de;padding-top:12px}img{width:100%;border-radius:10px}td{padding:8px;border:1px solid #bcd1d6}table{border-collapse:collapse}tr:first-child{background:#e0f3ef}nav{position:sticky;top:0;background:white;padding:10px}h2,h3{break-after:avoid}p,tr{break-inside:avoid}#research{scroll-margin:80px}@media print{nav{display:none}h1,h2{color:black}}</style><nav><a href="index.html">فتح الواجهة</a> · <a href="#research">اختيار المحرك</a> · <a href="#" onclick="print();return false">طباعة الخطة</a></nav>'+page(md)+'<div id="research">'+page(research)+'</div></html>')
console.log('Plan.html ready')
