# Bati5a PS4 — إصلاح خطأ "Failed to fetch" في بيانات PS4 التلقائية
# Fix report: "Failed to fetch" in the automatic PS4 data lookup

التاريخ: 2026-12-21 · Worker المنشور الذي فحصته: https://green-violet-f381.teamespaniol.workers.dev

---

## 1. السبب الجذري / Root cause

فحصت الخادم مباشرة (curl) قبل أي تعديل، وكانت النتائج:

| الطلب | النتيجة الفعلية |
|---|---|
| `GET /` | 200 · `content-type: text/plain` · الجسم = **كود الـ Worker نفسه** (2473 بايت) |
| `GET /api/search?q=God of War` | **404 · content-length: 0 · بلا `Access-Control-Allow-Origin`** |
| `OPTIONS /api/search` | **404 · بلا أي هيدر CORS** |
| `GET /api/search/`, `/search`, `/api` | 404 · فارغ |

أي أن الذي يعمل على هذا العنوان ليس Worker يُنفَّذ، بل **ملف يُخدَّم كنص**. لذلك:

1. المسار `/api/search` غير موجود على الخادم → 404.
2. استجابة الـ 404 لا تحمل `Access-Control-Allow-Origin`.
3. عندما يطلبها المتصفح من نطاق آخر (GitHub Pages مثلاً) يعتبرها **CORS failure** ويرمي
   `TypeError: Failed to fetch` — وهو النص الذي ظهر لك بالحرف.

الدليل من متصفح حقيقي (كروم، أعدت تمثيل نفس السلوك محلياً بنفس الكود القديم ونفس نوع الاستجابة):

```
status المعروض للمستخدم : "تعذر الجلب: Failed to fetch"
console                 : Access to fetch at '.../api/search?q=God of War' from origin '...'
                          has been blocked by CORS policy: No 'Access-Control-Allow-Origin'
                          header is present on the requested resource.
```

ملاحظة مهمة: الخطأ **ليس** بسبب صيغة الرابط ولا بسبب الحقول `cusa/size/ver`، وليس بسبب
GitHub Pages ولا بسبب الجوال. السبب هو أن نقطة النهاية نفسها غير منشورة بشكل تنفيذي
وبلا CORS. ولهذا فإن الكود القديم كان يعرض الرسالة الغامضة: هو لا يفرّق بين
"لا يوجد شبكة" و"404" و"استجابة فارغة".

---

## 2. ما تم تعديله / Changes

### أ) `index.html` — كتلة جلب بيانات PS4 فقط (سطر واحد من الملف)

لم ألمس التصميم ولا الألوان ولا التخطيط ولا أي بيانات أو ألعاب أو خصائص أخرى.
الفارق بين الملف الأصلي والملف المعدّل محصور داخل كتلة `loadPS` (تم التحقق من ذلك بمقارنة
سطر بسطر: أول اختلاف في السطر 5، وذيل الملف متطابق تماماً، وعدد الأسطر الأخرى لم يتغير).

التعديلات داخل الكتلة:

1. رابط مطلق كامل للـ Worker (`https://green-violet-f381.teamespaniol.workers.dev`)،
   وليس مساراً نسبياً مثل `/api/search` (على GitHub Pages كان المسار النسبي سيصبح
   `https://<user>.github.io/api/search` = 404 دائماً).
2. قائمة نقاط نهاية `PS4_API_ENDPOINTS` — تُجرَّب بالترتيب، فأي إضافة لاحقة (Mirror)
   تكفي بإضافة عنصر واحد دون لمس بقية الكود.
3. مهلة زمنية 15 ثانية عبر `AbortController` بدل انتظار بلا نهاية.
4. قراءة الاستجابة كنص ثم `JSON.parse` داخل try — لا انفجار صامت عند استجابة فارغة.
5. رسائل خطأ حقيقية حسب الحالة:
   - شبكة/CORS → «تعذر الوصول إلى خادم البيانات (شبكة أو CORS)…»
   - 404 → «خادم البيانات غير متاح (404): المسار /api/search غير منشور على هذا الخادم.»
   - 400 / 5xx / مهللة / استجابة ليست JSON → رسالة مستقلة لكل حالة.
6. توافق الحقول: `cusa` و`size` و`ver` مع قبول `version` و`patch` و`versions[]`
   و`fileSize` و`file_size` و`downloadSize`، مع تنظيف الكود إلى صيغة `CUSA12345`.
7. حذف التكرار حسب كود CUSA + تجاهل أي كود غير صالح الصيغة.
8. لا يُكتب فوق ما أدخله المستخدم يدوياً (نفس السلوك السابق: يملأ الحقول الفارغة فقط).
9. الحجم يُدخَل في الحقل بوحدة GB (تحويل تلقائي من MB إن وردت).
10. رسالة صريحة عند عدم وجود نتائج: «لم نجد بيانات CUSA مؤكدة لهذه اللعبة…».
11. زر «إعادة البحث» يعمل كما كان، وحماية الطلبات المتتابعة (`psRequest` / `current`) محفوظة.

