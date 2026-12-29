#!/usr/bin/env python3
# Gcore-tunnel — by Amirjam000 (https://github.com/Amirjam000) — MIT
"""
Gcore edge scanner (stdlib only, Python 3.8+).

1) لیست عمومی آی‌پی‌های edge جی‌کور رو از API رسمی می‌گیره
2) (اختیاری) کشور هر آی‌پی رو با ip-api.com پیدا می‌کنه و فیلتر می‌کنه
3) هر آی‌پی رو با TLS (SNI = دامنه شما) + درخواست WebSocket روی مسیرتون تست می‌کنه؛
   جواب 101 یعنی اون edge کار می‌کنه. زمانش رو هم می‌سنجه.
4) خروجی: CSV مرتب‌شده بر اساس سرعت، با فرمت «label,address,domain,port»
   (فرمت ساده CSV) + اگر --uuid بدی لینک‌های vless.

بهترین نتیجه وقتیه که از همون اینترنتی اجرا بشه که کاربر استفاده می‌کنه (مثلاً داخل ایران).

مثال:
  python3 gcore_edge_scan.py --domain gc.example.com --path /abc123def456/e000 \
      --countries TR,AE,AM,AZ,GE,KZ,IQ,OM,QA,BH,KW,SA --uuid USER-UUID --top 20
"""
import argparse, base64, json, os, socket, ssl, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor

LIST_URL = "https://api.gcore.com/cdn/public-ip-list"
FLAGS = lambda cc: "".join(chr(0x1F1E6 + ord(c) - 65) for c in cc.upper()) if len(cc) == 2 else ""


def get_ips():
    with urllib.request.urlopen(LIST_URL, timeout=30) as r:
        d = json.load(r)
    return sorted({a.split("/")[0] for a in d.get("addresses", []) if ":" not in a})


