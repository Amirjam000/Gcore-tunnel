#!/usr/bin/env bash
# Gcore-tunnel — by Amirjam000 (https://github.com/Amirjam000) — MIT
# Fills the templates with fresh secrets and installs them:
#   - Xray config   -> /usr/local/etc/xray/config.json  (backup kept)
#   - nginx files   -> /etc/nginx/snippets/gcore-upgrade.conf, gcore-locations.conf
#   - speed file    -> /var/www/gcore-speed.bin
#   - your values   -> /root/gcore-tunnel.env  (keep it private)
# Then prints the client links.
#
#   sudo bash server/setup.sh YOUR.GCORE.DOMAIN [SERVER_IP]
#
# Needs: xray (official install script), nginx, python3, openssl.
set -euo pipefail
DOMAIN=${1:?usage: setup.sh YOUR.GCORE.DOMAIN [SERVER_IP]}
SERVER_IP=${2:-$(curl -4 -s -m 10 https://api.ipify.org || true)}
HERE=$(cd "$(dirname "$0")" && pwd)
ROOT=$(cd "$HERE/.." && pwd)
XRAY=${XRAY:-$(command -v xray || echo /usr/local/bin/xray)}
XCONF=${XCONF:-/usr/local/etc/xray/config.json}
NGX=${NGX:-/etc/nginx/snippets}
ENVF=${ENVF:-/root/gcore-tunnel.env}
SPEEDF=${SPEEDF:-/var/www/gcore-speed.bin}
LINKS=${LINKS:-/root/gcore-links.txt}
TMPC=$(mktemp --suffix=.json)

[ -x "$XRAY" ] || { echo "xray not found. Install it first:"; echo '  bash -c "$(curl -L https://github.com/XTLS/Xray-install/raw/main/install-release.sh)" @ install'; exit 1; }

if [ -f "$ENVF" ]; then
  echo "reusing values from $ENVF"; . "$ENVF"
else
  UUID=$("$XRAY" uuid)
  SECRET=$(openssl rand -hex 6)
  TROJAN=$(openssl rand -hex 16)
  SID=$(openssl rand -hex 8)
  R=$("$XRAY" x25519); R_PRIV=$(echo "$R" | awk -F': ' '/^Private/{print $2}'); R_PUB=$(echo "$R" | awk -F': ' '/Public/{print $2}')
  W1=$("$XRAY" wg); WG_S_PRIV=$(echo "$W1" | awk -F': ' '/^Private/{print $2}'); WG_S_PUB=$(echo "$W1" | awk -F': ' '/Public/{print $2}')
  W2=$("$XRAY" wg); WG_C_PRIV=$(echo "$W2" | awk -F': ' '/^Private/{print $2}'); WG_C_PUB=$(echo "$W2" | awk -F': ' '/Public/{print $2}')
  umask 077
  cat > "$ENVF" <<EOF
DOMAIN=$DOMAIN
SERVER_IP=$SERVER_IP
UUID=$UUID
SECRET=$SECRET
TROJAN=$TROJAN
SID=$SID
R_PRIV=$R_PRIV
R_PUB=$R_PUB
WG_S_PRIV=$WG_S_PRIV
WG_S_PUB=$WG_S_PUB
WG_C_PRIV=$WG_C_PRIV
WG_C_PUB=$WG_C_PUB
EOF
fi

# Xray config
python3 - "$ROOT/server/xray-server.json" "$TMPC" <<EOF
import json, sys
t = open(sys.argv[1]).read()
for a, b in {"USER-UUID-1": "$UUID", "SECRETPATH": "$SECRET", "TROJAN-PASSWORD-1": "$TROJAN",
             "REALITY-PRIVATE-KEY": "$R_PRIV", "WG-SERVER-PRIVATE-KEY": "$WG_S_PRIV",
             "WG-CLIENT-PUBLIC-KEY": "$WG_C_PUB", "0123456789abcdef": "$SID"}.items():
    t = t.replace(a, b)
json.loads(t)
open(sys.argv[2], "w").write(t)
EOF
"$XRAY" run -test -c "$TMPC" >/dev/null 2>&1 || { echo "xray config test failed:"; "$XRAY" run -test -c "$TMPC" | tail -3; exit 1; }
mkdir -p "$(dirname "$XCONF")"
[ -f "$XCONF" ] && cp -a "$XCONF" "$XCONF.bak.$(date +%Y%m%d-%H%M%S)"
mv "$TMPC" "$XCONF"; chmod 644 "$XCONF"

# nginx files
mkdir -p "$NGX"
sed '/^# copy to/d' "$ROOT/server/nginx-snippet-upgrade.conf" > "$NGX/gcore-upgrade.conf"
sed "s#SECRETPATH#$SECRET#g" "$ROOT/server/nginx-location.conf" > "$NGX/gcore-locations.conf"
mkdir -p "$(dirname "$SPEEDF")"; [ -f "$SPEEDF" ] || head -c 2000000 /dev/urandom > "$SPEEDF"

echo
echo "== done =="
echo "1) In your nginx 443 server block add:   include $NGX/gcore-locations.conf;"
echo "   (for gRPC also add:  http2 on;)   then:  nginx -t && systemctl reload nginx && systemctl restart xray"
echo "2) Test:  bash $ROOT/server/test_ws.sh $DOMAIN /$SECRET/vless-ws     # expect 101"
echo "3) Your links:"
python3 "$ROOT/tools/make_links.py" --uuid "$UUID" --secret "$SECRET" \
  --csv "$ROOT/edges/gcore_edges_neighbors.csv" --domain "$DOMAIN" \
  --protos ws,xhttp,hu,vmess,trojan --trojan-pass "$TROJAN" \
  --server-ip "$SERVER_IP" --direct reality,xhttp-reality,vmess-tcp,wireguard \
  --reality-pbk "$R_PUB" --reality-sid "$SID" \
  --wg-client-priv "$WG_C_PRIV" --wg-server-pub "$WG_S_PUB" --wg-addr 10.66.0.2 > "$LINKS"
chmod 600 "$LINKS"
echo "   saved to $LINKS ($(wc -l < "$LINKS") links). First one:"
head -1 "$LINKS"
