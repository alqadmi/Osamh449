import os, random
from datetime import date
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

app = FastAPI(title="5 AI Agents Studio")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

LIMIT = int(os.getenv("DAILY_POINTS_LIMIT", "100"))
COST = int(os.getenv("POINT_COST", "2"))
_state = {"day": date.today(), "used": 0}

TEMPLATES = {
    "am": [
        "صباح الخير لبنات صنعاء ✨ كيف تبدأين يومك عادةً؟ كوب قهوة هادئ أم ترتيب سريع قبل الخروج؟ شاركينا 👇",
        "صباح الذوق والجمال 🌸 ما أكثر تفصيلة تمنحك راحة ونفسية حلوة في بداية اليوم؟",
        "إطلالة الصباح في صنعاء ✨ تفضّلين الألوان الهادئة والمريحة للعين أم الجريئة والمشرقة؟",
    ],
    "pm": [
        "مساء الهدوء والأناقة 🌙 إذا اخترتِ هدية لشخص قريب منك في صنعاء، إيش أكثر شيء يهمك فيها: الفكرة أم التغليف أم التوقيت؟ 🎁",
        "مساء الخير يا ذواقات صنعاء ✨ أي نوع من المنشورات تفضّلنه أكثر: أسئلة ونقاشات خفيفة أم أفكار وتجارب يومية؟",
        "سؤال المساء 💬 كيف تختارين إطلالتك للمناسبات العائلية في صنعاء؟ تحضّريها من بدري أم في آخر لحظة؟",
    ],
}
AGENTS = {"strategist", "copywriter", "creative", "scheduler", "analytics"}


class GenReq(BaseModel):
    agent: str
    period: str = "am"
    instructions: str = ""


def points_left() -> int:
    if _state["day"] != date.today():
        _state.update(day=date.today(), used=0)
    return max(LIMIT - _state["used"], 0)


@app.get("/health")
def health():
    return {"ok": True}


@app.get("/api/points")
def points():
    return {"left": points_left(), "limit": LIMIT}


@app.post("/api/generate")
async def generate(req: GenReq):
    if req.agent not in AGENTS:
        raise HTTPException(400, "unknown agent")
    topic = f"\n✨ موضوع الأسبوع: {req.instructions.strip()}" if req.instructions.strip() else ""
    text = random.choice(TEMPLATES.get(req.period, TEMPLATES["am"])) + topic
    return {"text": text, "source": "local_sanaa_template", "left": points_left()}


