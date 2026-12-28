# Gcore-tunnel — full guide (English)

Author: **Amirjam000** — https://github.com/Amirjam000

Your server IP is filtered. Clients connect to **Gcore edge IPs** instead (clean IPs, including PoPs in countries next to Iran). Gcore forwards the WebSocket traffic over HTTPS to your server; nginx hands it to Xray, and Xray sends it out.

## 1. Create a Gcore account (email only)
1. Go to `https://gcore.com` → **Sign up** with an email and password (no Google needed).
2. Open the confirmation link in the email.
3. Sign in to `https://portal.gcore.com` and open **CDN**. The default plan is Pay-As-You-Go with a free monthly allowance (1 TB). Do not add a card; nothing is charged within the free allowance.
4. If it offers WAAP/WAF, leave it in monitor/default mode so it doesn't block the tunnel.

## 2. Create the CDN resource
**CDN → Create CDN resource** (whole website / dynamic content):

| Option | Value |
|---|---|
| Custom domain | `cdn.example.com` |
| Origin | your server IP, port **443** |
| Origin protocol | **HTTPS** |
| Caching | off / bypass |
| WebSockets | **on** |
| SSL | free Let's Encrypt certificate (issued after the CNAME resolves) |

You get a CNAME target like `cl-xxxxxxxx.gcorecdn.com`.

## 3. DNS
```
cdn   CNAME   cl-xxxxxxxx.gcorecdn.com     (Cloudflare DNS: set to DNS only / grey cloud)
```
After a few minutes, issue the Let's Encrypt certificate in Gcore until it shows Active.

## 4. Server: Xray + nginx
1. Random path: `openssl rand -hex 6` → e.g. `a1b2c3d4e5f6`.
2. Xray inbound: `server/xray-inbound.json` (VLESS, ws, no TLS, `127.0.0.1:61000`, path `/SECRET/e000`). Add your users' UUIDs.
3. nginx: put `server/nginx-location.conf` inside the 443 `server {}` block, then `nginx -t && systemctl reload nginx`. nginx on 443 needs a valid certificate because the origin protocol is HTTPS.
4. Test:
   ```
   ./server/test_ws.sh cdn.example.com /SECRET/e000                 # 101
   ./server/test_ws.sh cdn.example.com /SECRET/e000 92.38.142.30    # 101 through the Istanbul edge
   ```

## 5. Client link
```
vless://UUID@cdn.example.com:443?encryption=none&security=tls&sni=cdn.example.com&fp=chrome&alpn=http%2F1.1&type=ws&host=cdn.example.com&path=%2FSECRET%2Fe000#Gcore
```
Replace the `address` (after `@`) with any Gcore edge IP to choose the entry country; keep `sni` and `host` on your domain.
Batch: `python3 tools/make_links.py UUID /SECRET/e000 edges/gcore_edges_neighbors.csv cdn.example.com`
Test locally with `examples/xray-client.json` (SOCKS on 127.0.0.1:10808).

## 6. Find good edges
```
python3 tools/gcore_edge_scan.py --domain cdn.example.com --path /SECRET/e000 \
  --countries TR,AE,AM,AZ,GE,KZ,IQ,OM,QA,BH,KW,SA --uuid UUID --top 20
```
Run it from the users' own network. `edges/gcore_edges_neighbors.csv` lists 16 edges that passed (replace `YOUR.GCORE.DOMAIN`).

## 7. Several exits on one server
One inbound per exit: port `61000+N`, path `/SECRET/eNNN` (three digits). The single nginx regex maps `eNNN` to `127.0.0.1:61NNN`, and each user gets one link per exit (× per edge if you want).

## Troubleshooting
| Symptom | Cause / fix |
|---|---|
| 101 directly on the server but not via Gcore | WebSockets off in Gcore, or origin protocol/port wrong (must be HTTPS:443). |
| 502 / 525 | Origin certificate invalid or expired, or nothing answers on 443. |
| 404 | Path differs between the link, the nginx location and Xray's wsSettings. |
| Gcore certificate won't issue | CNAME not propagated yet, or proxied (orange) in Cloudflare; must be DNS only. |
| Slow / drops | Pick another edge with the scanner; speed depends on the user's ISP. |
| Allowance used up | 1 TB/month; check Gcore → Statistics. |

---
Author: Amirjam000 · License: MIT
