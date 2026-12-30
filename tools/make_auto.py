#!/usr/bin/env python3
# Gcore-tunnel — by Amirjam000 (https://github.com/Amirjam000) — MIT
"""Build an "Auto" Xray config: every VLESS/Trojan/VMess-over-WS/HU link you give it
becomes one member of a balancer, and Xray keeps using the healthiest, fastest
route (leastLoad + burstObservatory, checked every minute).

  python3 tools/make_auto.py links.txt > auto.json             # one Auto config
  python3 tools/make_auto.py links.txt --name "🇩🇪 Germany Auto" --only ws > auto.json
  python3 tools/make_auto.py links.txt --array > sub.json        # JSON-array subscription

links.txt = one link per line (e.g. /root/gcore-links.txt from server/setup.sh).
Import in v2rayNG: + -> Import config from clipboard/file (or add sub.json's URL as a subscription).
"""
import argparse, base64, json, sys, urllib.parse as up

FPS = ("chrome", "safari", "edge")


def outbound(link, i):
    if link.startswith("vmess://"):
        j = json.loads(base64.b64decode(link[8:] + "==="))
        net = j.get("net", "ws")
        ss = {"network": net}
        if j.get("tls") == "tls":
            ss["security"] = "tls"
            ss["tlsSettings"] = {"serverName": j.get("sni") or j.get("host"), "fingerprint": FPS[i % 3], "alpn": ["http/1.1"]}
        if net == "ws":
            ss["wsSettings"] = {"path": j.get("path", "/"), "host": j.get("host", "")}
        return {"protocol": "vmess", "settings": {"address": j["add"], "port": int(j["port"]), "id": j["id"], "security": "auto"}, "streamSettings": ss}, net
    u = up.urlsplit(link)
    q = {k: v[0] for k, v in up.parse_qs(u.query).items()}
    net = q.get("type", "tcp")
    if net not in ("ws", "httpupgrade", "xhttp", "grpc") or q.get("security") != "tls":
        return None, net
    sni = q.get("sni") or q.get("host")
    ss = {"network": net, "security": "tls",
          "tlsSettings": {"serverName": sni, "fingerprint": FPS[i % 3], "alpn": q.get("alpn", "http/1.1").split(",")}}
    if net == "ws":
        ss["wsSettings"] = {"path": q.get("path", "/"), "host": q.get("host", sni)}
    elif net == "httpupgrade":
        ss["httpupgradeSettings"] = {"path": q.get("path", "/"), "host": q.get("host", sni)}
    elif net == "xhttp":
        ss["xhttpSettings"] = {"path": q.get("path", "/"), "host": q.get("host", sni), "mode": q.get("mode", "packet-up")}
    else:
        ss["grpcSettings"] = {"serviceName": q.get("serviceName", "")}
    if u.scheme == "trojan":
        return {"protocol": "trojan", "settings": {"address": u.hostname, "port": u.port or 443, "password": up.unquote(u.username)}, "streamSettings": ss}, net
    return {"protocol": "vless", "settings": {"address": u.hostname, "port": u.port or 443, "id": u.username, "encryption": "none"}, "streamSettings": ss}, net


def build(links, name, frag=True):
    outs = []
    for l in links:
        o, net = outbound(l, len(outs))
        if o:
            o["tag"] = f"lb-{len(outs):02d}"
            outs.append(o)
            if frag and net in ("ws", "httpupgrade"):
                # TLS ClientHello fragment copy (PattNG/patterniha style) for disrupted networks
                f = json.loads(json.dumps(o))
                f["tag"] = f"lb-{len(outs):02d}"
                f["streamSettings"]["sockopt"] = {"dialerProxy": "frag"}
                outs.append(f)
    if not outs:
        sys.exit("no usable CDN links (need ws/httpupgrade/xhttp/grpc with tls)")
    return {"remarks": name,
            "log": {"loglevel": "warning"},
            "dns": {"servers": ["1.1.1.1", "8.8.8.8"], "queryStrategy": "UseIPv4"},
            "inbounds": [{"tag": "socks", "port": 10808, "listen": "127.0.0.1", "protocol": "socks", "settings": {"udp": True},
                          "sniffing": {"enabled": True, "destOverride": ["http", "tls"]}},
                         {"tag": "http", "port": 10809, "listen": "127.0.0.1", "protocol": "http"}],
            "outbounds": outs + [{"tag": "frag", "protocol": "freedom", "settings": {"fragment": {"packets": "tlshello", "length": "50-100", "interval": "10-20"}}},
                                 {"tag": "direct", "protocol": "freedom"}, {"tag": "block", "protocol": "blackhole"}],
            "policy": {"levels": {"0": {"handshake": 8, "connIdle": 300, "uplinkOnly": 2, "downlinkOnly": 5}}},
            "burstObservatory": {"subjectSelector": ["lb-"], "pingConfig": {"destination": "https://www.gstatic.com/generate_204",
                                 "interval": "90s", "connectivity": "", "timeout": "5s", "sampling": 2}},
            "routing": {"domainStrategy": "AsIs",
                        "balancers": [{"tag": "best", "selector": ["lb-"], "fallbackTag": "lb-00",
                                       "strategy": {"type": "leastLoad", "settings": {"expected": 1, "maxRTT": "2000ms", "tolerance": 0.3}}}],
                        "rules": [{"type": "field", "network": "udp", "port": "443", "outboundTag": "block"},
                                  {"type": "field", "ip": ["geoip:private"], "outboundTag": "direct"},
                                  {"type": "field", "network": "tcp,udp", "balancerTag": "best"}]}}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("links", help="file with one link per line (- for stdin)")
    ap.add_argument("--name", default="⚡ Gcore Auto")
    ap.add_argument("--only", help="comma list of transports to keep: ws,httpupgrade,xhttp,grpc")
    ap.add_argument("--array", action="store_true", help="wrap in a JSON array (subscription format)")
    ap.add_argument("--no-fragment", action="store_true", help="skip the TLS-fragment copies of ws/hu links")
    a = ap.parse_args()
    txt = sys.stdin.read() if a.links == "-" else open(a.links).read()
    links = [l.strip() for l in txt.split() if "://" in l]
    if a.only:
        keep = set(a.only.split(","))
        links = [l for l in links if outbound(l, 0)[1] in keep]
    cfg = build(links, a.name, frag=not a.no_fragment)
    json.dump([cfg] if a.array else cfg, sys.stdout, ensure_ascii=False, indent=1)
    print()


if __name__ == "__main__":
    main()
