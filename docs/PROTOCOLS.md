# Multi-protocol setup / راه‌اندازی چندپروتکلی

**Author:** [Amirjam000](https://github.com/Amirjam000) · MIT

A CDN only forwards HTTP(S). So the protocols split into two groups:

| Protocol | Through Gcore CDN | Direct to server IP | Server file | Tested 2026-12-29 |
|---|---|---|---|---|
| VLESS + WebSocket + TLS | ✅ | – | `xray-server.json` → 61000, path `/S/vless-ws` | ✅ through a Gcore edge |
| VLESS + XHTTP + TLS (`packet-up`) | ✅ | – | 61001, path `/S/vless-xhttp` | ✅ through a Gcore edge |
| VLESS + HTTPUpgrade + TLS | ✅ | – | 61002, path `/S/vless-hu` | ✅ through a Gcore edge |
| VMess + WebSocket + TLS | ✅ | – | 61003, path `/S/vmess-ws` | ✅ through a Gcore edge |
| Trojan + WebSocket + TLS | ✅ | – | 61004, path `/S/trojan-ws` | ✅ through a Gcore edge |
| VLESS + gRPC + TLS | ⚠️ experimental | – | 61005, service `S-grpc` | ✅ via nginx, not yet via Gcore |
| VLESS + Reality + Vision (TCP) | ❌ | ✅ TCP 8443 | `direct-vless-reality-vision` | ✅ |
| VLESS + XHTTP + Reality | ❌ | ✅ TCP 2053 | `direct-vless-xhttp-reality` | ✅ |
| VLESS + raw TCP (no encryption) | ❌ | ✅ TCP 20001 | `direct-vless-tcp-raw` | ✅ |
| VLESS + TCP with HTTP header | ❌ | ✅ TCP 20002 | `direct-vless-tcp-http` | ✅ |
| VMess + TCP | ❌ | ✅ TCP 20003 | `direct-vmess-tcp` | ✅ |
| WireGuard (Xray's own inbound) | ❌ (UDP) | ✅ UDP 51820 | `direct-wireguard` | ✅ |
| OpenVPN | ❌ | ✅ UDP/TCP (default 1194) | `server/openvpn/setup_openvpn.sh` | ✅ |

`S` = your random `SECRETPATH`. Direct protocols only help where the server IP itself is reachable; when it is filtered, use the CDN group.

## Server
1. `server/xray-server.json` — every inbound above in one Xray config. Replace:
   - `USER-UUID-1` → `xray uuid`
   - `SECRETPATH` → `openssl rand -hex 6`
   - `REALITY-PRIVATE-KEY` → `xray x25519` (PrivateKey; give clients the Password/PublicKey)
   - `TROJAN-PASSWORD-1` → any long random string
   - `WG-SERVER-PRIVATE-KEY` / `WG-CLIENT-PUBLIC-KEY` → two runs of `xray wg` (server keypair, client keypair)
   Delete the inbounds you do not want, and open only the direct ports you keep.
2. nginx: copy `server/nginx-snippet-upgrade.conf` to `/etc/nginx/snippets/gcore-upgrade.conf`, paste `server/nginx-location.conf` into the 443 server block. For gRPC add `http2 on;` to that server block.
3. Speed: `sudo bash server/tune.sh` (BBR + fq, larger TCP buffers, TCP Fast Open).
4. Speed-test file for the scanner: `head -c 2000000 /dev/urandom > /var/www/gcore-speed.bin`
5. OpenVPN (optional, direct only): `sudo bash server/openvpn/setup_openvpn.sh 1194 udp user1` → `/root/ovpn-clients/user1.ovpn`.

## Gcore resource
WebSockets **on**, caching **off / bypass** for the secret path, origin over HTTPS 443. XHTTP needs nothing extra: use mode `packet-up` in client links (plain GET/POST, which every CDN passes).

## Links
```bash
python3 tools/make_links.py --uuid UUID --secret SECRETPATH \
  --csv edges/gcore_edges_neighbors.csv --domain YOUR.GCORE.DOMAIN \
  --protos ws,xhttp,hu,vmess,trojan --trojan-pass TROJAN-PASSWORD-1 \
  --server-ip SERVER_IP --direct reality,xhttp-reality,wireguard \
  --reality-pbk PUBLICKEY --reality-sid 0123456789abcdef \
  --wg-client-priv WG-CLIENT-PRIVATE --wg-server-pub WG-SERVER-PUBLIC --wg-addr 10.66.0.2
```

## Auto (balancer) config
`python3 tools/make_auto.py links.txt > auto.json` — every CDN link becomes a balancer member; Xray probes them each minute and uses the fastest healthy ones. Best default for users on changing networks.

## Faster routing
- **Pick edges by speed, not only ping:** `python3 tools/gcore_edge_scan.py ... --speed /SECRETPATH/speed.bin` downloads a 2 MB file through the lowest-latency edges and sorts them by Mbit/s. Run it from the users' own network.
- **Try XHTTP and HTTPUpgrade:** HTTPUpgrade has less framing than WebSocket; in our 2026-12-29 test through the same Gcore edge it reached ~75 Mbit/s vs ~52 for WS (one run, numbers vary).
- **Server:** `server/tune.sh` turns on BBR, which helps most on lossy long paths.
- **nginx:** the templates turn off request/response buffering and set `tcp_nodelay`, so the proxy adds no delay.
- **Client:** turn on Mux in the app for WS/HTTPUpgrade if pages open slowly; leave it off for XHTTP.

---

## خلاصه فارسی
از روی CDN جی‌کور فقط پروتکل‌های HTTP رد می‌شن: **VLESS-WS، VLESS-XHTTP، VLESS-HTTPUpgrade، VMess-WS، Trojan-WS** (هر پنج‌تا ۲۰۲۶-۱۲-۲۹ از روی edge جی‌کور تست شدن) و gRPC (آزمایشی). **وایرگارد، اوپن‌وی‌پی‌ان، ریلیتی، XHTTP-ریلیتی، TCP خام و VMess-TCP** فقط مستقیم به آی‌پی سرور وصل می‌شن؛ وقتی آی‌پی سرور فیلتره، از گروه CDN استفاده کن.

- کانفیگ سرور همه پروتکل‌ها: `server/xray-server.json` (جاهای خالی رو طبق بالا پر کن، اونایی رو که نمی‌خوای پاک کن).
- nginx: `server/nginx-location.conf` + `server/nginx-snippet-upgrade.conf`.
- وایرگارد: روی خود Xray، پورت UDP 51820؛ کلیدها با `xray wg`.
- اوپن‌وی‌پی‌ان: `sudo bash server/openvpn/setup_openvpn.sh 1194 udp user1`.
- لینک‌ها: `tools/make_links.py` با `--protos` و `--direct`.

### بالا بردن سرعت
- اسکنر رو با `--speed /SECRETPATH/speed.bin` اجرا کن تا نودها بر اساس **سرعت دانلود واقعی** مرتب بشن، نه فقط پینگ (از اینترنت خود کاربر).
- HTTPUpgrade و XHTTP رو هم امتحان کن؛ تو تست ما از همون edge جی‌کور، HTTPUpgrade حدود ۷۵ و WS حدود ۵۲ مگابیت بود (یک بار تست، عددها متغیرن).
- روی سرور `sudo bash server/tune.sh` (BBR و بافرهای بزرگ‌تر).
- تو برنامه کلاینت برای WS/HTTPUpgrade اگه صفحه‌ها کند باز می‌شن Mux رو روشن کن؛ برای XHTTP خاموش بمونه.

---
© 2026 Amirjam000 — https://github.com/Amirjam000/Gcore-tunnel · کپی بدون ذکر منبع حرام است.
