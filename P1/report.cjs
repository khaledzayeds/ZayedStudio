const fs=require("node:fs")
process.chdir(__dirname)
let table='',maxError=0
const fmt=n=>n.toFixed(2)
let records=['fc','ocp'].map(id=>{
 const result=JSON.parse(fs.readFileSync(id+'.json','utf8'))
 if(!result.pass) throw new Error('Incomplete '+id)
 const name=id==='fc'?'FreeCAD':'OCCT / OCP'
 const error=Math.max(...result.tests.map(t=>t.error_mm))
 maxError=Math.max(maxError,error)
 for(const n of [1,20,100]){
  const m=result[n]
  table+='<tr><td>'+name+'</td><td>'+n+'</td><td>'+fmt(m.p50)+'</td><td>'+fmt(m.p95)+'</td><td>'+m.rss_mb+'</td></tr>'
 }
 const ver=id==='fc'?result.version[0].join('.')+' • OCCT '+result.version[1]:result.version
 return '<article><h3>'+name+' '+ver+'</h3>Python '+result.python.split(' ')[0]+' • تحميل الوحدات '+fmt(result.import_seconds)+' ث<p>أقصى فرق في الأبعاد '+error.toExponential(2)+' مم</p><p>أقصى فرق في الحجم '+Math.max(...result.tests.map(t=>t.volume_error)).toExponential(2)+' مم³</p><p>'+ (result.cross?'قرأ ملف '+result.cross:'اختبار STEP الذاتي')+'</p><a href="'+id+'.json">سجل القياسات</a> · <a href="'+id+'.step">STEP</a></article>'
})
let gui=fs.existsSync('gui-test.log')&&fs.readFileSync('gui-test.log','utf8').includes('PASS cancel')
let pic=gui&&fs.existsSync('FreeCAD-preview.png')?'<img src="FreeCAD-preview.png" alt="FreeCAD">':''
const summary=fs.readFileSync('DECISION.md','utf8').split(/\r?\n/).map(p=>p.startsWith('#')?'<h2>'+p.replace(/^#+ /,'')+'</h2>':'<p>'+p+'</p>').join('')
fs.writeFileSync('Results.html',`<!doctype html><html dir="rtl" lang="ar"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Zayed Studio | P1</title><style>body{max-width:1000px;margin:30px auto;padding:0 20px;font:17px/1.8 Segoe UI,Tahoma;color:#132839}header{background:#142433;color:white;padding:24px;border-radius:14px}small{color:#59f2c3}div{display:flex;gap:12px;flex-wrap:wrap;margin:16px 0}article{flex:1;min-width:235px;background:#e4f6f2;padding:17px;border-radius:12px}h2,a{color:#007664}table,img{width:100%;border-collapse:collapse}td,th{padding:7px;text-align:center;border-bottom:1px solid #c1cdd4}th{background:#10293b;color:white}tr:nth-child(even){background:#f0f4f6}td{direction:ltr}p{margin:.5em 0}img{border-radius:12px}tr{break-inside:avoid}</style><header><small>ZAYED STUDIO • P1</small><h1>نتائج تجربة الأساس الهندسي</h1>لوح بسُمك 3 مم وعرض 60 مم وثقبين قطرهما 6 مم. تغيّر الطول من 260 إلى 320 ثم عاد إلى 260 مم.</header><div>${records.join('')}</div><h2>زمن تحديث الجسم بعد تحميل الوحدات</h2><table><tr><th>المسار</th><th>العدد</th><th>الوسيط ms</th><th>P95 ms</th><th>ذاكرة العملية MiB</th></tr>${table}</table><p>20 تحديثًا لكل حالة. P95 هو الزمن الذي لم تتجاوزه 19 قراءة من 20. الذاكرة لقطة لمجموعة العمل بعد الاختبار. العينات على جهاز Intel i5-2450M بذاكرة تقارب 12 جيجابايت. لم يدخل عرض الشاشة أو الحفظ في توقيت التعديل.</p>${summary}${pic}<p><a href="Panel.FCStd">ملف اللوح</a> · <a href="bench.py">كود القياس</a> · <a href="../Plan.html">خطة الاستوديو</a></p></html>`)
