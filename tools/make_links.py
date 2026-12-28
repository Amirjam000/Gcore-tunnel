#!/usr/bin/env python3
# Gcore-tunnel — by Amirjam000 (https://github.com/Amirjam000) — MIT
"""ساخت لینک‌های vless برای یک کاربر از روی فایل CSV نودها (label,address,domain,port).
usage: python3 make_links.py USER-UUID /SECRETPATH/e000 ../edges/gcore_edges_neighbors.csv [YOUR.GCORE.DOMAIN]
اگه دامنه چهارم رو بدی، به‌جای YOUR.GCORE.DOMAIN داخل CSV گذاشته میشه."""
import csv, sys, urllib.parse as up
uuid, path, fn = sys.argv[1], sys.argv[2], sys.argv[3]
dom_override = sys.argv[4] if len(sys.argv) > 4 else None
rows = list(csv.DictReader(open(fn, encoding="utf-8")))
if dom_override:
    rows.insert(0, {"label": "Gcore", "address": dom_override, "domain": dom_override, "port": "443"})
for r in rows:
    dom = dom_override if (dom_override and r["domain"] == "YOUR.GCORE.DOMAIN") else r["domain"]
    q = {"encryption": "none", "security": "tls", "sni": dom, "fp": "chrome", "alpn": "http/1.1",
         "type": "ws", "host": dom, "path": path}
    print(f"vless://{uuid}@{r['address']}:{r.get('port') or 443}?{up.urlencode(q)}#{up.quote(r['label'])}")
