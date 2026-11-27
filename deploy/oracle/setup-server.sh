#!/usr/bin/env bash
# One-time setup of a fresh Oracle Cloud Ubuntu server for Khurakh.
# Run it on the server, as the default "ubuntu" user, in two passes:
#
#   bash setup-server.sh            # pass 1: install Docker, open ports, make a deploy key
#   (add the printed key to GitHub as a read-only Deploy key)
#   bash setup-server.sh            # pass 2: clone the repo, write settings, start the app
#
# Safe to run again: finished steps are skipped.
set -euo pipefail

REPO="git@github.com:Akshit172005/Khurakh.git"
APP_DIR="$HOME/Khurakh"
KEY="$HOME/.ssh/khurakh_deploy"

say() { printf '\n\033[1;32m==> %s\033[0m\n' "$*"; }

# ---------- 1. Docker, git, firewall ----------
if ! command -v docker >/dev/null; then
  say "Installing Docker and git"
  sudo apt-get update -y
  sudo DEBIAN_FRONTEND=noninteractive apt-get install -y docker.io docker-compose-v2 git iptables-persistent
  sudo systemctl enable --now docker
  sudo usermod -aG docker "$USER"
fi

for port in 80 443; do
  rule=(INPUT -m state --state NEW -p tcp --dport "$port" -j ACCEPT)
  if ! sudo iptables -C "${rule[@]}" 2>/dev/null; then
    say "Opening port $port in the server firewall"
    # Oracle's Ubuntu images reject web traffic by default: add the rule
    # just before their REJECT rule (or at the end if there is none).
    reject_line=$(sudo iptables -L INPUT --line-numbers | awk '/REJECT/ {print $1; exit}')
    if [ -n "$reject_line" ]; then
      sudo iptables -I INPUT "$reject_line" "${rule[@]:1}"
    else
      sudo iptables -A "${rule[@]}"
    fi
  fi
done
sudo netfilter-persistent save >/dev/null

# ---------- 2. Read-only deploy key for the private GitHub repo ----------
if [ ! -f "$KEY" ]; then
  say "Creating a deploy key"
  mkdir -p "$HOME/.ssh" && chmod 700 "$HOME/.ssh"
  ssh-keygen -t ed25519 -N "" -C "khurakh-oracle-server" -f "$KEY" >/dev/null
  cat >> "$HOME/.ssh/config" <<EOF
Host github.com
  IdentityFile $KEY
  IdentitiesOnly yes
EOF
  chmod 600 "$HOME/.ssh/config"
  ssh-keyscan -H github.com >> "$HOME/.ssh/known_hosts" 2>/dev/null
fi

# "ssh -T git@github.com" exits with 1 even when the key works, so read its message.
github_check=$(ssh -o BatchMode=yes -T git@github.com 2>&1 || true)
if ! grep -q "successfully authenticated" <<<"$github_check"; then
  say "Add this key to GitHub, then run this script again"
  echo "GitHub repo -> Settings -> Deploy keys -> Add deploy key"
  echo "Title: oracle-server     Allow write access: leave UNTICKED"
  echo
  cat "$KEY.pub"
  echo
  exit 0
fi

# ---------- 3. Code and settings ----------
if [ ! -d "$APP_DIR/.git" ]; then
  say "Downloading Khurakh"
  git clone --depth 1 "$REPO" "$APP_DIR"
fi
cd "$APP_DIR"

if [ ! -f backend/.env ]; then
  say "Creating backend/.env"
  read -r -s -p "Paste your Groq API key (input hidden): " GROQ_KEY; echo
  umask 077
  cat > backend/.env <<EOF
GROQ_API_KEY=$GROQ_KEY
GROQ_MODEL=openai/gpt-oss-120b
DATASET_FILE=../datasets/medicines.csv.gz
ENABLE_DOCS=0
KHURAKH_DEBUG=0
EOF
fi

if [ ! -f deploy/oracle/.env ]; then
  read -r -p "Your domain (e.g. khurakh.duckdns.org): " DOMAIN
  echo "DOMAIN=$DOMAIN" > deploy/oracle/.env
fi

# ---------- 4. Build and start ----------
say "Building and starting Khurakh (the first build takes 10-20 minutes)"
sudo docker compose -f deploy/oracle/docker-compose.yml up -d --build
say "Done. Check: sudo docker compose -f deploy/oracle/docker-compose.yml logs -f app"
echo "Then open https://$(cut -d= -f2 deploy/oracle/.env)"
