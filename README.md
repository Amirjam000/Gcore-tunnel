# Gcore-tunnel — VLESS + WebSocket + TLS behind Gcore's free CDN

**Author:** [Amirjam000](https://github.com/Amirjam000) · **License:** MIT · **Language:** English / فارسی

**[راهنمای فارسی کامل ← docs/GUIDE_FA.md](docs/GUIDE_FA.md)**

When a server's IP is filtered, clients can still reach it through a CDN: they connect to the CDN's clean edge IPs, the CDN forwards the WebSocket traffic to your server over HTTPS, and your server hands it to Xray. This repo documents how to do that with **Gcore's free CDN tier** (1 TB/month, email signup, no card) and ships the small tools that make it practical.

```
client ──TLS (SNI = cdn.example.com)──▶ Gcore edge (any PoP) ──HTTPS──▶ nginx :443 ──WS──▶ xray 127.0.0.1:61000 ──▶ internet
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
| `server/xray-inbound.json` | Xray inbound template (VLESS, ws, no TLS, localhost only) |
| `server/nginx-location.conf` | nginx `location` block for the 443 server |
| `server/test_ws.sh` | WebSocket upgrade check (expects `101`) |
| `tools/gcore_edge_scan.py` | Edge scanner: official IP list → country filter → TLS+WS test → CSV / vless links |
| `tools/make_links.py` | Builds vless links for one user from an edges CSV |
| `edges/gcore_edges_neighbors.csv` | 16 edges in Iran's neighbouring countries that passed the WS test |
| `examples/xray-client.json` | Minimal Xray client config for testing a link |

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

## Requirements
- A domain you control (a free subdomain service with NS/CNAME control works).
- A server with nginx on 443 and a valid certificate (Gcore connects to the origin over HTTPS).
- Xray-core; Python 3.8+ for the tools (standard library only).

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
وقتی آی‌پی سرور فیلتره، کاربر به آی‌پی‌های تمیز edge جی‌کور وصل میشه (حتی نودهای ترکیه، امارات، عراق، ارمنستان، آذربایجان، گرجستان و...) و جی‌کور ترافیک وب‌سوکت رو با HTTPS به سرور می‌رسونه؛ nginx اون رو به xray میده.
- رایگان: ماهی ۱ ترابایت، ثبت‌نام فقط با ایمیل، بدون کارت.
- پروتکل: VLESS + WS + TLS روی 443.
- آموزش قدم‌به‌قدم: [docs/GUIDE_FA.md](docs/GUIDE_FA.md) — پرامپت آماده برای هوش مصنوعی: [docs/PROMPT_FA.md](docs/PROMPT_FA.md)
- اسکنر نودها: `tools/gcore_edge_scan.py` (از اینترنت خود کاربر اجرا کنید)
- لیست ۱۶ نود تست‌شده در کشورهای همسایه: `edges/gcore_edges_neighbors.csv`

## Author
Made by **[Amirjam000](https://github.com/Amirjam000)**. Issues and pull requests are welcome.

## License
MIT — see `LICENSE`. © 2026 Amirjam000
