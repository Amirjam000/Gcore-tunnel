# Gcore-tunnel — عبور از فیلتر آی‌پی سرور با CDN رایگان جی‌کور (VLESS + WebSocket + TLS)

سازنده: **Amirjam000** — https://github.com/Amirjam000

[English version → GUIDE_EN.md](GUIDE_EN.md) · ساختار → [ARCHITECTURE.md](ARCHITECTURE.md)

ایده: آی‌پی سرور فیلتره. کاربر به‌جای سرور به **edge های Gcore** وصل میشه (آی‌پی‌های تمیز، حتی تو کشورهای همسایه ایران مثل ترکیه، امارات، عراق، ارمنستان...). Gcore ترافیک WebSocket رو با HTTPS به سرور ما می‌رسونه، nginx اون رو به xray می‌ده و xray از خروجی ما بیرون می‌ره.

```
کاربر ──TLS(SNI=gc.دامنه)──> edge جی‌کور (مثلا استانبول) ──HTTPS──> nginx:443 سرور ──WS──> xray 127.0.0.1:61000 ──> اینترنت
```

- رایگان: پلن PAYG جی‌کور ماهی **۱ ترابایت** CDN رایگان داره، بدون کارت (فقط ایمیل).
- پروتکل: VLESS + WS + TLS ، پورت 443.
- پیش‌نیازها: جدول بخش «پیش‌نیازها» رو ببین.

---

## پیش‌نیازها
| # | پیش‌نیاز | توضیح |
|---|---|---|
| ۱ | سرور (VPS) لینوکس خارج از ایران | Ubuntu/Debian، دسترسی root یا sudo و SSH، آی‌پی IPv4 عمومی. لازم نیست آی‌پی سرور از ایران باز باشه. |
| ۲ | پورت 443 باز روی سرور | جی‌کور از طریق 443 (HTTPS) به سرور وصل میشه؛ فایروال/Security Group باید 443 ورودی رو باز بذاره. |
| ۳ | دامنه یا زیردامنه با کنترل DNS | برای رکورد CNAME و گواهی SSL. زیردامنه رایگان هم کافیه به شرطی که اجازه CNAME یا تغییر NS بده. |
| ۴ | nginx روی 443 با گواهی معتبر | مثلا Let's Encrypt با certbot یا acme.sh. چون پروتکل origin در جی‌کور HTTPS هست. |
| ۵ | Xray-core | خود Xray یا پنلی که VLESS + WebSocket بسازه (3x-ui، Marzban و...). |
| ۶ | اکانت جی‌کور | ثبت‌نام فقط با ایمیل؛ پلن رایگان ماهی ۱ ترابایت، بدون کارت. |
| ۷ | اپ کلاینت با پشتیبانی VLESS + WS + TLS | اندروید: v2rayNG یا Hiddify — iOS: Streisand یا V2Box — ویندوز/لینوکس: v2rayN، Nekoray یا Hiddify. |
| ۸ | برای ابزارها | Python 3.8 به بالا (فقط کتابخانه استاندارد)، curl و openssl. اسکنر باید به api.gcore.com و ip-api.com دسترسی داشته باشه و بهتره از اینترنت خود کاربر اجرا بشه. |

## ۱) ساخت اکانت Gcore (فقط ایمیل)
1. برو `https://gcore.com` → **Sign up** → ثبت‌نام با ایمیل و رمز (گوگل لازم نیست).
2. لینک تأیید ایمیل رو باز کن.
3. وارد پنل (`https://portal.gcore.com`) شو. سرویس **CDN** رو انتخاب کن؛ پلن پیش‌فرض Pay-As-You-Go با سهم رایگان ماهانه است. کارت وارد نکن؛ تا وقتی از سهم رایگان بالاتر نری چیزی لازم نیست.
4. اگه چیزی مثل «WAAP» پیشنهاد داد روی حالت monitor/پیش‌فرض بذار (بلاک نکنه).

## ۲) ساخت CDN Resource
در پنل: **CDN → Create CDN resource** (حالت «Accelerate and protect whole website / dynamic content»):
| گزینه | مقدار |
|---|---|
| Custom domain | `gc.yourdomain.tld` (یه زیردامنه) |
| Origin | آی‌پی سرور، پورت **443** |
| Origin protocol | **HTTPS** |
| Caching | خاموش / Bypass (کش نکنه) |
| WebSockets | **روشن** (Options → WebSockets) |
| SSL | Free Let's Encrypt certificate (بعد از ست کردن CNAME صادر میشه) |

بعد از ساخت، یه CNAME مثل `cl-xxxxxxxx.gcorecdn.com` میده.

## ۳) DNS
در DNS دامنه‌ات (مثلا کلادفلر):
```
gc   CNAME   cl-xxxxxxxx.gcorecdn.com     (اگه کلادفلره: DNS only / ابر خاکستری)
```
چند دقیقه بعد در Gcore گواهی Let's Encrypt رو صادر کن تا وضعیت Active بشه.