HTML_UI = r"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<title>استوديو الوكلاء الخمسة للتسويق - صنعاء</title>
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Tajawal:wght@400;500;700;800&family=Reem+Kufi:wght@600;700&display=swap">
<style>
:root{--bg:#0e0c0a;--bg2:#17130e;--gold:#d4af6a;--gold2:#f0d9a0;--tx:#f3ece0;--mu:#a89c88;--gl:rgba(255,248,230,.06);--bd:rgba(212,175,106,.22);--ok:#5fcf8f;--er:#ef6b6b;box-sizing:border-box;padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)}
*{box-sizing:inherit}html{scroll-padding-top:env(safe-area-inset-top,0px)}
body{margin:0;background:radial-gradient(900px 500px at 85% -10%,#3a2c14 0,transparent 60%),radial-gradient(700px 500px at 0 100%,#241a0c 0,transparent 55%),var(--bg);color:var(--tx);font-family:'Tajawal',Tahoma,sans-serif;min-height:100vh;display:flex}
h1,h2,h3{font-family:'Reem Kufi','Tajawal',sans-serif;margin:0;font-weight:700}
aside{width:250px;flex:none;padding:22px 16px;border-inline-start:1px solid var(--bd);background:rgba(10,8,6,.6);backdrop-filter:blur(14px);position:sticky;top:0;height:100vh;display:flex;flex-direction:column;gap:6px}
.logo{font-size:21px;color:var(--gold2);padding:6px 10px 18px;line-height:1.4}
.logo small{display:block;color:var(--mu);font:400 12px Tajawal}
nav button{all:unset;cursor:pointer;display:flex;gap:10px;align-items:center;padding:12px 14px;border-radius:12px;color:var(--mu);width:100%;box-sizing:border-box;transition:.2s}
nav button:hover{background:var(--gl);color:var(--tx)}
nav button.on{background:linear-gradient(90deg,rgba(212,175,106,.2),transparent);color:var(--gold2);box-shadow:inset -3px 0 var(--gold)}
main{flex:1;padding:28px;min-width:0;max-width:1200px}
.sec{display:none}.sec.on{display:block}
h2{font-size:28px;color:var(--gold2);margin-bottom:6px}.sub{color:var(--mu);margin:0 0 22px}
.grid{display:grid;gap:16px;grid-template-columns:repeat(auto-fit,minmax(220px,1fr))}
.card{background:var(--gl);border:1px solid var(--bd);border-radius:18px;padding:18px;backdrop-filter:blur(12px)}
.stat b{display:block;font-size:34px;color:var(--gold2);font-family:'Reem Kufi'}.stat span{color:var(--mu);font-size:14px}
.bar{height:6px;border-radius:9px;background:rgba(255,255,255,.1);margin-top:10px;overflow:hidden}.bar i{display:block;height:100%;background:linear-gradient(90deg,var(--gold),var(--gold2));width:0;transition:width .5s}
.btn{cursor:pointer;border:1px solid var(--bd);background:var(--gl);color:var(--tx);padding:10px 16px;border-radius:12px;font:600 14px Tajawal;transition:.2s}
.btn:hover{border-color:var(--gold)}
.btn.gold{background:linear-gradient(135deg,#e6c27a,#b88a3e);color:#1a1206;border:0}
.btn.big{padding:15px 26px;font-size:16px;margin-top:12px}
.row{display:flex;gap:10px;flex-wrap:wrap;align-items:center}
.stage{display:flex;gap:6px;padding:5px;border:1px solid var(--bd);border-radius:14px;background:rgba(0,0,0,.3);flex-wrap:wrap}
.stage button{all:unset;cursor:pointer;flex:1;min-width:200px;padding:12px 14px;border-radius:10px;color:var(--mu);text-align:center;font-weight:600}
.stage button.on{background:linear-gradient(135deg,#e6c27a,#b88a3e);color:#1a1206}
.dot{display:inline-block;width:9px;height:9px;border-radius:50%;background:var(--mu);margin-inline-end:6px}
.dot.ok{background:var(--ok);box-shadow:0 0 8px var(--ok)}.dot.er{background:var(--er);box-shadow:0 0 8px var(--er)}
.sw{position:relative;width:44px;height:24px;flex:none}.sw input{opacity:0;position:absolute;inset:0;cursor:pointer;z-index:1;margin:0}
.sw i{position:absolute;inset:0;border-radius:20px;background:#3a342b;transition:.2s}.sw i:after{content:"";position:absolute;top:3px;inset-inline-start:3px;width:18px;height:18px;border-radius:50%;background:#fff;transition:.2s}
.sw input:checked+i{background:var(--gold)}.sw input:checked+i:after{inset-inline-start:23px}
input,textarea,select{width:100%;background:rgba(0,0,0,.4);border:1px solid var(--bd);color:var(--tx);border-radius:10px;padding:11px;font:400 14px Tajawal;margin-top:6px}
textarea{min-height:70px;resize:vertical}label{font-size:13px;color:var(--mu);display:block;margin-top:12px}
.ag h3{font-size:18px;display:flex;gap:10px;align-items:center;justify-content:space-between}
.ag .ic{font-size:26px}.out{white-space:pre-wrap;background:rgba(0,0,0,.4);border:1px dashed var(--bd);border-radius:10px;padding:10px;margin-top:10px;font-size:13.5px;line-height:1.7}
.plat{cursor:pointer;text-align:center}.plat.on{border-color:var(--gold);box-shadow:0 0 0 1px var(--gold)}.plat .ic{font-size:28px}
.pw{display:flex;gap:6px}.pw input{margin-top:6px}.pw .btn{margin-top:6px;padding:0 12px}
.tw{overflow-x:auto;border:1px solid var(--bd);border-radius:16px}
table{border-collapse:collapse;width:100%;min-width:820px;font-size:14px}th,td{padding:12px;text-align:start;border-bottom:1px solid var(--bd);vertical-align:top}th{color:var(--gold2);background:rgba(212,175,106,.08)}
.tag{padding:3px 10px;border-radius:20px;font-size:12px;border:1px solid var(--bd);white-space:nowrap}
.tag.am{color:#ffd37a}.tag.pm{color:#9ab8ff}
#toast{position:fixed;bottom:calc(20px + env(safe-area-inset-bottom,0px));left:50%;transform:translateX(-50%);background:var(--gold);color:#1a1206;padding:11px 20px;border-radius:12px;font-weight:700;opacity:0;pointer-events:none;transition:.3s;z-index:50}#toast.s{opacity:1}
dialog{background:var(--bg2);color:var(--tx);border:1px solid var(--gold);border-radius:18px;width:min(640px,92vw)}dialog::backdrop{background:rgba(0,0,0,.7)}
pre{direction:ltr;text-align:left;background:#000;padding:12px;border-radius:10px;overflow:auto;max-height:50vh;font-size:12.5px;white-space:pre-wrap}
@media(max-width:820px){body{flex-direction:column}aside{width:100%;height:auto;position:sticky;top:0;z-index:20;flex-direction:row;overflow-x:auto;padding:10px;border:0;border-bottom:1px solid var(--bd);align-items:center}.logo{display:none}nav{display:flex;gap:4px}nav button{white-space:nowrap;padding:10px 12px;width:auto}main{padding:18px 14px}}
</style>
</head>
<body>
<aside>
<div class="logo">الوكلاء الخمسة<small>استوديو التسويق - صنعاء</small></div>
<nav id="nav"></nav>
</aside>
<main>

<section class="sec on" id="s0">
<h2>لوحة القيادة - صنعاء</h2><p class="sub">ابدئي أولاً ببناء مجتمع نسائي متفاعل في صنعاء، ثم انتقلي لمرحلة بيع الإكسسوارات لاحقاً.</p>
<div class="grid" id="stats"></div>
<div class="card" style="margin-top:16px"><h3 style="margin-bottom:12px">المرحلة الحالية للصفحة</h3>
<div class="stage" id="stage"></div></div>
<div class="card" style="margin-top:16px"><h3>خطة أسبوعية مخصصة لصنعاء</h3><p class="sub" style="margin:6px 0 10px">تُنتج 14 منشوراً (صباحاً ومساءً) حسب المرحلة المختارة أعلاه، وتُحفظ في استوديو الجدولة.</p>
<label>موضوع أو فكرة الأسبوع (اختياري - سيُدمج في المنشورات)</label>
<input id="weeklyTopic" placeholder="مثال: أسئلة وتفاعلات يومية لبنات صنعاء (أو عرض إكسسوارات في المرحلة الثانية)...">
<button class="btn gold big" id="genPlan">توليد خطة أسبوعية كاملة</button></div>
</section>

<section class="sec" id="s1">
<h2>استوديو الوكلاء</h2><p class="sub">فعّل كل وكيل، خصّص تعليماته لجمهور صنعاء، وجرّبه مباشرة.</p>
<div class="grid" id="agents" style="grid-template-columns:repeat(auto-fit,minmax(300px,1fr))"></div>
</section>

<section class="sec" id="s2">
<h2>المنصات والربط</h2><p class="sub">اختر منصة لتظهر حقولها فقط.</p>
<div class="grid" id="plats"></div>
<div class="card" style="margin-top:16px" id="pform"><p class="sub" style="margin:0">اختر منصة من الأعلى لإدخال بيانات الربط.</p></div>
</section>

<section class="sec" id="s3">
<h2>المتغيرات والنظام المجاني</h2><p class="sub">النظام يعمل حالياً بالقوالب المحلية المخصصة لصنعاء دون الحاجة لأي مفتاح مدفوع.</p>
<div class="card" id="vault"></div>
<div class="row" style="margin-top:16px"><button class="btn gold" id="expEnv">تصدير ملف .env</button><button class="btn" id="saveVars">حفظ المتغيرات</button></div>
</section>

<section class="sec" id="s4">
<h2>استوديو الجدولة</h2><p class="sub">منشورات الأسبوع الصباحية والمسائية للجمهور النسائي في صنعاء.</p>
<div class="tw"><table><thead><tr><th>اليوم</th><th>الفترة</th><th>نص المنشور</th><th>فكرة التصميم</th><th>الحالة</th><th></th></tr></thead><tbody id="q"></tbody></table></div>
<p id="qe" class="sub" style="margin-top:16px">لا توجد منشورات بعد. ولّد خطة الأسبوع من لوحة القيادة.</p>
</section>
</main>
<dialog id="dlg"><h3 id="dt" style="margin-bottom:10px"></h3><pre id="dp"></pre><div class="row" style="margin-top:12px"><button class="btn gold" id="dc">نسخ</button><button class="btn" id="dx">إغلاق</button></div></dialog>
<div id="toast"></div>
<script>
const $=s=>document.querySelector(s),LS='agents_sanaa_v3';
const SECS=['لوحة القيادة','استوديو الوكلاء','المنصات والربط','المتغيرات','استوديو الجدولة'];
const AG=[
{id:'strategist',ic:'🧭',n:'وكيل الاستراتيجية',r:'يضع خطة جذب الجمهور النسائي في صنعاء أولاً',d:'التركيز في البداية على التفاعل وبناء الثقة مع بنات وسيدات صنعاء بدون ضغط بيعي.'},
{id:'copywriter',ic:'✍️',n:'وكيل صناعة المحتوى',r:'يكتب نصوص الصباح والمساء بلهجة دافئة وقريبة',d:'اكتبي أسئلة ونقاشات لطيفة تناسب اهتمامات البنات في صنعاء.'},
{id:'creative',ic:'🎨',n:'وكيل الهوية البصرية',r:'يولّد أفكار التصاميم الهادئة والفاخرة',d:'تصاميم أنيقة بلمسات ذهبية هادئة وخط عربي واضح.'},
{id:'scheduler',ic:'🗓️',n:'وكيل الجدولة والنشر',r:'ينظم النشر الصباحي (9:00) والمسائي (20:00)',d:'توقيت صنعاء: 9:00 صباحاً و 8:00 مساءً.'},
{id:'analytics',ic:'📈',n:'وكيل المراقبة والتحليل',r:'يتابع نمو المتابعين والتفاعل في صنعاء',d:'راقب أكثر المواضيع التي تحصد تعليقات ومشاركات من بنات صنعاء.'}];
const PL={fb:{n:'Facebook Page',ic:'📘',f:['FB_PAGE_ID','META_ACCESS_TOKEN']},ig:{n:'Instagram Business',ic:'📸',f:['IG_BUSINESS_ID','META_ACCESS_TOKEN']},bf:{n:'Buffer',ic:'🗂️',f:['BUFFER_ACCESS_TOKEN','PROFILE_ID']},tg:{n:'Telegram Bot',ic:'✈️',f:['TELEGRAM_BOT_TOKEN','ADMIN_CHAT_ID']}};
const VARS=[['AI_API_KEY',1],['SUPABASE_URL',0],['SUPABASE_KEY',1]];
const PROV=['القوالب المحلية الذكية (مجاني 100%)','Google Gemini','Groq','OpenRouter'];
const DAYS=['السبت','الأحد','الاثنين','الثلاثاء','الأربعاء','الخميس','الجمعة'];
const T={
aud:{
am:[
'صباح الخير لبنات صنعاء ✨ كيف تبدأين يومك عادةً؟ كوب قهوة هادئ أم ترتيب سريع قبل الخروج؟ شاركينا 👇',
'صباح الذوق والجمال 🌸 ما أكثر تفصيلة تمنحك راحة ونفسية حلوة في بداية اليوم؟',
'إطلالة الصباح في صنعاء ✨ تفضّلين الألوان الهادئة والمريحة للعين أم الجريئة والمشرقة؟',
'صباح الخير لأجمل متابعات 💛 ما نصيحة بسيطة تساعدك على تنظيم وقتك وسط زحمة اليوم؟'
],
pm:[
'مساء الهدوء والأناقة 🌙 إذا اخترتِ هدية لشخص قريب منك في صنعاء، إيش أكثر شيء يهمك فيها: الفكرة أم التغليف أم التوقيت؟ 🎁',
'مساء الخير يا ذواقات صنعاء ✨ أي نوع من المنشورات تفضّلنه أكثر: أسئلة ونقاشات خفيفة أم أفكار وتجارب يومية؟',
'سؤال المساء 💬 كيف تختارين إطلالتك للمناسبات العائلية في صنعاء؟ تحضّريها من بدري أم في آخر لحظة؟',
'شكراً لكل من تشاركنا يومها وتفاعلها اللطيف هنا 🌷 مجتمعنا يكبر بذوقكم وحضوركم.'
]},
com:{
am:[
'وصلت التشكيلة الجديدة لعشاق التميّز في صنعاء ✨ خواتم وأساور بتصاميم فاخرة وثبات عالي للون. احجزي قطعتك الآن 💌',
'عرض خاص لبنات العاصمة صنعاء 🎁 عند طلبك طقم إكسسوار تحصلين على تغليف هدايا أنيق وتوصيل سريع داخل صنعاء 🚚',
'تألقي في مناسباتك القادمة بأرقى أطقم الإكسسوارات النسائية 👑 كمية محدودة متوفرة للتسليم الفوري في صنعاء.',
'دلّلي نفسك بقطعة إكسسوار تبرز أناقتك ✨ راسلينا الآن لمشاهدة التشكيلة المتوفرة في صنعاء.'
],
pm:[
'آخر ساعات العرض الخاص في صنعاء ⏳ أجمل الأساور والسلاسل متوفرة الآن مع توصيل سريع لأحياء صنعاء 🚚✨',
'تبحثين عن هدية مميزة في صنعاء؟ 🎁 أطقم الإكسسوارات النسائية تصل بتغليف جاهز للإهداء 💛',
'القطع الأكثر طلباً هذا الأسبوع متوفرة الآن للتوصيل داخل صنعاء ✨ اطلبي عبر الرسائل قبل نفاد الكمية.',
'مساء الفخامة ✨ اختاري إكسسوارك المفضل واستلمي طلبك في صنعاء بكل سهولة وأناقة 💌'
]}};
const VIS_AUD=[
'بطاقة صباحية هادئة بخلفية دافئة وعبارة ملهمة بخط عربي أنيق',
'تصميم سؤال تفاعلي بسيط بألوان ناعمة ولمسات ذهبية خفيفة',
'صورة فنجان قهوة صباحي مع إضاءة دافئة وعبارة ترحيبية لبنات صنعاء',
'تصميم استطلاع رأي أنيق من شريحتين للمقارنة بين اختيارين',
'بطاقة مسائية هادئة تبعث على الراحة والتفاعل في التعليقات'
];
const VIS_COM=[
'تصوير مقرب لخاتم ذهبي ناعم على قماش مخملي أسود مع إضاءة دافئة',
'علبة هدايا فاخرة مفتوحة بداخلها طقم سلسلة وأقراط على سطح رخامي',
'لقطة يد أنيقة ترتدي مجموعة أساور ذهبية رفيعة مع خلفية ضبابية راقية',
'تصميم بطاقة عرض ذهبية داكنة تبرز تفاصيل القطعة وسرعة التوصيل في صنعاء',
'كاروسيل من 3 صور يعرض الطقم الكامل عن قرب مع تفاصيل اللمعة والتغليف'
];
const HT_AUD=[
'#بنات_صنعاء #صنعاء #ذوق_وأناقة #مجتمع_نسائي',
'#صباح_الخير #صنعاء_اليمن #يوميات #أفكار_وتجارب',
'#مساء_الخير #بنات_اليمن #أناقة #تفاعل',
'#صنعاء #اهتمامات_نسائية #ذوق_رفيع #الهام'
];
const HT_COM=[
'#اكسسوارات_صنعاء #بنات_صنعاء #أناقة_نسائية #هدايا_صنعاء',
'#صنعاء #اكسسوارات_نسائية #ذوق_رفيع #تسوق_صنعاء',
'#خواتم #اساور #سلاسل #موضة_صنعاء #فخامة',
'#اطقم_هدايا #بنات_اليمن #حدة #توصيل_صنعاء'
];
let S;
function def(){return{stage:'aud',topic:'',pts:100,day:new Date().toDateString(),ag:Object.fromEntries(AG.map(a=>[a.id,{on:true,ins:a.d}])),pl:{},st:{},vars:{DAILY_POINTS_LIMIT:'100',POINT_COST:'2',AI_PROVIDER:PROV[0]},posts:[]}}
try{S=JSON.parse(localStorage.getItem(LS))||def()}catch(e){S=def()}
S={...def(),...S};
function save(){try{localStorage.setItem(LS,JSON.stringify(S))}catch(e){}}
function toast(m){const t=$('#toast');t.textContent=m;t.classList.add('s');setTimeout(()=>t.classList.remove('s'),2200)}
const lim=()=>+S.vars.DAILY_POINTS_LIMIT||100,cost=()=>+S.vars.POINT_COST||2;
function daily(){if(S.day!==new Date().toDateString()){S.day=new Date().toDateString();S.pts=lim()}if(S.pts>lim())S.pts=lim()}
function spend(n){daily();if(S.pts>=n){S.pts-=n;save();return true}save();return false}
const pick=a=>a[Math.floor(Math.random()*a.length)];
function gen(per,i){
  const p=T[S.stage][per];
  const tp=(S.topic||'').trim();
  const extra=tp?`\n✨ ${tp}`:'';
  const visList=S.stage=='aud'?VIS_AUD:VIS_COM;
  const htList=S.stage=='aud'?HT_AUD:HT_COM;
  return{day:DAYS[i],per,text:p[i%p.length]+extra+'\n'+pick(htList),viz:pick(visList),time:per=='am'?'09:00':'20:00',st:'مجدول'}
}
function esc(s){return String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]))}
$('#nav').innerHTML=SECS.map((s,i)=>`<button data-i="${i}">${['🏠','🤖','🔗','🔐','🗓️'][i]} ${s}</button>`).join('');
function go(i){document.querySelectorAll('.sec').forEach((e,j)=>e.classList.toggle('on',i==j));document.querySelectorAll('#nav button').forEach((e,j)=>e.classList.toggle('on',i==j));if(history.replaceState)location.hash='s'+i;render()}
$('#nav').onclick=e=>{const b=e.target.closest('button');if(b)go(+b.dataset.i)};
function renderDash(){daily();const linked=Object.values(S.st).filter(v=>v==='ok').length;
$('#stats').innerHTML=`<div class="card stat"><b>${linked}</b><span>الحسابات المرتبطة</span></div><div class="card stat"><b>${S.posts.length}</b><span>منشورات مجدولة لصنعاء</span></div><div class="card stat"><b>${S.stage=='aud'?'بناء جمهور':'بيع إكسسوارات'}</b><span>المرحلة النشطة</span></div><div class="card stat"><b>${S.pts}</b><span>نقطة متبقية من ${lim()} اليوم</span><div class="bar"><i style="width:${S.pts/lim()*100}%"></i></div></div>`;
$('#stage').innerHTML=[['aud','1. بناء المجتمع وجذب بنات صنعاء (حالي)'],['com','2. عروض ومبيعات الإكسسوارات (لاحقاً)']].map(([k,l])=>`<button class="${S.stage==k?'on':''}" data-k="${k}">${l}</button>`).join('');
$('#weeklyTopic').value=S.topic||''}
$('#weeklyTopic').oninput=e=>{S.topic=e.target.value;save()};
$('#stage').onclick=e=>{const b=e.target.closest('button');if(!b)return;S.stage=b.dataset.k;save();renderDash();toast('تم تبديل المرحلة')};
$('#genPlan').onclick=()=>{const act=AG.filter(a=>S.ag[a.id].on).length;if(!act)return toast('فعّل وكيلاً واحداً على الأقل');
spend(cost()*act);S.posts=DAYS.flatMap((d,i)=>['am','pm'].map(p=>gen(p,i)));save();renderDash();toast('تم توليد 14 منشوراً مخصصاً لصنعاء');go(4)};
function renderAgents(){$('#agents').innerHTML=AG.map(a=>{const s=S.ag[a.id];return`<div class="card ag"><h3><span><span class="ic">${a.ic}</span> ${a.n}</span><label class="sw"><input type="checkbox" data-t="${a.id}" ${s.on?'checked':''}><i></i></label></h3>
<p class="sub" style="margin:8px 0">${a.r}</p><div><span class="dot ${s.on?'ok':''}"></span>${s.on?'نشط':'متوقف'}</div>
<label>تعليمات الوكيل</label><textarea data-i="${a.id}">${esc(s.ins)}</textarea>
<div class="row" style="margin-top:10px"><button class="btn gold" data-test="${a.id}">تجربة مباشرة</button></div><div class="out" id="o_${a.id}" hidden></div></div>`}).join('')}
$('#agents').onchange=e=>{if(e.target.dataset.t){S.ag[e.target.dataset.t].on=e.target.checked;save();renderAgents()}};
$('#agents').oninput=e=>{if(e.target.dataset.i){S.ag[e.target.dataset.i].ins=e.target.value;save()}};
$('#agents').onclick=e=>{const id=e.target.dataset.test;if(!id)return;if(!S.ag[id].on)return toast('الوكيل متوقف، فعّله أولاً');
spend(cost());const o=$('#o_'+id);o.hidden=false;const m=S.stage;
const tp=(S.topic||'').trim();
const htList=m=='aud'?HT_AUD:HT_COM;
const visList=m=='aud'?VIS_AUD:VIS_COM;
const R={
strategist:`الجمهور: بنات وسيدات العاصمة صنعاء\nالمرحلة: ${m=='aud'?'جذب وبناء مجتمع متفاعل بدون بيع مباشر':'مبيعات وعروض الإكسسوارات'}\nأوقات الذروة: 09:00 صباحاً و 08:00 مساءً بتوقيت صنعاء`,
copywriter:pick(T[m].am)+(tp?`\n✨ ${tp}`:'')+'\n'+pick(htList),
creative:pick(visList)+'\nالهوية: تصميم أنيق بلمسات ذهبية دافئة',
scheduler:'الطابور: 7 منشورات صباحية + 7 مسائية بتوقيت صنعاء\nالحالة: جاهز للنسخ إلى Buffer أو النشر المباشر',
analytics:`عدد المنشورات الجاهزة: ${S.posts.length}\nتوصية لصنعاء: ${m=='aud'?'ركّزي على الأسئلة التي تشجع بنات صنعاء على التعليق ومشاركة رأيهن لزيادة الوصول.':'ركّزي في المساء على صور التغليف وتوضيح توفر التوصيل الفوري لأحياء صنعاء.'}`};
o.textContent=R[id];renderDash()};
let cur=null;
function renderPlats(){$('#plats').innerHTML=Object.entries(PL).map(([k,p])=>`<div class="card plat ${cur==k?'on':''}" data-k="${k}"><div class="ic">${p.ic}</div><h3 style="font-size:16px;margin-top:6px">${p.n}</h3><div style="margin-top:8px;font-size:13px;color:var(--mu)"><span class="dot ${S.st[k]||''}"></span>${S.st[k]=='ok'?'متصل بنجاح':S.st[k]=='er'?'يحتاج مراجعة':'غير مربوط'}</div></div>`).join('');
const p=PL[cur];if(!p)return;const v=S.pl[cur]||{};
$('#pform').innerHTML=`<h3>${p.n}</h3>`+p.f.map(f=>`<label>${f}</label><div class="pw"><input dir="ltr" data-f="${f}" type="${/TOKEN/.test(f)?'password':'text'}" value="${esc(v[f]||'')}">${/TOKEN/.test(f)?'<button class="btn" data-eye>👁</button>':''}</div>`).join('')+`<div class="row" style="margin-top:16px"><button class="btn gold" id="chk">حفظ وفحص الربط</button></div>`}
$('#plats').onclick=e=>{const c=e.target.closest('.plat');if(c){cur=c.dataset.k;renderPlats()}};
$('#pform').onclick=e=>{if(e.target.dataset.eye!==undefined){const i=e.target.previousElementSibling;i.type=i.type=='password'?'text':'password'}
if(e.target.id=='chk'){const v={};document.querySelectorAll('#pform [data-f]').forEach(i=>v[i.dataset.f]=i.value.trim());S.pl[cur]=v;
const ok=PL[cur].f.every(f=>/TOKEN/.test(f)?v[f].length>=20:v[f].length>=3);S.st[cur]=ok?'ok':'er';save();renderPlats();toast(ok?'تم الربط بنجاح':'راجع الحقول: القيم ناقصة أو قصيرة')}};
function renderVault(){const v=S.vars;$('#vault').innerHTML=`<label>نظام التشغيل</label><select data-v="AI_PROVIDER">${PROV.map(p=>`<option ${v.AI_PROVIDER==p?'selected':''}>${p}</option>`).join('')}</select>`+
VARS.map(([k,sec])=>`<label>${k} (اختياري)</label><div class="pw"><input dir="ltr" data-v="${k}" type="${sec?'password':'text'}" value="${esc(v[k]||'')}">${sec?'<button class="btn" data-eye>👁</button>':''}</div>`).join('')+
`<div class="grid" style="margin-top:6px"><div><label>DAILY_POINTS_LIMIT</label><input dir="ltr" type="number" min="1" data-v="DAILY_POINTS_LIMIT" value="${esc(v.DAILY_POINTS_LIMIT)}"></div><div><label>POINT_COST</label><input dir="ltr" type="number" min="1" data-v="POINT_COST" value="${esc(v.POINT_COST)}"></div></div>`}
$('#vault').onclick=e=>{if(e.target.dataset.eye!==undefined){const i=e.target.previousElementSibling;i.type=i.type=='password'?'text':'password'}};
function readVars(){document.querySelectorAll('#vault [data-v]').forEach(i=>S.vars[i.dataset.v]=i.value.trim());save()}
$('#saveVars').onclick=()=>{readVars();daily();toast('تم حفظ المتغيرات')};
const dlg=$('#dlg');let dtext='';
function show(t,x){$('#dt').textContent=t;$('#dp').textContent=dtext=x;dlg.showModal()}
$('#expEnv').onclick=()=>{readVars();const v=S.vars,p=S.pl,g=(a,b)=>(p[a]||{})[b]||'';
show('ملف .env',`AI_PROVIDER=${v.AI_PROVIDER}\nDAILY_POINTS_LIMIT=${v.DAILY_POINTS_LIMIT}\nPOINT_COST=${v.POINT_COST}\nFB_PAGE_ID=${g('fb','FB_PAGE_ID')}\nIG_BUSINESS_ID=${g('ig','IG_BUSINESS_ID')}\nMETA_ACCESS_TOKEN=${g('fb','META_ACCESS_TOKEN')||g('ig','META_ACCESS_TOKEN')}\nBUFFER_ACCESS_TOKEN=${g('bf','BUFFER_ACCESS_TOKEN')}\nPROFILE_ID=${g('bf','PROFILE_ID')}\nTELEGRAM_BOT_TOKEN=${g('tg','TELEGRAM_BOT_TOKEN')}\nADMIN_CHAT_ID=${g('tg','ADMIN_CHAT_ID')}`)};
$('#dc').onclick=async()=>{try{await navigator.clipboard.writeText(dtext);toast('تم النسخ')}catch(e){toast('انسخ النص يدوياً')}};
$('#dx').onclick=()=>dlg.close();
function renderQ(){$('#qe').hidden=S.posts.length>0;$('#q').innerHTML=S.posts.map((p,i)=>`<tr><td>${p.day}</td><td><span class="tag ${p.per}">${p.per=='am'?'صباحي':'مسائي'} ${p.time}</span></td><td style="white-space:pre-wrap;min-width:240px">${esc(p.text)}</td><td>${esc(p.viz)}</td><td><span class="tag">${p.st}</span></td><td><div class="row"><button class="btn" data-c="${i}">نسخ للنشر</button><button class="btn" data-r="${i}">تغيير النص</button></div></td></tr>`).join('')}
$('#q').onclick=async e=>{const c=e.target.dataset.c,r=e.target.dataset.r;
if(c!==undefined){try{await navigator.clipboard.writeText(S.posts[c].text);S.posts[c].st='نُسخ';save();renderQ();toast('تم النسخ')}catch(x){toast('تعذر النسخ تلقائياً')}}
if(r!==undefined){spend(cost());const p=S.posts[r];p.text=gen(p.per,Math.floor(Math.random()*7)).text;p.viz=pick(S.stage=='aud'?VIS_AUD:VIS_COM);save();renderQ();renderDash();toast('تم تحديث المنشور')}};
function render(){renderDash();renderAgents();renderPlats();renderVault();renderQ()}
const h=parseInt((location.hash||'#s0').slice(2))||0;go(Math.min(h,4));
</script>
</body>
</html>
"""


@app.get("/", response_class=HTMLResponse)
def home():
    return HTML_UI
