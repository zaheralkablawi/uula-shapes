# UULA Shapes — تعليمات العمل على الأداة

**UULA Shapes** إضافة لباوربوينت ووورد: تعطيها صورة شكل هندسي، فيقرؤه الذكاء الاصطناعي، وترسمه الأداة بأشكال أوفيس قابلة للتعديل.
هدفها مثل UULA Geometry، لكنها أسرع وأريح لأن الذكاء الاصطناعي يقوم بالعمل. تُنشر على GitHub Pages:
https://zaheralkablawi.github.io/uula-shapes/ (`taskpane.html` يفتح أحدث `app.html`).

## الملفات
- `src/app.template.html` — المصدر كله (الواجهة، استدعاء الذكاء الاصطناعي، التنظيف الهندسي، المعاينة، الإدراج).
- `src/build.py` — يبني `build/` : يضيف خط UULA Sans (`src/font.css`) والأيقونة (`src/icon.svg`)، وينسخ `taskpane.html`، ويرسم `icon-*.png`.
- `src/taskpane.html` — المحمِّل (يفتح `app.html?v=<time>` دائمًا).
- `src/UULA-Shapes.xml` — ملف التنصيب المستقل (باوربوينت + وورد، زر في تبويب الصفحة الرئيسية) ← `UULA-Shapes.xml` في الجذر.
- `tests/` — `ui_test.py` (Playwright مع رد ذكاء اصطناعي وهمي وأوفيس وهمي: `mock_ppt.js`، `mock_word.js`)، `make_fig.py` يصنع `fig.png`.
- الجذر = الموقع المنشور (`app.html`، `taskpane.html`، `icon-*.png`)، منسوخ من `build/`، لا يُعدَّل يدويًا. `build/` غير محفوظ.

## البناء والنشر والاختبار
```bash
git pull --rebase                       # دائمًا قبل العمل وقبل الدفع
cd src && python3 build.py && cd ..     # يحتاج python3 (+ playwright و google-chrome للأيقونات)
python3 tests/make_fig.py; python3 tests/ui_test.py ppt; python3 tests/ui_test.py word
cp build/app.html build/taskpane.html build/UULA-Shapes.xml build/icon-*.png .
git add -A && git commit -m "…" && git pull --rebase && git push
```
- خطأ CORS لطلب `app.html?chk=` عند الفتح من `file://` متوقع في الاختبار.
- لا يوجد مفتاح ذكاء اصطناعي ولا أوفيس حقيقي في بيئة الاختبار؛ قل للمستخدم بوضوح ما جُرِّب في المحاكاة فقط.
- لفحص إدراج وورد: خذ `tests/out-word.xml`، ضع `document.xml` منه في ملف docx وحوّله بـ LibreOffice إلى PDF.

## كيف تعمل
1. الصورة: لصق (Ctrl+V) أو سحب أو ملف أو «المحددة» (`getSelectedDataAsync` بنوع Image).
2. تُصغَّر داخل حدود الرؤية (حافة 1540 بكسل، نحو 1500 مربع 28px) وتُكبَّر الصغيرة إلى 700 بكسل، ثم تُرسل مع `prompt()`.
3. الرد JSON بالقوائم: `points, segments, circles, arcs(3 نقاط), polygons, angles, ticks, texts` بإحداثيات البكسل
   (Gemini بإحداثيات 0–1000 ثم تُحوَّل). `sanitize()` يحذف غير السليم، و`cleanup()`: تقويم الأفقي/العمودي (3.5°)،
   نقاط الدائرة عليها، والزاوية القائمة 90° إذا قريبة.
4. `build()` يحوّل النموذج إلى عناصر بالنقاط حسب «العرض» (سم). المعاينة SVG، والنقاط تُسحب (مع تراجع)، و👁️ يُظهر الأصل خلفها.
5. الإدراج: باوربوينت أشكال أصلية مجمّعة (خطوط، Ellipse، Arc بمقابض مُعايرة، مثلثات للتظليل ورؤوس الأسهم، مربعات نص)،
   مع وسم `UULA_SHAPES` للتعديل لاحقًا («تعديل الشكل المحدد»). بدون PowerPointApi 1.10: صورة SVG.
   وورد: `insertOoxml` بمجموعة أشكال (wpg/wps، custGeom)، وإن فشل: صورة SVG.

## الذكاء الاصطناعي (كل مستخدم بذكائه ومفتاحه)
- الخدمات: Claude (`claude-opus-5-5` افتراضيًا، structured outputs + `anthropic-dangerous-direct-browser-access`)،
  Gemini (`gemini-flash-latest`، مفتاح مجاني من AI Studio)، OpenAI (Responses API)، وعلى الجهاز (Ollama/LM Studio، واجهة OpenAI).
- المفتاح في `localStorage` على جهاز المستخدم فقط (`ushp-key-<prov>`)، ويُرسل مباشرة للخدمة. لا يوجد مفتاح مشترك ولا خادم وسيط.
- زر 🔄 في الإعدادات يجلب النماذج المتاحة للمفتاح ويختار المناسب إن لم يكن النموذج موجودًا.

## قواعد المستخدم (زاهر)
- الردود بالعربية، قصيرة. التلميحات سطر واحد مع رموز. توحيد الأيقونات (حجم وشكل وخط).
- نبّه قبل أي تعديل قد يضر الأداة. اختبر قبل النشر، وارفع وانشر بنفسك.
- عمل كل أداة في محادثتها.
- الأسلوب: ألوان المذكرة الموحدة (أسود، أزرق #1f71de، أرجواني #fe00fe، أصفر #ffe600، أبيض) ثم «ألوان أخرى» و«لون آخر…»؛
  زر ☰ ثابت على اليسار؛ زر تحديث بنقطة حمراء وبند «التحقق من التحديثات» (مثل Arabic Math).
- مضافة إلى UULA Toolkit في «أدوات أخرى» (`shapes`، `ribbon: false`) بموافقة زاهر (5 ديسمبر 2026)؛ تصل تعديلات هذا المستودع إليها تلقائيًا.

## ما حُذف عمدًا
- لا شيء بعد. (الواجهة الإنجليزية غير موجودة: تُضاف إن طلبها.)