## ۴) سرور: xray + nginx
1. یه مسیر مخفی بساز (۱۲ کاراکتر تصادفی): `openssl rand -hex 6` → مثلا `a1b2c3d4e5f6`.
2. اینباند xray: فایل `../server/xray-inbound.json` (VLESS، ws، بدون TLS، فقط روی 127.0.0.1:61000، path=`/SECRET/e000`). UUID کاربرها رو بذار.
3. nginx: بلاک `../server/nginx-location.conf` رو داخل server بلاک 443 بذار، بعد `nginx -t && systemctl reload nginx`.
   - nginx باید روی 443 گواهی معتبر داشته باشه (مثلا Let's Encrypt)؛ چون Origin protocol = HTTPS.
4. تست:
   ```
   ./server/test_ws.sh gc.yourdomain.tld /SECRET/e000          # باید 101 بده
   ./server/test_ws.sh gc.yourdomain.tld /SECRET/e000 92.38.142.30   # از edge استانبول
   ```

## ۵) لینک کاربر
```
vless://UUID@gc.yourdomain.tld:443?encryption=none&security=tls&sni=gc.yourdomain.tld&fp=chrome&alpn=http%2F1.1&type=ws&host=gc.yourdomain.tld&path=%2FSECRET%2Fe000#Gcore
```
نکته مهم: **address** رو میشه هر آی‌پی edge جی‌کور گذاشت (sni و host همون دامنه بمونه). اینطوری کاربر انتخاب می‌کنه از کدوم کشور وارد بشه.
ساخت دسته‌ای: `python3 tools/make_links.py --uuid UUID --secret SECRET --csv edges/gcore_edges_neighbors.csv --domain gc.yourdomain.tld --protos ws` (برای چیدمان e000 مسیر لینک‌ها رو عوض کن) — یا نصب خودکار همه‌چیز: `sudo bash server/setup.sh gc.yourdomain.tld`

## ۶) پیدا کردن edge های خوب (اسکنر)
```
python3 tools/gcore_edge_scan.py --domain gc.yourdomain.tld --path /SECRET/e000 \
  --countries TR,AE,AM,AZ,GE,KZ,IQ,OM,QA,BH,KW,SA --uuid UUID --top 20
```
- لیست رسمی آی‌پی‌ها رو از `https://api.gcore.com/cdn/public-ip-list` می‌گیره (حدود ۹۷۰ آی‌پی)، کشورش رو پیدا می‌کنه، هرکدوم رو با WebSocket تست می‌کنه و سریع‌ترها رو CSV می‌کنه.
- **از داخل ایران / همون اینترنت کاربر اجرا کن** تا نتیجه واقعی بده.
- `../edges/gcore_edges_neighbors.csv` ۱۶ نود تست‌شده‌ست (YOUR.GCORE.DOMAIN رو با دامنه خودت عوض کن).

## ۷) پروتکل‌های بیشتر و سرعت بیشتر
برای XHTTP، HTTPUpgrade، VMess، Trojan، gRPC و پروتکل‌های مستقیم (Reality، وایرگارد، اوپن‌وی‌پی‌ان و...) و تنظیمات سرعت، [PROTOCOLS.md](PROTOCOLS.md) رو ببین. خلاصه: کانفیگ کامل سرور `server/xray-server.json`، تنظیم سرعت `sudo bash server/tune.sh`، و اسکنر با `--speed` نودها رو بر اساس سرعت واقعی مرتب می‌کنه.

## عیب‌یابی
| علامت | علت / راه‌حل |
|---|---|
| تست 101 نمیده ولی مستقیم روی سرور میده | WebSockets در Gcore خاموشه یا Origin protocol اشتباهه (باید HTTPS:443). |
| 502/525 | گواهی nginx روی origin نامعتبر/منقضی؛ یا سرور روی 443 جواب نمیده. |
| 404 | path لینک با location nginx / wsSettings xray یکی نیست. |
| گواهی Gcore صادر نمیشه | CNAME هنوز پخش نشده یا در کلادفلر proxied (نارنجی) گذاشتی؛ باید DNS only باشه. |
| کنده / ضعیف | edge دیگه‌ای انتخاب کن (اسکنر). سرعت به اینترنت کاربر بستگی داره. |
| اتمام سهم | ۱ ترابایت در ماه؛ مصرف رو در پنل Gcore → Statistics ببین. |

---
سازنده: Amirjam000 · مجوز: MIT

---
**© 2026 [Amirjam000](https://github.com/Amirjam000) — تمامی حقوق این پروژه برای سازنده محفوظ است.**

استفاده از این پروژه آزاد است، اما کپی کردن یا انتشار آن به نام خود بدون ذکر نام سازنده (Amirjam000) و لینک این ریپو، **سرقت محسوب می‌شود و حرام و غیراخلاقی است** و رضایت سازنده بر آن نیست.
