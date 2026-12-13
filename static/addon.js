(() => {
  const K = 'studio_api_key';
  let key = localStorage.getItem(K) || '';
  async function api(path, body, retry = true) {
    const h = {'Content-Type': 'application/json'};
    if (key) h['X-API-Key'] = key;
    const r = await fetch(path, {method: body ? 'POST' : 'GET', headers: h, body: body ? JSON.stringify(body) : undefined});
    if (r.status === 401 && retry) {
      key = prompt('أدخل مفتاح الوصول (APP_API_KEY)') || '';
      localStorage.setItem(K, key);
      if (key) return api(path, body, false);
    }
    if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail || 'خطأ ' + r.status);
    return r.json();
  }
  const css = `#sa-b{position:fixed;bottom:calc(18px + env(safe-area-inset-bottom,0px));left:18px;z-index:9999;width:58px;height:58px;border-radius:50%;border:0;cursor:pointer;font-size:26px;background:linear-gradient(135deg,#e6c27a,#b88a3e);box-shadow:0 8px 30px rgba(0,0,0,.5)}
#sa-p{position:fixed;bottom:0;left:0;z-index:9999;width:min(420px,100vw);height:min(640px,86vh);display:none;flex-direction:column;background:#17130e;color:#f3ece0;border:1px solid rgba(212,175,106,.4);border-radius:18px 18px 0 0;font-family:Tajawal,Tahoma,sans-serif;direction:rtl;padding-bottom:env(safe-area-inset-bottom,0px)}
#sa-p.o{display:flex}#sa-p *{box-sizing:border-box}
.sa-t{display:flex;border-bottom:1px solid rgba(212,175,106,.25)}.sa-t button{flex:1;padding:12px;background:none;border:0;color:#a89c88;cursor:pointer;font:600 14px inherit}.sa-t button.on{color:#f0d9a0;box-shadow:inset 0 -2px #d4af6a}
.sa-v{flex:1;overflow:auto;padding:12px;display:none}.sa-v.on{display:block}
.sa-m{padding:9px 12px;border-radius:12px;margin:6px 0;white-space:pre-wrap;line-height:1.7;font-size:14px;max-width:92%}.sa-m.u{background:rgba(212,175,106,.18);margin-inline-start:auto}.sa-m.a{background:rgba(255,255,255,.07)}
.sa-i{display:flex;gap:6px;padding:10px;border-top:1px solid rgba(212,175,106,.25);align-items:flex-end}
.sa-i textarea{flex:1;min-height:42px;max-height:100px;background:#000;color:#f3ece0;border:1px solid rgba(212,175,106,.3);border-radius:10px;padding:9px;font:14px inherit;resize:none}
.sa-i button,.sa-g{background:rgba(255,255,255,.08);color:#f3ece0;border:1px solid rgba(212,175,106,.3);border-radius:10px;padding:9px 12px;cursor:pointer;font:600 14px inherit}.sa-i .go,.sa-g.go{background:linear-gradient(135deg,#e6c27a,#b88a3e);color:#1a1206;border:0}
.sa-v select,.sa-v input{width:100%;background:#000;color:#f3ece0;border:1px solid rgba(212,175,106,.3);border-radius:10px;padding:9px;margin:6px 0 10px;font:14px inherit}
.sa-v label{font-size:13px;color:#a89c88}.sa-row{padding:8px 0;border-bottom:1px solid rgba(255,255,255,.08);font-size:13.5px}`;
  document.head.appendChild(Object.assign(document.createElement('style'), {textContent: css}));
  const b = Object.assign(document.createElement('button'), {id: 'sa-b', textContent: '💬', title: 'تحدث مع الوكلاء'});
  const p = document.createElement('div'); p.id = 'sa-p';
  p.innerHTML = `<div class="sa-t"><button data-t="c" class="on">المحادثة</button><button data-t="p">الخطط</button><button data-t="s">الحالة</button></div>
  <div class="sa-v on" id="sa-c"><div id="sa-log"><div class="sa-m a">مرحباً! اكتب أو تكلّم: «ملخص الأسبوع»، «خطة شهر»، «أضف منتج: خاتم ذهبي 5000» مع صورة، «حوّل للمرحلة التجارية»، «أوقف النشر».</div></div></div>
  <div class="sa-v" id="sa-p2"><label>مدة الخطة</label><select id="sa-h"><option value="week">أسبوع</option><option value="month">شهر</option><option value="year">سنة</option></select>
  <label>المرحلة</label><select id="sa-s"><option value="">الحالية</option><option value="aud">بناء الجمهور</option><option value="com">المبيعات والعروض</option></select>
  <label>موضوع (اختياري)</label><input id="sa-tp"><button class="sa-g go" id="sa-gen">توليد الخطة</button><div id="sa-pr" style="margin-top:12px;font-size:13px"></div></div>
  <div class="sa-v" id="sa-st"></div>
  <div class="sa-i" id="sa-in"><button id="sa-at" title="إرفاق صورة">📎</button><button id="sa-mic" title="تحدث">🎤</button><textarea id="sa-tx" placeholder="اكتب رسالتك..."></textarea><button class="go" id="sa-sd">إرسال</button><input type="file" id="sa-f" accept="image/*" hidden></div>`;
  document.body.append(b, p);
  const $ = s => p.querySelector(s); let atts = [];
  b.onclick = () => { p.classList.toggle('o'); if (p.classList.contains('o')) status(); };
  p.querySelectorAll('.sa-t button').forEach(t => t.onclick = () => {
    p.querySelectorAll('.sa-t button').forEach(x => x.classList.toggle('on', x === t));
    ['c', 'p2', 'st'].forEach(id => $('#sa-' + id).classList.remove('on'));
    $('#sa-' + ({c: 'c', p: 'p2', s: 'st'})[t.dataset.t]).classList.add('on');
    $('#sa-in').style.display = t.dataset.t === 'c' ? 'flex' : 'none';
    if (t.dataset.t === 's') status();
  });
  const add = (t, c) => { const d = Object.assign(document.createElement('div'), {className: 'sa-m ' + c, textContent: t}); $('#sa-log').appendChild(d); $('#sa-c').scrollTop = 1e6; return d; };
  async function send() {
    const t = $('#sa-tx').value.trim(); if (!t && !atts.length) return;
    add(t + (atts.length ? ` [${atts.length} صورة]` : ''), 'u'); $('#sa-tx').value = '';
    const w = add('...', 'a');
    try { const r = await api('/api/chat', {message: t, attachments: atts}); w.textContent = r.reply; } catch (e) { w.textContent = 'تعذر التنفيذ: ' + e.message; }
    atts = [];
  }
  $('#sa-sd').onclick = send;
  $('#sa-tx').onkeydown = e => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); send(); } };
  $('#sa-at').onclick = () => $('#sa-f').click();
  $('#sa-f').onchange = e => {
    const f = e.target.files[0]; if (!f) return;
    const rd = new FileReader();
    rd.onload = async () => { try { const r = await api('/api/upload', {filename: f.name, data_base64: rd.result}); atts.push(r.url); add('تم رفع الصورة ✔ اكتب بيانات المنتج ثم أرسل.', 'a'); } catch (x) { add('فشل الرفع: ' + x.message, 'a'); } };
    rd.readAsDataURL(f); e.target.value = '';
  };
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SR) $('#sa-mic').style.display = 'none';
  else $('#sa-mic').onclick = () => { const r = new SR(); r.lang = 'ar-SA'; r.onresult = e => { $('#sa-tx').value += e.results[0][0].transcript; }; r.start(); };
  $('#sa-gen').onclick = async () => {
    $('#sa-pr').textContent = 'جاري التوليد...';
    try {
      const r = await api('/api/plan', {horizon: $('#sa-h').value, stage: $('#sa-s').value || null, topic: $('#sa-tp').value || null});
      $('#sa-pr').innerHTML = `تم إنشاء ${r.created} منشوراً.<br>` + r.plan.outline.map(o => `<div class="sa-row">${o.label}: ${o.theme}</div>`).join('');
    } catch (e) { $('#sa-pr').textContent = e.message; }
  };
  async function status() {
    try {
      const s = await api('/api/state');
      $('#sa-st').innerHTML = `<div class="sa-row">النشر التلقائي: <b>${s.settings.auto_publish ? 'يعمل' : 'متوقف'}</b> | المرحلة: ${s.settings.stage === 'com' ? 'مبيعات' : 'جمهور'}</div>
      <div class="sa-row">آخر فحص للخادم: ${s.last_tick || 'لم يبدأ'} | التخزين: ${s.store} | الذكاء الاصطناعي: ${s.ai ? 'مفعل' : 'قوالب'}</div>
      <div class="sa-row">النقاط: ${s.points.left} | المنتجات: ${s.products} | الحالات: ${Object.entries(s.counts).map(([k, v]) => k + ' ' + v).join('، ') || '-'}</div>
      <div class="sa-row"><b>المنصات</b><br>${s.platforms.map(x => `${x.emoji} ${x.label}: ${x.configured ? '✅ جاهز' : '⚪ غير مضبوط'}${x.needs_image ? ' (يتطلب صورة)' : ''}`).join('<br>')}</div>
      <div class="sa-row"><b>الإضافات</b><br>${s.plugins.map(x => (x.ok ? '✅ ' : '❌ ') + x.name + (x.error ? ' - ' + x.error : '')).join('<br>')}</div>
      <div class="sa-row"><b>القادم</b><br>${s.next.map(x => `${x.date} ${x.time} - ${x.text.slice(0, 40)}`).join('<br>') || 'لا يوجد'}</div>`;
    } catch (e) { $('#sa-st').textContent = e.message; }
  }
})();
