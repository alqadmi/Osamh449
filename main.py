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
        "صباح الأناقة لبنات صنعاء ✨ أي قطعة إكسسوار ما تستغني عنها في إطلالتك اليومية؟ الخواتم الناعمة أم السلاسل الذهبية؟ شاركينا رأيك 👇",
        "صباح الذوق الرفيع 🌸 لمسة بسيطة من الإكسسوار كفيلة تغيّر أناقة يومك بالكامل. التوصيل متاح لجميع أحياء العاصمة صنعاء 🚚✨",
        "إطلالة الصباح تحتاج تفصيلة ناعمة تبرز جمالك 💛 تشكيلة جديدة وصلت اليوم للذواقات في صنعاء.",
    ],
    "pm": [
        "مساء الجمال والأناقة ✨ إذا بتختاري هدية مميزة لصديقتك أو لأختك في صنعاء، إيش أول قطعة تخطر ببالك؟ 🎁",
        "مساء الخير لأجمل متابعات في صنعاء 🌙 اطلبي طقمك المفضل الآن واستمتعي بتغليف فاخر وتوصيل سريع لباب بيتك 💌",
        "سؤال المساء: تفضّلي الإكسسوارات الذهبية الكلاسيكية أم الفضية العصرية؟ اكتبوا لنا في التعليقات 👇✨",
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
    topic = f"\n✨ تركيز الأسبوع: {req.instructions.strip()}" if req.instructions.strip() else ""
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
<div class="logo">الوكلاء الخمسة<small>إكسسوارات نسائية - صنعاء</small></div>
<nav id="nav"></nav>
</aside>
<main>

<section class="sec on" id="s0">
<h2>لوحة القيادة - صنعاء</h2><p class="sub">إدارة محتوى الإكسسوارات النسائية للجمهور في العاصمة صنعاء بنظام القوالب الذكية المجاني.</p>
<div class="grid" id="stats"></div>
<div class="card" style="margin-top:16px"><h3 style="margin-bottom:12px">المرحلة التسويقية الحالية</h3>
<div class="stage" id="stage"></div></div>
<div class="card" style="margin-top:16px"><h3>خطة أسبوعية مخصصة لصنعاء</h3><p class="sub" style="margin:6px 0 10px">تُنتج 14 منشوراً (صباحاً ومساءً) مخصصة للإكسسوارات النسائية وتُحفظ في استوديو الجدولة.</p>
<label>موضوع أو عرض الأسبوع (اختياري - سيُدمج في المنشورات)</label>
<input id="weeklyTopic" placeholder="مثال: تشكيلة خواتم وأساور جديدة مع توصيل فوري لجميع أحياء صنعاء...">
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
<h2>استوديو الجدولة</h2><p class="sub">منشورات الأسبوع الصباحية والمسائية لصفحة الإكسسوارات النسائية في صنعاء.</p>
<div class="tw"><table><thead><tr><th>اليوم</th><th>الفترة</th><th>نص المنشور</th><th>فكرة التصميم</th><th>الحالة</th><th></th></tr></thead><tbody id="q"></tbody></table></div>
<p id="qe" class="sub" style="margin-top:16px">لا توجد منشورات بعد. ولّد خطة الأسبوع من لوحة القيادة.</p>
</section>
</main>
<dialog id="dlg"><h3 id="dt" style="margin-bottom:10px"></h3><pre id="dp"></pre><div class="row" style="margin-top:12px"><button class="btn gold" id="dc">نسخ</button><button class="btn" id="dx">إغلاق</button></div></dialog>
<div id="toast"></div>
<script>
const $=s=>document.querySelector(s),LS='agents_sanaa_v2';
const SECS=['لوحة القيادة','استوديو الوكلاء','المنصات والربط','المتغيرات','استوديو الجدولة'];
const AG=[
{id:'strategist',ic:'🧭',n:'وكيل الاستراتيجية',r:'يضع خطة المحتوى وأوقات الذروة لصنعاء',d:'التركيز على بنات وسيدات العاصمة صنعاء وإبراز سرعة التوصيل داخل الأحياء.'},
{id:'copywriter',ic:'✍️',n:'وكيل صناعة المحتوى',r:'يكتب نصوص الصباح والمساء بلهجة دافئة',d:'اكتبي بأسلوب أنيق وقريب من الذوق اليمني في صنعاء مع دعوة واضحة للطلب.'},
{id:'creative',ic:'🎨',n:'وكيل الهوية البصرية',r:'يولّد أفكار تصوير الإكسسوارات الفاخرة',d:'تصوير احترافي بلمسات ذهبية على خلفية مخملية داكنة.'},
{id:'scheduler',ic:'🗓️',n:'وكيل الجدولة والنشر',r:'ينظم النشر الصباحي (9:00) والمسائي (20:00)',d:'توقيت صنعاء: 9:00 صباحاً و 8:00 مساءً.'},
{id:'analytics',ic:'📈',n:'وكيل المراقبة والتحليل',r:'يتابع تفاعل الجمهور ويقترح التحسينات',d:'راقب أكثر القطع طلباً في صنعاء (خواتم، أساور، أطقم هدايا).'}];
const PL={fb:{n:'Facebook Page',ic:'📘',f:['FB_PAGE_ID','META_ACCESS_TOKEN']},ig:{n:'Instagram Business',ic:'📸',f:['IG_BUSINESS_ID','META_ACCESS_TOKEN']},bf:{n:'Buffer',ic:'🗂️',f:['BUFFER_ACCESS_TOKEN','PROFILE_ID']},tg:{n:'Telegram Bot',ic:'✈️',f:['TELEGRAM_BOT_TOKEN','ADMIN_CHAT_ID']}};
const VARS=[['AI_API_KEY',1],['SUPABASE_URL',0],['SUPABASE_KEY',1]];
const PROV=['القوالب المحلية الذكية (مجاني 100%)','Google Gemini','Groq','OpenRouter'];
const DAYS=['السبت','الأحد','الاثنين','الثلاثاء','الأربعاء','الخميس','الجمعة'];
const T={
aud:{
am:[
'صباح الأناقة لبنات صنعاء ✨ أي قطعة إكسسوار ما تستغني عنها في إطلالتك اليومية؟ الخواتم الناعمة أم السلاسل الذهبية؟ شاركينا في التعليقات 👇',
'صباح الذوق الرفيع 🌸 لمسة بسيطة من الإكسسوار كفيلة تغيّر أناقة يومك بالكامل. التوصيل متاح لجميع أحياء العاصمة صنعاء 🚚✨',
'إطلالة الصباح تحتاج تفصيلة ناعمة تبرز جمالك 💛 كيف تنسّقي إكسسواراتك مع لبس الدوام أو الجامعة في صنعاء؟',
'صباح الخير لأجمل متابعات 🌷 الأناقة الحقيقية تكمن في التفاصيل الصغيرة الهادئة التي تعكس ذوقك الخاص.'
],
pm:[
'مساء الجمال والأناقة ✨ إذا بتختاري هدية مميزة لصديقتك أو لأختك في صنعاء، إيش أول قطعة تخطر ببالك؟ 🎁',
'مساء الخير لأجمل متابعات في صنعاء 🌙 تفضّلي الإكسسوارات الذهبية الكلاسيكية أم الفضية العصرية؟ اكتبوا لنا 👇',
'سؤال المساء لبنات صنعاء 💬 إيش أكثر لون فصوص تحبّيه في الخواتم والأساور؟ اللؤلؤي أم الزمردي أم الكريستال؟',
'شكراً لكل جميلة تفاعلت معنا اليوم 💛 ذوقكم الراقي هو سر تميّز تشكيلتنا في صنعاء.'
]},
com:{
am:[
'وصلت التشكيلة الجديدة لعشاق التميّز في صنعاء ✨ خواتم وأساور بتصاميم فاخرة وثبات عالي للون. احجزي قطعتك الآن قبل نفاد الكمية 💌',
'عرض خاص لبنات العاصمة صنعاء 🎁 عند طلبك طقمين تحصلين على تغليف هدايا فاخر مجاناً! التوصيل سريع لباب البيت 🚚',
'تألقي في مناسباتك القادمة بأرقى أطقم الإكسسوارات النسائية 👑 كمية محدودة متوفرة الآن للتسليم الفوري في صنعاء.',
'دلّلي نفسك اليوم بقطعة تزيد إطلالتك فخامة ✨ راسلينا الآن لمشاهدة الكتالوج الكامل والأسعار في صنعاء.'
],
pm:[
'آخر ساعات العرض الخاص في صنعاء ⏳ لا تفوّتي فرصة اقتناء أجمل الأساور والسلاسل بأسعار مميزة وتوصيل فوري 🚚✨',
'تبحثين عن هدية تبيض الوجه في صنعاء؟ 🎁 أطقمنا النسائية تصل بتغليف أنيق جاهز للإهداء مباشرة 💛',
'الكمية على وشك النفاد! 🔥 أكثر الخواتم طلباً هذا الأسبوع متوفرة الآن للتوصيل داخل حدة، التحرير، الصافية، وجميع أحياء صنعاء.',
'مساء الفخامة ✨ اطلبي الآن عبر الرسائل واستلمي طلبك في صنعاء بكل سهولة وأناقة 💌'
]}};
const VIS=[
'تصوير مقرب لخاتم ذهبي ناعم على قماش مخملي أسود مع إضاءة دافئة',
'علبة هدايا فاخرة مفتوحة بداخلها طقم سلسلة وأقراط على سطح رخامي',
'لقطة يد أنيقة ترتدي مجموعة أساور ذهبية رفيعة مع خلفية ضبابية راقية',
'تصميم بطاقة عرض ذهبية داكنة تبرز تفاصيل القطعة وسرعة التوصيل في صنعاء',
'كاروسيل من 3 صور يعرض الطقم الكامل عن قرب مع تفاصيل اللمعة والتغليف'
];
const HT=[
'#اكسسوارات_صنعاء #بنات_صنعاء #أناقة_نسائية #هدايا_صنعاء',
'#صنعاء #اكسسوارات_نسائية #ذوق_رفيع #تسوق_صنعاء',
'#خواتم #اساور #سلاسل #موضة_صنعاء #فخامة',
'#اطقم_هدايا #بنات_اليمن #صنعاء_القديمة #حدة #توصيل_صنعاء'
];
let S;
function def(){return{stage:'aud',topic:'',pts:100,day:new Date().toDateString(),ag:Object.fromEntries(AG.map(a=>[a.id,{on:true,ins:a.d}])),pl:{},st:{},vars:{DAILY_POINTS_LIMIT:'100',POINT_COST:'2',AI_PROVIDER:PROV[0]},posts:[]}}
try{S=JSON.parse(localStorage.getItem(LS))||def()}catch(e){S=
