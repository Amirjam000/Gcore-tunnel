# Gcore-tunnel — multi-protocol tunnel behind Gcore's free CDN

**Author:** [Amirjam000](https://github.com/Amirjam000) · **License:** MIT · **Language:** English / فارسی

**[راهنمای فارسی کامل ← docs/GUIDE_FA.md](docs/GUIDE_FA.md)**

When a server's IP is filtered, clients can still reach it through a CDN: they connect to the CDN's clean edge IPs, the CDN forwards the WebSocket traffic to your server over HTTPS, and your server hands it to Xray. This repo documents how to do that with **Gcore's free CDN tier** (1 TB/month, email signup, no card) and ships the small tools that make it practical.

```
client ──TLS (SNI = cdn.example.com)──▶ Gcore edge (any PoP) ──HTTPS──▶ nginx :443 ──WS──▶ xray 127.0.0.1:61000 ──▶ internet
```

## Protocols (new)
Through Gcore (HTTP only): **VLESS-WS, VLESS-XHTTP, VLESS-HTTPUpgrade, VMess-WS, Trojan-WS** — all five tested through a Gcore edge on 2026-12-29 — plus VLESS-gRPC (experimental).
Direct to the server IP (no CDN): **VLESS-Reality, VLESS-XHTTP-Reality, VLESS raw TCP, VMess-TCP, WireGuard, OpenVPN**.
Full table, setup and speed tips: **[docs/PROTOCOLS.md](docs/PROTOCOLS.md)**.

## 🚀 Installation / آموزش نصب

**فارسی (قدم‌به‌قدم)** — روی یک سرور Ubuntu/Debian بیرون از ایران با دسترسی root:

1. **اکانت جی‌کور** بساز (gcore.com، فقط ایمیل). در CDN یک Resource بساز: دامنه `cdn.example.com`، origin = `آی‌پی-سرور:443` با **HTTPS**، **WebSockets روشن**، کش **خاموش**. رکورد DNS: `cdn CNAME cl-xxxx.gcorecdn.com` (در کلادفلر خاکستری/DNS only) و گواهی رایگان Let's Encrypt رو در جی‌کور صادر کن.
2. **نصب پیش‌نیازها روی سرور:**
   ```bash
   apt update && apt install -y nginx git python3 openssl curl
   bash -c "$(curl -L https://github.com/XTLS/Xray-install/raw/main/install-release.sh)" @ install
   git clone https://github.com/Amirjam000/Gcore-tunnel && cd Gcore-tunnel
   ```
3. **گواهی HTTPS برای nginx سرور** (چون جی‌کور با HTTPS به سرور وصل میشه). ساده‌ترین راه: یه زیردامنه مثل `origin.example.com` با رکورد A به آی‌پی سرور بساز و:
   ```bash
   apt install -y certbot python3-certbot-nginx
   certbot --nginx -d origin.example.com
   ```
4. **نصب خودکار تانل** (کلیدها، UUID، مسیر مخفی، کانفیگ Xray و nginx و همه لینک‌ها رو خودش می‌سازه):
   ```bash
   sudo bash server/setup.sh cdn.example.com
   ```
5. خطی که اسکریپت چاپ می‌کنه (`include /etc/nginx/snippets/gcore-locations.conf;`) رو داخل بلاک `server { listen 443 ssl; ... }` فایل nginx بذار، بعد:
   ```bash
   nginx -t && systemctl reload nginx && systemctl restart xray
   sudo bash server/tune.sh          # افزایش سرعت (BBR)
   ```
6. **تست:** `bash server/test_ws.sh cdn.example.com /مسیر-مخفی/vless-ws` باید `101` بده. لینک‌ها توی `/root/gcore-links.txt` هستن؛ توی v2rayNG یا Hiddify وارد کن.
7. **نود سریع‌تر:** از اینترنت خود کاربر اجرا کن:
   ```bash
   python3 tools/gcore_edge_scan.py --domain cdn.example.com --path /مسیر-مخفی/vless-ws --speed /مسیر-مخفی/speed.bin --countries TR,AE,AM,AZ,GE --top 10
   ```
8. (اختیاری) **اوپن‌وی‌پی‌ان مستقیم:** `sudo bash server/openvpn/setup_openvpn.sh 1194 udp user1`

پورت‌های مستقیم (8443، 2053، 20001-20003 و UDP 51820) رو فقط اگه لازم داری توی فایروال باز کن؛ برای مسیر جی‌کور فقط پورت 443 لازمه.

**English (quick)**
```bash
# 1. Gcore: CDN resource for cdn.example.com -> origin SERVER_IP:443 (HTTPS), WebSockets on, cache off, CNAME + free LE cert
# 2. server
apt update && apt install -y nginx git python3 openssl curl
bash -c "$(curl -L https://github.com/XTLS/Xray-install/raw/main/install-release.sh)" @ install
git clone https://github.com/Amirjam000/Gcore-tunnel && cd Gcore-tunnel
certbot --nginx -d origin.example.com      # any valid cert for nginx :443
sudo bash server/setup.sh cdn.example.com  # secrets, Xray + nginx config, all links -> /root/gcore-links.txt
# add the printed "include ...gcore-locations.conf;" inside your 443 server block, then:
nginx -t && systemctl reload nginx && systemctl restart xray
sudo bash server/tune.sh                   # BBR + buffers
```

## Why Gcore
- Free PAYG tier with **1 TB/month** of CDN traffic; signup with an email only.
- **WebSockets** supported on the CDN resource.
- ~1,000 public edge IPs, including PoPs close to Iran (Istanbul, Dubai, Yerevan, Baku, Tbilisi, Almaty, Baghdad, Doha, Kuwait, Riyadh...).
- Any edge IP can be used as the client's `address` while SNI/Host stay on your domain, so each user can pick the PoP that works best on their network.

## What's in here
| Path | What it is |
|---|---|
| `docs/GUIDE_FA.md` | Full step-by-step guide (Persian): account, CDN resource, DNS, server, links, scanner, troubleshooting |
| `docs/GUIDE_EN.md` | The same guide in English |
| `docs/PROMPT_FA.md` | Ready-to-paste prompt for an AI agent to do the whole setup |
| `docs/ARCHITECTURE.md` | How the pieces fit together and why each setting matters |
| `docs/PROTOCOLS.md` | Every protocol: which pass the CDN, ports, setup, speed tips (EN + FA) |
| `server/xray-inbound.json` | Simple Xray inbound (VLESS, ws, no TLS, localhost only) |
| `server/xray-server.json` | Full multi-protocol Xray server: 6 CDN inbounds + Reality, XHTTP-Reality, raw TCP, VMess-TCP, WireGuard |
| `server/nginx-location.conf` | nginx `location` blocks for the 443 server (per-exit WS + every CDN protocol + speed-test file) |
| `server/nginx-snippet-upgrade.conf` | Shared nginx settings for WebSocket/HTTPUpgrade (no buffering, tcp_nodelay) |
| `server/setup.sh` | One-command install: fresh secrets, Xray + nginx config, all client links |
| `server/tune.sh` | Speed tuning: BBR + fq, TCP buffers, TCP Fast Open |
| `server/openvpn/setup_openvpn.sh` | Direct OpenVPN server + client profile |
| `server/test_ws.sh` | WebSocket upgrade check (expects `101`) |
| `tools/gcore_edge_scan.py` | Edge scanner: official IP list → country filter → TLS+WS test → optional download-speed ranking (`--speed`) → CSV / vless links |
| `tools/make_links.py` | Builds links for one user: any CDN protocol × every edge, plus direct links |
| `edges/gcore_edges_neighbors.csv` | 16 edges in Iran's neighbouring countries that passed the WS test |
| `examples/xray-client.json`, `examples/xray-client-xhttp.json` | Minimal Xray client configs (new flat outbound format, Xray 25+) |

## Quick start
1. **Gcore account** at gcore.com (email + password, confirm email). Keep the free PAYG plan; no card needed.
2. **CDN resource**: custom domain `cdn.example.com`, origin `SERVER_IP:443` over **HTTPS**, **WebSockets on**, caching **off/bypass**, free Let's Encrypt certificate.
3. **DNS**: `cdn CNAME cl-xxxxxxxx.gcorecdn.com` (DNS-only if your DNS is Cloudflare). Then issue the certificate in Gcore.
4. **Server**:
   ```bash
   SECRET=$(openssl rand -hex 6)          # random path, e.g. a1b2c3d4e5f6
   # add server/xray-inbound.json to xray (replace SECRETPATH and USER-UUID-1)
   # add server/nginx-location.conf inside the 443 server block (replace SECRETPATH)
   nginx -t && systemctl reload nginx && systemctl restart xray
   ./server/test_ws.sh cdn.example.com /$SECRET/e000        # -> 101
   ```
5. **Link**:
   ```
   vless://UUID@cdn.example.com:443?encryption=none&security=tls&sni=cdn.example.com&fp=chrome&alpn=http%2F1.1&type=ws&host=cdn.example.com&path=%2FSECRET%2Fe000#Gcore
   ```
6. **Pick edges** (run from the users' own network for real results):
   ```bash
   python3 tools/gcore_edge_scan.py --domain cdn.example.com --path /SECRET/e000 \
     --countries TR,AE,AM,AZ,GE,KZ,IQ,OM,QA,BH,KW,SA --uuid UUID --top 20
   ```

## Prerequisites
| # | Requirement | Notes |
|---|---|---|
| 1 | A Linux VPS outside the filtered network | Ubuntu/Debian, root or sudo over SSH, a public IPv4. The server IP itself does not need to be reachable by users. |
| 2 | Port 443 open on the server | Gcore reaches the origin over HTTPS 443; allow it in the firewall / security group. |
| 3 | A domain or subdomain with DNS control | Needed for the CNAME and the certificate. A free subdomain is fine if it allows CNAME or NS changes. |
| 4 | nginx on 443 with a valid certificate | e.g. Let's Encrypt via certbot or acme.sh, because the origin protocol is HTTPS. |
| 5 | Xray-core | Plain Xray, or a panel that can create VLESS + WebSocket inbounds (3x-ui, Marzban, ...). |
| 6 | A Gcore account | Email signup only; free tier 1 TB/month, no card. |
| 7 | A client app with VLESS + WS + TLS | Android: v2rayNG or Hiddify. iOS: Streisand or V2Box. Desktop: v2rayN, Nekoray or Hiddify. |
| 8 | For the tools | Python 3.8+ (standard library only), curl, openssl. The scanner needs access to api.gcore.com and ip-api.com and should run from the users' network. |

## Notes
- Several exits on one server: one inbound per exit on `127.0.0.1:61000+N` with path `/SECRET/eNNN`; the nginx regex maps `eNNN` → port `61NNN`.
- Watch usage in Gcore → Statistics; the free tier is 1 TB per month.
- Respect your provider's terms and your local laws.

## FAQ
**Does it cost anything?** No, as long as you stay inside Gcore's free 1 TB/month. No card is asked at signup.

**Do I need a domain?** Yes, a domain or subdomain whose DNS you control (for the CNAME and the certificate).

**Which edge should users pick?** The one that answers fastest on *their* network. Run the scanner from that network, or give users several edge links and let the client's ping test choose.

**Can I run several outbounds/exits?** Yes: one Xray inbound per exit on `127.0.0.1:61000+N`, path `/SECRET/eNNN`. The nginx regex already maps every `eNNN` to its port.

**Is the tunnel visible on the server IP?** No. Xray listens on localhost only; nginx exposes just the secret path on 443.

**It stopped working.** See the troubleshooting table in the guide: usually WebSockets turned off, an expired origin certificate, a path mismatch, or a blocked edge on the user's ISP.

---

## خلاصه فارسی
### پیش‌نیازها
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

وقتی آی‌پی سرور فیلتره، کاربر به آی‌پی‌های تمیز edge جی‌کور وصل میشه (حتی نودهای ترکیه، امارات، عراق، ارمنستان، آذربایجان، گرجستان و...) و جی‌کور ترافیک وب‌سوکت رو با HTTPS به سرور می‌رسونه؛ nginx اون رو به xray میده.
- رایگان: ماهی ۱ ترابایت، ثبت‌نام فقط با ایمیل، بدون کارت.
- پروتکل‌ها از روی جی‌کور: VLESS-WS، VLESS-XHTTP، VLESS-HTTPUpgrade، VMess-WS، Trojan-WS (+ gRPC آزمایشی). مستقیم: Reality، XHTTP-Reality، TCP خام، VMess-TCP، وایرگارد، اوپن‌وی‌پی‌ان — جزئیات و افزایش سرعت: [docs/PROTOCOLS.md](docs/PROTOCOLS.md)
- آموزش قدم‌به‌قدم: [docs/GUIDE_FA.md](docs/GUIDE_FA.md) — پرامپت آماده برای هوش مصنوعی: [docs/PROMPT_FA.md](docs/PROMPT_FA.md)
- اسکنر نودها: `tools/gcore_edge_scan.py` (از اینترنت خود کاربر اجرا کنید)
- لیست ۱۶ نود تست‌شده در کشورهای همسایه: `edges/gcore_edges_neighbors.csv`

## Author
Made by **[Amirjam000](https://github.com/Amirjam000)**. Issues and pull requests are welcome.

## License
MIT — see `LICENSE`. © 2026 Amirjam000

**Copyright © 2026 Amirjam000. All rights reserved by the author under the MIT License terms.** You may use this project freely, but copying or republishing it under your own name without crediting Amirjam000 and linking this repository is theft, violates the license, and is not permitted.

---
**© 2026 [Amirjam000](https://github.com/Amirjam000) — تمامی حقوق این پروژه برای سازنده محفوظ است.**

استفاده از این پروژه آزاد است، اما کپی کردن یا انتشار آن به نام خود بدون ذکر نام سازنده (Amirjam000) و لینک این ریپو، **سرقت محسوب می‌شود و حرام و غیراخلاقی است** و رضایت سازنده بر آن نیست.
