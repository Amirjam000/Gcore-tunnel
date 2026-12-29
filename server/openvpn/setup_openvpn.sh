#!/usr/bin/env bash
# Gcore-tunnel — by Amirjam000 (https://github.com/Amirjam000) — MIT
# Direct OpenVPN server (NOT through Gcore: a CDN only carries HTTP).
# Ubuntu/Debian, run as root. Makes a server (default UDP 1194) and one
# client profile.
#   sudo bash setup_openvpn.sh [PORT] [PROTO] [CLIENT_NAME]
#   e.g. sudo bash setup_openvpn.sh 1194 udp user1
# Add more clients later:  sudo bash setup_openvpn.sh add user2
# Note: plain OpenVPN is easy for DPI to spot inside Iran; keep it as a
# fallback, not as the main link.
set -euo pipefail
DIR=/etc/openvpn/server
PKI=/etc/openvpn/easy-rsa
OUT=/root/ovpn-clients

make_client() {
  local name=$1
  cd "$PKI"
  [ -f "pki/issued/$name.crt" ] || EASYRSA_BATCH=1 ./easyrsa build-client-full "$name" nopass >/dev/null
  local port proto ip
  port=$(awk '/^port /{print $2}' $DIR/server.conf)
  proto=$(awk '/^proto /{print $2}' $DIR/server.conf | sed 's/-server//; s/6$//')
  ip=$(curl -4 -s -m 10 https://api.ipify.org || hostname -I | awk '{print $1}')
  mkdir -p "$OUT"
  {
    echo "client"; echo "dev tun"; echo "proto $proto"; echo "remote $ip $port"
    echo "resolv-retry infinite"; echo "nobind"; echo "persist-key"; echo "persist-tun"
    echo "remote-cert-tls server"; echo "cipher AES-128-GCM"; echo "data-ciphers AES-128-GCM:CHACHA20-POLY1305"
    echo "auth SHA256"; echo "verb 3"
    echo "<ca>"; cat pki/ca.crt; echo "</ca>"
    echo "<cert>"; sed -n '/BEGIN CERTIFICATE/,/END CERTIFICATE/p' "pki/issued/$name.crt"; echo "</cert>"
    echo "<key>"; cat "pki/private/$name.key"; echo "</key>"
    echo "<tls-crypt>"; cat $DIR/tc.key; echo "</tls-crypt>"
  } > "$OUT/$name.ovpn"
  chmod 600 "$OUT/$name.ovpn"
  echo "client profile: $OUT/$name.ovpn"
}

if [ "${1:-}" = "add" ]; then make_client "${2:?client name}"; exit 0; fi

PORT=${1:-1194}; PROTO=${2:-udp}; CLIENT=${3:-user1}
apt-get update -qq
DEBIAN_FRONTEND=noninteractive apt-get install -y -qq openvpn easy-rsa iptables curl >/dev/null
mkdir -p "$PKI"; cp -rn /usr/share/easy-rsa/* "$PKI"/
cd "$PKI"
if [ ! -f pki/ca.crt ]; then
  ./easyrsa --batch init-pki >/dev/null
  EASYRSA_BATCH=1 EASYRSA_REQ_CN=gcore-tunnel-ca ./easyrsa build-ca nopass >/dev/null
  EASYRSA_BATCH=1 ./easyrsa build-server-full server nopass >/dev/null
fi
mkdir -p $DIR
cp pki/ca.crt pki/issued/server.crt pki/private/server.key $DIR/
[ -f $DIR/tc.key ] || openvpn --genkey secret $DIR/tc.key
IFACE=$(ip -4 route show default | awk '{print $5; exit}')
cat > $DIR/server.conf <<EOF
port $PORT
proto $PROTO
dev tun
ca ca.crt
cert server.crt
key server.key
dh none
ecdh-curve prime256v1
tls-crypt tc.key
topology subnet
server 10.88.0.0 255.255.255.0
push "redirect-gateway def1 bypass-dhcp"
push "dhcp-option DNS 1.1.1.1"
push "dhcp-option DNS 8.8.8.8"
keepalive 10 60
cipher AES-128-GCM
data-ciphers AES-128-GCM:CHACHA20-POLY1305
auth SHA256
persist-key
persist-tun
sndbuf 0
rcvbuf 0
verb 3
EOF
echo 'net.ipv4.ip_forward = 1' > /etc/sysctl.d/99-openvpn-forward.conf
sysctl --system >/dev/null 2>&1 || sysctl -w net.ipv4.ip_forward=1 >/dev/null || true
iptables -t nat -C POSTROUTING -s 10.88.0.0/24 -o "$IFACE" -j MASQUERADE 2>/dev/null || \
  iptables -t nat -A POSTROUTING -s 10.88.0.0/24 -o "$IFACE" -j MASQUERADE
# keep the NAT rule after reboot
cat > /etc/systemd/system/gcore-ovpn-nat.service <<EOF
[Unit]
Description=NAT for OpenVPN clients
After=network-online.target
[Service]
Type=oneshot
ExecStart=/bin/sh -c 'iptables -t nat -C POSTROUTING -s 10.88.0.0/24 -o $IFACE -j MASQUERADE || iptables -t nat -A POSTROUTING -s 10.88.0.0/24 -o $IFACE -j MASQUERADE'
RemainAfterExit=yes
[Install]
WantedBy=multi-user.target
EOF
systemctl daemon-reload
systemctl enable --now gcore-ovpn-nat.service >/dev/null
systemctl enable --now openvpn-server@server >/dev/null
make_client "$CLIENT"
echo "OpenVPN server: $PROTO/$PORT (open this port in your firewall / security group)"