### ب) `worker.js` — نسخة مصحّحة (لتنشرها بدل النسخة الحالية)

1. **CORS على كل استجابة**: 200 و400 و404 و405 و500 و204 — بما فيها ردود الخطأ
   (هذا بالضبط ما كان غائباً ويسبب "Failed to fetch").
2. `OPTIONS` → 204 مع `Access-Control-Allow-Methods/Headers/Max-Age`.
3. مسارات مقبولة: `/api/search` (وكذلك مع `/` في النهاية)، `/search`، `/ps4/search`،
   `/api/ps4/search`؛ و`/` مع `?q=` يعمل أيضاً؛ وأي مسار آخر يرجع JSON 404 **مع** CORS.
4. الاستجابة JSON دائماً مع `Content-Type: application/json; charset=utf-8`.
5. ثلاث مصادر بحث مع تجاوز فشل كل مصدر على حدة (Bing RSS، Bing HTML، Mojeek)،
   مع مهلة 8 ثوانٍ لكل مصدر.
6. تحليل على مستوى «بلوك» نتيجة واحدة، حتى لا تتسرب أكواد لعبة مجاورة.
7. حساب صلة النتيجة بناءً على **اسم اللعبة** فقط (لا على كلمات الاستعلام العامة مثل
   cusa/file/size) — وإلا دخلت ألعاب لا علاقة لها بالموضوع.
8. حذف التكرار حسب CUSA مع الاحتفاظ بأفضل حجم/إصدار، وإرجاع `ver` و`version` معاً.
9. **لا يوجد أي كود مُولَّد أو عشوائي**: لا تُعاد نتيجة إلا إذا وُجد كود CUSA نصاً في
   المحتوى الذي تم جلبه فعلاً. `?debug=1` يعرض تشخيص كل مصدر.
10. لا شيء يُخفى: عند فشل كل المصادر ترجع 502 مع رسالة واضحة.

### ج) `wrangler.toml` — لنشر الـ Worker بسطر أوامر واحد (اختياري)

---

## 3. الاختبارات التي أجريتها فعلياً / Tests actually run

| # | الاختبار | النتيجة |
|---|---|---|
| 1 | فحص الخادم المنشور `/api/search` | ✗ 404 فارغ بلا CORS (هذا هو العطل) |
| 2 | فحص `/` على نفس الخادم | ✗ يعيد كود الـ Worker كنص (غير منفَّذ) |
| 3 | `OPTIONS /api/search` على الـ Worker المصحّح | ✓ 204 + كل هيدرات CORS |
| 4 | `GET /api/search` بلا `q` | ✓ 400 JSON + CORS |
| 5 | `GET /api/unknown` | ✓ 404 JSON + CORS (لا انقطاع CORS) |
| 6 | `GET /api/search?q=<عنوان حقيقي>` (شبكة حقيقية) | ✓ 200 JSON صالح: `{query,count,results[]}` |
| 7 | نفس الطلب مع بيانات مصدر مُحكَّمة (fixtures) | ✓ استُخرج `CUSA07486` · `44.9 GB` · `1.05` وحُذف التكرار وتجاهل كود لعبة أخرى وكود مكرر في ترويسة الصفحة |
| 8 | كروم بلا واجهة: الكود القديم + خادم 404 بلا CORS | ✓ أُعيد إنتاج العطل: «تعذر الجلب: Failed to fetch» + رسالة CORS في الكونسول |
| 9 | كروم بلا واجهة: الكود الجديد + نفس الخادم المعطّل | ✓ رسالة عربية واضحة بدل الرسالة الغامضة |
| 10 | كروم بلا واجهة: الكود الجديد + Worker يعمل | ✓ مُلئت الحقول: CUSA07486 / 44.9 / 1.05 |
| 11 | نفس الاختبار 10 بمقاس جوال 390×844 + UA أندرويد | ✓ نفس النتيجة |

ما **لم** أستطع التحقق منه (وسأكون صريحاً فيه):

- **لم أنشر الـ Worker في حسابك على Cloudflare** — لا أملك وصولاً إلى حسابك، والنشر خطوة
  واحدة بيدك (القسم 4). لذلك لا أقول "تم الإصلاح على العنوان المباشر" — أقول إن السبب
  مُثبت والكود الجاهز مُختبَر محلياً بسلوك مطابق.
- **جودة البيانات نفسها**: من الشبكة المتاحة لي، الثلاثة مصادر ترجع اليوم نتائج لا تحوي
  أكواد CUSA إطلاقاً (0 نتيجة لـ Bloodborne وGod of War وThe Last of Us Part II).
  الشكل والمنطق سليمان (اختبار 7 يثبت ذلك)، لكن المصدر لا يفهرس هذه الأكواد بموثوقية.
  هذا قيد في المصدر لا في الكود — التفاصيل والحل في القسم 6.

---

## 4. خطوات النشر / Deploy the worker (دقيقتان)

**الطريقة الأسهل (لوحة Cloudflare):**

