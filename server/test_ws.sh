#!/usr/bin/env bash
# تست سریع: باید "101" بده. اول مستقیم روی سرور، بعد از طریق دامنه Gcore، بعد روی یه آی‌پی edge.
# usage: ./test_ws.sh YOUR.GCORE.DOMAIN /SECRETPATH/e000 [EDGE_IP]   (or /SECRETPATH/vless-ws, vmess-ws, trojan-ws, vless-hu)
DOM=$1; P=$2; IP=$3
KEY=$(head -c16 /dev/urandom | base64)
RES=""; [ -n "$IP" ] && RES="--resolve $DOM:443:$IP"
curl -s -o /dev/null -w "%{http_code}\n" --http1.1 -m 10 $RES \
  -H "Connection: Upgrade" -H "Upgrade: websocket" \
  -H "Sec-WebSocket-Version: 13" -H "Sec-WebSocket-Key: $KEY" \
  "https://$DOM$P"
