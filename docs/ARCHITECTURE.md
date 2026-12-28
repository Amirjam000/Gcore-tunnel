# Architecture

```
┌────────┐  TLS, SNI=cdn.example.com   ┌────────────┐  HTTPS (origin 443)  ┌──────────────┐  WS (plain)  ┌───────────────────┐
│ client │ ──────────────────────────▶ │ Gcore edge │ ───────────────────▶ │ nginx :443   │ ───────────▶ │ xray 127.0.0.1:61000 │──▶ internet
└────────┘  WS upgrade, path /S/e000   └────────────┘  WebSockets enabled  │ location /S/ │              │ VLESS, ws, no TLS  │
                                                                           └──────────────┘              └───────────────────┘
```

| Setting | Why |
|---|---|
| Client `address` = edge IP or the domain | The IP decides which PoP the client enters; the domain lets DNS pick one. |
| `sni` / `host` = your Gcore domain | Gcore routes by hostname; the certificate is issued for it. |
| `alpn=http/1.1` | WebSocket upgrade needs HTTP/1.1 (no h2). |
| `fp=chrome` | A browser-like TLS fingerprint is less likely to be throttled. |
| Origin protocol HTTPS :443 | Traffic between Gcore and your server stays encrypted, and nginx already listens there. |
| Caching off | A tunnel must never be cached. |
| WebSockets on | Without it Gcore answers the upgrade with an error instead of 101. |
| Xray inbound on 127.0.0.1 only | Only nginx can reach it; nothing new is exposed on the server IP. |
| Random path prefix | Hides the tunnel from scanners; anything else on the domain gets nginx's normal response. |
| Path `eNNN` → port `61NNN` | One regex serves many exits/inbounds on the same server. |

## Edge selection
Gcore publishes its edge addresses at `https://api.gcore.com/cdn/public-ip-list`. `tools/gcore_edge_scan.py` downloads that list, geolocates it (ip-api.com batch), keeps the countries you ask for, and opens a real TLS + WebSocket handshake to each IP with your SNI and path. A `101 Switching Protocols` reply means that edge will carry the tunnel. Results are sorted by handshake time. Run it from the users' network: an edge that works from a datacenter may be blocked or slow on a mobile ISP, and the other way round.