def geo(ips):
    """country/city per IP via ip-api.com batch (free, 100 per call, ~15 calls/min)."""
    out = {}
    for i in range(0, len(ips), 100):
        chunk = ips[i:i + 100]
        body = json.dumps([{"query": ip, "fields": "query,countryCode,city"} for ip in chunk]).encode()
        req = urllib.request.Request("http://ip-api.com/batch", data=body, headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                for row in json.load(r):
                    out[row.get("query")] = (row.get("countryCode") or "", row.get("city") or "")
        except Exception as e:
            print("geo error:", e, file=sys.stderr)
        time.sleep(4.5)
    return out


def ws_test(ip, domain, path, port=443, timeout=6):
    """Return ms if WebSocket upgrade answers 101, else None."""
    t0 = time.time()
    try:
        ctx = ssl.create_default_context()
        ctx.set_alpn_protocols(["http/1.1"])
        with socket.create_connection((ip, port), timeout=timeout) as raw:
            with ctx.wrap_socket(raw, server_hostname=domain) as s:
                key = base64.b64encode(os.urandom(16)).decode()
                s.sendall((f"GET {path} HTTP/1.1\r\nHost: {domain}\r\nUpgrade: websocket\r\n"
                           f"Connection: Upgrade\r\nSec-WebSocket-Key: {key}\r\n"
                           f"Sec-WebSocket-Version: 13\r\nUser-Agent: Mozilla/5.0\r\n\r\n").encode())
                line = s.recv(64).decode(errors="replace")
                if " 101 " in line:
                    return int((time.time() - t0) * 1000)
    except Exception:
        pass
    return None


def speed_test(ip, domain, path, port=443, timeout=12, max_bytes=2_000_000):
    """Download path (e.g. /SECRET/speed.bin, see server/nginx-location.conf)
    through this edge and return Mbit/s, or None."""
    try:
        ctx = ssl.create_default_context()
        ctx.set_alpn_protocols(["http/1.1"])
        with socket.create_connection((ip, port), timeout=timeout) as raw:
            with ctx.wrap_socket(raw, server_hostname=domain) as s:
                s.settimeout(timeout)
                s.sendall((f"GET {path} HTTP/1.1\r\nHost: {domain}\r\nUser-Agent: Mozilla/5.0\r\n"
                           f"Cache-Control: no-cache\r\nConnection: close\r\n\r\n").encode())
                head, got, t0 = b"", 0, None
                while b"\r\n\r\n" not in head:
                    chunk = s.recv(4096)
                    if not chunk:
                        return None
                    head += chunk
                if b" 200 " not in head.split(b"\r\n", 1)[0]:
                    return None
                t0 = time.time()
                got = len(head.split(b"\r\n\r\n", 1)[1])
                while got < max_bytes:
                    chunk = s.recv(65536)
                    if not chunk:
                        break
                    got += len(chunk)
                dt = max(time.time() - t0, 1e-3)
                return round(got * 8 / dt / 1e6, 1) if got > 200_000 else None
    except Exception:
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--domain", required=True, help="دامنه‌ای که روی Gcore ساختی (SNI و Host)")
    ap.add_argument("--path", required=True, help="مسیر WebSocket، مثلا /abc123def456/e000")
    ap.add_argument("--countries", default="", help="کدهای کشور با کاما، مثلا TR,AE,IQ (خالی = همه)")
    ap.add_argument("--uuid", default="", help="UUID کاربر برای ساخت لینک vless (اختیاری)")
    ap.add_argument("--port", type=int, default=443)
    ap.add_argument("--top", type=int, default=20)
    ap.add_argument("--workers", type=int, default=32)
    ap.add_argument("--out", default="gcore_edges.csv")
    ap.add_argument("--speed", default="", help="مسیر فایل تست سرعت، مثلا /abc123def456/speed.bin — نودهای برتر بر اساس سرعت دانلود مرتب می‌شن")
    ap.add_argument("--speed-top", type=int, default=40, help="چند نود کم‌تأخیر تست سرعت بشن")
    a = ap.parse_args()

    ips = get_ips()
    print(f"{len(ips)} Gcore edge IPs", file=sys.stderr)
    want = {c.strip().upper() for c in a.countries.split(",") if c.strip()}
    g = {}
    if want:
        g = geo(ips)
        ips = [ip for ip in ips if g.get(ip, ("",))[0] in want]
        print(f"{len(ips)} IPs in {','.join(sorted(want))}", file=sys.stderr)

    with ThreadPoolExecutor(a.workers) as ex:
        res = list(ex.map(lambda ip: (ip, ws_test(ip, a.domain, a.path, a.port)), ips))
    ok = sorted([(ms, ip) for ip, ms in res if ms is not None])
    mbps = {}
    if a.speed and ok:
        cand = ok[: a.speed_top]
        print(f"speed test on {len(cand)} lowest-latency edges ...", file=sys.stderr)
        with ThreadPoolExecutor(4) as ex:
            sp = list(ex.map(lambda t: (t[1], speed_test(t[1], a.domain, a.speed, a.port)), cand))
        mbps = {ip: v for ip, v in sp if v}
        ok = sorted(cand, key=lambda t: (-(mbps.get(t[1]) or 0), t[0]))
    ok = ok[: a.top]
    print(f"{len(ok)} working (showing top {a.top})", file=sys.stderr)

    with open(a.out, "w", encoding="utf-8") as f:
        f.write("label,address,domain,port\n")
        for ms, ip in ok:
            cc, city = g.get(ip, ("", ""))
            label = f"{FLAGS(cc)} Gcore {city or cc or ip}".strip()
            f.write(f"{label},{ip},{a.domain},{a.port}\n")
            sp = f"{mbps[ip]:7.1f} Mbit/s" if ip in mbps else ""
            print(f"{ms:5d} ms  {ip:16s} {cc} {city} {sp}")
    print("CSV:", a.out, file=sys.stderr)

    if a.uuid:
        import urllib.parse as up
        with open(a.out.replace(".csv", "_links.txt"), "w", encoding="utf-8") as f:
            for ms, ip in ok:
                cc, city = g.get(ip, ("", ""))
                q = {"encryption": "none", "security": "tls", "sni": a.domain, "fp": "chrome",
                     "alpn": "http/1.1", "type": "ws", "host": a.domain, "path": a.path}
                f.write(f"vless://{a.uuid}@{ip}:{a.port}?{up.urlencode(q)}#{up.quote(f'Gcore-{city or cc or ip}')}\n")
        print("links:", a.out.replace(".csv", "_links.txt"), file=sys.stderr)


if __name__ == "__main__":
    main()
