# 5 AI Agents Studio v2

## هيكل المشروع
- `app.py`        نقطة الدخول (لا تحتاج تعديله أبداً)
- `core/`         المحرك: الجدولة، الخطط، المحادثة، التخزين
- `plugins/`      كل منصة/وكيل/ميزة جديدة = ملف هنا (انظر `_template.py`)
- `static/index.html` واجهتك (ضع فيها HTML القديم)، و`static/addon.js` يضيف زر 💬 تلقائياً

## واجهتك القديمة
انسخ ما بين `r"""` و `"""` من `HTML_UI` في main.py القديم إلى `static/index.html`.

## النشر على Render
1. ارفع المجلد إلى GitHub، ثم Render > New > Blueprint.
2. أضف المتغيرات: APP_API_KEY و CRON_SECRET و AI_API_KEY و SUPABASE_URL و SUPABASE_KEY.
3. نفّذ supabase_schema.sql وأنشئ bucket عام باسم media (بدونهما تضيع البيانات والصور عند إعادة تشغيل Render).
4. مفاتيح المنصات: ضعها في Environment، أو أرسلها مرة واحدة إلى `POST /api/secrets` (تُحفظ في Supabase).

## النشر الليلي بدون تدخل (مهم)
Render المجاني ينام بعد ~15 دقيقة. أنشئ مهمة مجانية في cron-job.org (أو UptimeRobot) تفتح كل 5 دقائق:
`https://YOUR-APP.onrender.com/api/cron/tick?key=CRON_SECRET`
هذا يوقظ الخادم وينفّذ الجدولة. بدونه لن يُنشر شيء وأنت غائب.

## إضافة ميزة جديدة
انسخ `plugins/_template.py` إلى `plugins/اسم.py` وارفعه. تُحمَّل تلقائياً ويظهر وضعها في تبويب «الحالة».
