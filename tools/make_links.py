#!/usr/bin/env python3
# Gcore-tunnel — by Amirjam000 (https://github.com/Amirjam000) — MIT
"""ساخت لینک‌های چندپروتکلی برای یک کاربر.

لینک‌های CDN (از روی فایل CSV نودها: label,address,domain,port):
  ws      VLESS + WebSocket + TLS
  xhttp   VLESS + XHTTP (packet-up) + TLS
  hu      VLESS + HTTPUpgrade + TLS
  vmess   VMess + WebSocket + TLS
  trojan  Trojan + WebSocket + TLS
  grpc    VLESS + gRPC + TLS   (آزمایشی؛ روی جی‌کور تست نشده)

لینک‌های مستقیم (بدون CDN، به آی‌پی سرور؛ با --server-ip):
  reality       VLESS + Reality + Vision   (پورت 8443)
  xhttp-reality VLESS + XHTTP + Reality    (پورت 2053)
  tcp           VLESS + TCP خام            (پورت 20001، بدون رمزنگاری)
  tcp-http      VLESS + TCP با هدر HTTP    (پورت 20002)
  vmess-tcp     VMess + TCP                (پورت 20003)
  wireguard     WireGuard روی Xray         (UDP 51820؛ کلیدها با `xray wg`)

مثال:
  python3 make_links.py --uuid USER-UUID-1 --secret SECRETPATH \\
      --csv ../edges/gcore_edges_neighbors.csv --domain YOUR.GCORE.DOMAIN \\
      --protos ws,xhttp,hu,vmess,trojan \\
      --server-ip 203.0.113.10 --direct reality,xhttp-reality,tcp,vmess-tcp \\
      --reality-pbk REALITY-PUBLIC-KEY --reality-sid 0123456789abcdef \\
      --trojan-pass TROJAN-PASSWORD-1 \\
      --wg-client-priv WG-CLIENT-PRIVATE --wg-server-pub WG-SERVER-PUBLIC --wg-addr 10.66.0.2
"""
import argparse, base64, csv, json, urllib.parse as up

CDN_PATHS = {"ws": "vless-ws", "xhttp": "vless-xhttp", "hu": "vless-hu", "vmess": "vmess-ws", "trojan": "trojan-ws"}


def q(d):
    return up.urlencode({k: v for k, v in d.items() if v not in (None, "")})


def cdn_link(kind, a, label, addr, dom, port):
    path = f"/{a.secret}/{CDN_PATHS.get(kind, '')}"
    tag = up.quote(f"{label} {kind.upper()}")
    if kind == "ws":
        return f"vless://{a.uuid}@{addr}:{port}?" + q({"encryption": "none", "security": "tls", "sni": dom, "fp": "chrome", "alpn": "http/1.1", "type": "ws", "host": dom, "path": path}) + "#" + tag
    if kind == "xhttp":
        return f"vless://{a.uuid}@{addr}:{port}?" + q({"encryption": "none", "security": "tls", "sni": dom, "fp": "chrome", "alpn": "h2,http/1.1", "type": "xhttp", "host": dom, "path": path, "mode": "packet-up"}) + "#" + tag
    if kind == "hu":
        return f"vless://{a.uuid}@{addr}:{port}?" + q({"encryption": "none", "security": "tls", "sni": dom, "fp": "chrome", "alpn": "http/1.1", "type": "httpupgrade", "host": dom, "path": path}) + "#" + tag
    if kind == "grpc":
        return f"vless://{a.uuid}@{addr}:{port}?" + q({"encryption": "none", "security": "tls", "sni": dom, "fp": "chrome", "alpn": "h2", "type": "grpc", "serviceName": f"{a.secret}-grpc", "mode": "gun"}) + "#" + tag
    if kind == "vmess":
        j = {"v": "2", "ps": f"{label} VMESS", "add": addr, "port": str(port), "id": a.uuid, "aid": "0", "scy": "auto", "net": "ws", "type": "none", "host": dom, "path": path, "tls": "tls", "sni": dom, "alpn": "http/1.1", "fp": "chrome"}
        return "vmess://" + base64.b64encode(json.dumps(j, ensure_ascii=False).encode()).decode()
    if kind == "trojan":
        return f"trojan://{up.quote(a.trojan_pass, safe='')}@{addr}:{port}?" + q({"security": "tls", "sni": dom, "fp": "chrome", "alpn": "http/1.1", "type": "ws", "host": dom, "path": path}) + "#" + tag
    raise SystemExit(f"unknown CDN protocol: {kind}")


