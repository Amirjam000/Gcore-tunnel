#!/usr/bin/env bash
# Gcore-tunnel — by Amirjam000 (https://github.com/Amirjam000) — MIT
# Speed tuning for the tunnel server (run once as root): BBR + fq, bigger TCP
# buffers, TCP Fast Open, more open files. Safe to run again.
#   sudo bash server/tune.sh
set -e
cat > /etc/sysctl.d/99-gcore-tunnel.conf <<'EOF'
net.core.default_qdisc = fq
net.ipv4.tcp_congestion_control = bbr
net.ipv4.tcp_fastopen = 3
net.core.rmem_max = 67108864
net.core.wmem_max = 67108864
net.ipv4.tcp_rmem = 4096 87380 33554432
net.ipv4.tcp_wmem = 4096 65536 33554432
net.ipv4.tcp_mtu_probing = 1
net.ipv4.tcp_slow_start_after_idle = 0
net.ipv4.tcp_notsent_lowat = 16384
net.core.somaxconn = 4096
net.ipv4.ip_local_port_range = 10240 65000
net.ipv4.ip_forward = 1
EOF
sysctl --system >/dev/null || echo "warning: some sysctl keys were refused (container/VPS kernel?)"
mkdir -p /etc/systemd/system/xray.service.d
cat > /etc/systemd/system/xray.service.d/limits.conf <<'EOF'
[Service]
LimitNOFILE=1048576
EOF
systemctl daemon-reload
echo "congestion control: $(sysctl -n net.ipv4.tcp_congestion_control), qdisc: $(sysctl -n net.core.default_qdisc)"
echo "restart xray to apply the file limit:  systemctl restart xray"