1. Cloudflare → Workers & Pages → أنشئ Worker جديد (أو افتح الـ Worker الحالي).
2. اضغط Edit code، احذف كل شيء، الصق محتوى `worker.js` كاملاً، ثم Deploy.
3. تأكد أن الـ Worker منشور على نفس العنوان `green-violet-f381.teamespaniol.workers.dev`
   (أو غيّر العنوان داخل `index.html` في `PS4_API_ENDPOINTS` ليطابق عنوانك).
4. تحقق سريعاً من المتصفح:
   `https://<your-worker>/api/search?q=God%20of%20War` → يجب أن ترى JSON فيه
   `{"query":…,"count":…,"results":[…]}`، لا صفحة 404 فارغة.
   و`https://<your-worker>/api/search?q=Bloodborne&debug=1` يعرض تشخيص كل مصدر.

**الطريقة الاحترافية (wrangler):**

```bash
npm i -g wrangler
wrangler login
wrangler deploy            # يستخدم wrangler.toml المرفق
```

**نشر الموقع على GitHub Pages:** استبدل محتوى `index.html` في المستودع بالملف المرفق
واحفظ (Commit). لا تحذف بقية الملفات. الرابط داخل الكود مطلق، لذا يعمل على
`<user>.github.io` وعلى الجوال بنفس الصورة.

---

## 5. الملفات / Files

| الملف | الوصف |
|---|---|
| `index.html` | موقعك كاملاً كما هو، مع كتلة جلب PS4 مصحّحة فقط (التصميم والألعاب والخصائص كما هي) |
| `worker.js` | الـ Worker المصحّح (CORS كامل + المسار + توافق الحقول + معالجة الأخطاء) |
| `wrangler.toml` | إعداد النشر عبر wrangler |
| `browser-test-report.json` | مخرجات اختبارات المتصفح (الحالات الأربع) كما نُفِّذت |

---

## 6. القيد الحقيقي وخطوة التحسين التالية / Known limitation & next step

المشكلة التي أصلحتها: **الاتصال** والتوجيه و CORS ومعالجة الأخطاء وتوافق الحقول — كل ذلك
تم اختباره. لكن حتى مع Worker يعمل 100%، تبقى جودة البيانات مرهونة بالمصدر، والمصادر
العامة (نتائج بحث) لا تعطي كود CUSA لكل لعبة، وكثيراً ما ترجع "لم نجد بيانات".

الطريقة الصحيحة (وكيف أساعدك فيها):

1. مصدر بيانات حقيقي بدل نتائج البحث: قائمة ألعاب PS4 مع `CUSA` (ملف JSON/CSV أو API
   مثل SerialStation أو أي قاعدة تشترك فيها). أضعه داخل الـ Worker (أو Workers KV / R2)
   فيصبح البحث بالعنوان فورياً وبلا رمي عشوائي.
2. حجم اللعبة وإصدار التحديث الحقيقيان يحتاجان مصدراً لكل كود (مثل Orbis Patches API
   بعد معرفة الـ CUSA)، وليس صفحة نتائج بحث.
3. أرسل لي الملف أو اسم الـ API ومفتاحه إن وُجد، وأربطه بالـ Worker وأختبره بألعاب حقيقية
   وأعطيك النتائج كما هي.

---

## English summary

**Root cause (verified with curl + headless Chrome):** the host at
`green-violet-f381.teamespaniol.workers.dev` is not executing a Worker. `GET /` returns the
Worker source as `text/plain`, and `GET /api/search` returns an empty `404` with **no**
`Access-Control-Allow-Origin`. A cross-origin `fetch()` against such a response is blocked by
the browser, so `r.json()` never runs and the old code displayed the generic
`"Failed to fetch"`.

**Fixed:** absolute Worker URL (no relative `/api/search`), endpoint list, 15 s timeout,
status-aware Arabic error messages (404 / 400 / 5xx / timeout / non-JSON / CORS), field mapping
for `cusa`/`size`/`ver`/`version`/`versions`, normalisation, de-duplication, empty-result
message, retry kept, manual input never overwritten. Design, colours, layout, games and
features untouched (byte-diff limited to the PS4 lookup block).

**Worker rewritten:** CORS headers on every response including 404/400/405/500, `OPTIONS → 204`,
tolerant route matching, JSON always, three search providers with per-provider failure
isolation and timeouts, per-result block parsing, relevance scored on the game title only,
de-duplication, both `ver` and `version` in the payload, `?debug=1` diagnostics, and no
generated or randomised CUSA codes at all.

**Tested:** preflight, 400/404-with-CORS, valid JSON with real titles, fixture end-to-end
extraction (`CUSA07486 / 44.9 GB / 1.05`), old build reproducing `Failed to fetch` in headless
Chrome, new build showing a clear message, new build + working worker filling the fields,
same on a 390×844 mobile viewport.

**Not verified, honestly:** the worker is not deployed to your Cloudflare account (no
credentials) — one Deploy step is yours; and the public search sources currently return no
CUSA codes from my network, so expect frequent "not found" until a real title→CUSA dataset
(or API) is plugged in. Send me that dataset/API and I will wire and test it.
