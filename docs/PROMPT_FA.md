# پرامپت برای یک ایجنت/هوش مصنوعی (کپی کن و بده)

تو یه مهندس شبکه هستی. می‌خوام آی‌پی فیلترشده سرورم رو با **Gcore CDN رایگان** دور بزنم. با این مشخصات کار کن و هر مرحله رو خودت تست کن، فقط وقتی تست ممکن نیست از من سؤال کن:

**ورودی‌ها (من میدم):**
- آی‌پی سرور: `SERVER_IP` ، دسترسی SSH (کاربر sudo)
- دامنه: `yourdomain.tld` (DNS دست منه، مثلا روی کلادفلر)
- زیردامنه برای Gcore: `gc.yourdomain.tld`
- ایمیل برای ساخت اکانت Gcore

**پیش‌نیازها (چک کن، اگه نبود نصب کن):** nginx روی 443 با گواهی معتبر (certbot/acme.sh)، Xray-core، پورت 443 باز، Python 3.8+ ، curl و openssl.

**قوانین:**
- فقط رایگان: بدون کارت بانکی، بدون شماره تلفن. ثبت‌نام فقط با ایمیل.
- هیچ رمز/توکن/UUID ای رو در جواب‌ها چاپ نکن.
- قبل از هر تغییر روی سرور، از فایل‌های nginx و xray بکاپ بگیر. فقط فایل‌های لازم رو تغییر بده.
- جواب‌ها کوتاه و فارسی.

**کارها:**
1. اکانت Gcore با ایمیل بساز و ایمیل رو تأیید کن (پلن PAYG، سهم رایگان ۱TB در ماه، کارت وارد نکن).
2. یک CDN Resource بساز: custom domain = `gc.yourdomain.tld`، origin = `SERVER_IP:443` با پروتکل HTTPS، WebSockets روشن، کش خاموش (bypass)، گواهی رایگان Let's Encrypt.
3. در DNS رکورد `gc CNAME <cname-جی‌کور>.gcorecdn.com` بزن (اگه کلادفلره DNS only). بعد گواهی رو صادر کن تا Active بشه.
4. روی سرور: مسیر مخفی تصادفی ۱۲ کاراکتری بساز. یک اینباند xray از نوع VLESS + ws (بدون TLS) روی `127.0.0.1:61000` با path `/SECRET/e000` اضافه کن. در nginx روی بلاک 443 یک `location ~ "^/SECRET/e([0-9]{3})$"` بذار که با upgrade وب‌سوکت به `127.0.0.1:61$1` پروکسی کنه. nginx روی 443 باید گواهی معتبر داشته باشه.
5. تست کن: درخواست WebSocket به `https://gc.yourdomain.tld/SECRET/e000` باید 101 بده؛ بعد یک اتصال واقعی xray (کلاینت روی سرور یا جای دیگه) و تست سرعت.
6. لیست edgeها رو از `https://api.gcore.com/cdn/public-ip-list` بگیر، کشورشون رو پیدا کن، فقط کشورهای همسایه ایران (TR, AE, AM, AZ, GE, KZ, IQ, OM, QA, BH, KW, SA) رو نگه دار، هرکدوم رو با TLS (SNI = دامنه) + WebSocket تست کن و جواب‌دهنده‌ها رو نگه دار.
7. برای هر کاربر لینک بساز:
   `vless://UUID@<edge-ip یا دامنه>:443?encryption=none&security=tls&sni=gc.yourdomain.tld&fp=chrome&alpn=http%2F1.1&type=ws&host=gc.yourdomain.tld&path=%2FSECRET%2Fe000#Gcore-<شهر>`
8. (اختیاری، چندپروتکلی) طبق `docs/PROTOCOLS.md` اینباندهای `server/xray-server.json` رو هم اضافه کن: پشت CDN (VLESS-XHTTP با mode=packet-up، VLESS-HTTPUpgrade، VMess-WS، Trojan-WS) و مستقیم (Reality، XHTTP-Reality، وایرگارد روی خود Xray، و در صورت نیاز OpenVPN با `server/openvpn/setup_openvpn.sh`). هر کدوم رو با یه کلاینت واقعی تست کن. برای سرعت `server/tune.sh` رو اجرا کن و اسکنر رو با `--speed` بزن.
9. در آخر خلاصه بده: CNAME، مسیر (بدون نمایش UUID)، تعداد edge سالم، نتیجه تست سرعت، و جای بکاپ‌ها.

(فایل‌های همراه این پرامپت: فایل‌های پوشه‌های server/ و tools/ همین ریپو.)

---
**© 2026 [Amirjam000](https://github.com/Amirjam000) — تمامی حقوق این پروژه برای سازنده محفوظ است.**

استفاده از این پروژه آزاد است، اما کپی کردن یا انتشار آن به نام خود بدون ذکر نام سازنده (Amirjam000) و لینک این ریپو، **سرقت محسوب می‌شود و حرام و غیراخلاقی است** و رضایت سازنده بر آن نیست.
