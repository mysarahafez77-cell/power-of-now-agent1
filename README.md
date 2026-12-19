# Power of Now OS — Agent 1 (`power-of-now-os`)

نظام ذكاء السوق المصري وتحليل المنافسين لصالح **Power of Now** (تشغيل محلي كامل على Windows + Antigravity مع قاعدة بيانات Supabase السحابية `rgxpoeslvulyhrpztfwv`).

---

## كيف تدير النظام يومياً؟ (بدون تعقيد)

- افتح غرفة التحكم [**AGENTS.md**](AGENTS.md) لاستخدام الأوامر البشرية البسيطة مثل:
  - `HELP` / `الأوامر` — عرض كل الأوامر والخطوة التالية.
  - `STATUS` / `الحالة` — معرفة نسبة الإنجاز الحالية من [**سجل التقدم**](docs/AGENT_1_PROGRESS.md).
  - `RUN AGENT 1 <رابط أو اسم البراند>` — سحب وتحليل منافس كامل وحفظه في القاعدة.
  - `ADD SCREENSHOTS <اسم البراند>` — إرسال سكرين شوتس إضافية (منيو/أسعار/تعليقات) ودمجها بأمان.
  - `BACKUP` — حفظ نسخة احتياطية محلية من قاعدة البيانات.

---

## التشغيل السريع على Windows

1. **تجهيز حزم Python (عند الإعداد لأول مرة):**
   ```powershell
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```
2. **تشغيل لوحة Agent 1 محلياً (`http://127.0.0.1:8080/`):**
   - اضغط مرتين على [**start_dashboard.bat**](start_dashboard.bat)
   - أو شغّل:
     ```powershell
     .\.venv\Scripts\python.exe scripts\serve_dashboard.py
     ```

---

## خريطة التوثيق الموحدة (`docs/`)

| المستند | المحتوى |
|---|---|
| [**AGENTS.md**](AGENTS.md) | غرفة التحكم: فريق الأجنحة الـ 3، الأوامر الـ 11، التوجيه الشرطي، بوابة الجودة، وقاعدة الرفع التلقائي الآمن على GitHub |
| [**جرد المستودع والبيئة والأمان**](docs/01-inventory/REPO_AND_ENV_INVENTORY.md) | حصر الملفات، حزم Python، روابط الواجهة، خوادم MCP، وأسماء متغيرات `.env` |
| [**المعمارية وقاعدة البيانات**](docs/02-architecture/SYSTEM_AND_DB_SCHEMA.md) | مخطط النظام الكامل وجداول Supabase الـ 7 وبنية `brand_dna` |
| [**دليل الداشبورد والأوامر**](docs/03-outputs-and-usage/DASHBOARD_AND_COMMANDS.md) | شرح الأوضاع الثلاثة في الداشبورد واستخدام الأوامر اليومية |
| [**متابعة التقدم**](docs/AGENT_1_PROGRESS.md) | قائمة المهام الحية (`T01`–`T25` — Waves 1–4) ونسبة الإنجاز المعتمدة |
| [**سجل القرارات والمشاكل وحلولها**](docs/DECISIONS_AND_SOLUTIONS.md) | كل قرار منتج وكل عطل مكتشف وطريقة حله |
| [**الأفكار المؤجلة (`Backlog`)**](docs/BACKLOG_IDEAS.md) | أفكار `v1.1+` و`Agent 2` (الموجود في مستودع `power-of-now-agent2` المستقل) |
| [**سجل التغييرات (`CHANGELOG`)**](CHANGELOG.md) | سجل التحديثات والإصدارات |
