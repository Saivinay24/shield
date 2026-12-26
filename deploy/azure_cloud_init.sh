#!/bin/bash
# Hosted Shield on a fresh Ubuntu server: public repo, one process, HTTPS by Caddy. No keys needed.
set -x
exec > /var/log/shield-setup.log 2>&1
export DEBIAN_FRONTEND=noninteractive
fallocate -l 2G /swapfile && chmod 600 /swapfile && mkswap /swapfile && swapon /swapfile
apt-get update && apt-get install -y git curl ca-certificates caddy
useradd -m -s /bin/bash shield
sudo -iu shield bash -c 'curl -LsSf https://astral.sh/uv/install.sh | sh && git clone --depth 1 https://github.com/Saivinay24/shield.git ~/app && cd ~/app && ~/.local/bin/uv sync --frozen --no-dev --extra hosted'
cat > /etc/systemd/system/shield.service <<'EOF'
[Unit]
After=network-online.target
[Service]
User=shield
WorkingDirectory=/home/shield/app
Environment=SHIELD_PORT=8410
Environment=SHIELD_PUBLIC_URL=https://shield-demo.centralindia.cloudapp.azure.com
ExecStart=/home/shield/.local/bin/uv run --no-sync shield-hosted
Restart=always
[Install]
WantedBy=multi-user.target
EOF
printf 'shield-demo.centralindia.cloudapp.azure.com {\n  encode gzip\n  reverse_proxy 127.0.0.1:8410\n}\n' > /etc/caddy/Caddyfile
systemctl daemon-reload && systemctl enable --now shield && systemctl restart caddy