def direct_link(kind, a):
    ip = a.server_ip
    tag = up.quote(f"Direct {kind}")
    if kind == "reality":
        return f"vless://{a.uuid}@{ip}:8443?" + q({"encryption": "none", "flow": "xtls-rprx-vision", "security": "reality", "sni": a.reality_sni, "fp": "chrome", "pbk": a.reality_pbk, "sid": a.reality_sid, "type": "tcp"}) + "#" + tag
    if kind == "xhttp-reality":
        return f"vless://{a.uuid}@{ip}:2053?" + q({"encryption": "none", "security": "reality", "sni": a.reality_sni, "fp": "chrome", "pbk": a.reality_pbk, "sid": a.reality_sid, "type": "xhttp", "path": f"/{a.secret}/xr", "mode": "auto"}) + "#" + tag
    if kind == "tcp":
        return f"vless://{a.uuid}@{ip}:20001?" + q({"encryption": "none", "security": "none", "type": "tcp"}) + "#" + tag
    if kind == "tcp-http":
        return f"vless://{a.uuid}@{ip}:20002?" + q({"encryption": "none", "security": "none", "type": "tcp", "headerType": "http", "host": "www.speedtest.net", "path": "/"}) + "#" + tag
    if kind == "vmess-tcp":
        j = {"v": "2", "ps": "Direct vmess-tcp", "add": ip, "port": "20003", "id": a.uuid, "aid": "0", "scy": "auto", "net": "tcp", "type": "none", "host": "", "path": "", "tls": ""}
        return "vmess://" + base64.b64encode(json.dumps(j).encode()).decode()
    if kind == "wireguard":
        return f"wireguard://{up.quote(a.wg_client_priv, safe='')}@{ip}:51820?" + q({"address": a.wg_addr + "/32", "publickey": a.wg_server_pub, "mtu": "1420"}) + "#" + tag
    raise SystemExit(f"unknown direct protocol: {kind}")


def main():
    ap = argparse.ArgumentParser(description="Gcore-tunnel multi-protocol link maker")
    ap.add_argument("--uuid", required=True)
    ap.add_argument("--secret", required=True, help="SECRETPATH بدون اسلش")
    ap.add_argument("--csv", help="فایل نودها: label,address,domain,port")
    ap.add_argument("--domain", help="دامنه جی‌کور؛ جای YOUR.GCORE.DOMAIN در CSV")
    ap.add_argument("--protos", default="ws,xhttp", help="ws,xhttp,hu,vmess,trojan,grpc")
    ap.add_argument("--server-ip", default="")
    ap.add_argument("--direct", default="", help="reality,xhttp-reality,tcp,tcp-http,vmess-tcp,wireguard")
    ap.add_argument("--reality-pbk", default="")
    ap.add_argument("--reality-sid", default="")
    ap.add_argument("--reality-sni", default="www.microsoft.com")
    ap.add_argument("--trojan-pass", default="")
    ap.add_argument("--wg-client-priv", default="")
    ap.add_argument("--wg-server-pub", default="")
    ap.add_argument("--wg-addr", default="10.66.0.2")
    a = ap.parse_args()

    kinds = [k.strip() for k in a.protos.split(",") if k.strip()]
    if a.csv:
        rows = list(csv.DictReader(open(a.csv, encoding="utf-8")))
        if a.domain:
            rows.insert(0, {"label": "Gcore", "address": a.domain, "domain": a.domain, "port": "443"})
        for r in rows:
            dom = a.domain if (a.domain and r["domain"] == "YOUR.GCORE.DOMAIN") else r["domain"]
            for k in kinds:
                if k == "trojan" and not a.trojan_pass:
                    continue
                print(cdn_link(k, a, r["label"], r["address"], dom, r.get("port") or 443))
    if a.server_ip:
        for k in [k.strip() for k in a.direct.split(",") if k.strip()]:
            print(direct_link(k, a))


if __name__ == "__main__":
    main()
