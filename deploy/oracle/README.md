# Deploying Khurakh on Oracle Cloud "Always Free"

Khurakh can run on a free Oracle Cloud server. Once set up, each deploy
(started from the Actions tab, or on every push to `main` if you turn that
on in step 6) works like this:

```
push to main → GitHub Action logs into the server over SSH
             → git pull → docker compose up --build → health check
             → live at https://<your-domain> (free HTTPS via Caddy)
```

Cost: ₹0. Oracle asks for a card to verify you, but Always Free resources
are not charged. Time: about 1 hour the first time (plus a 10–20 minute build).

Files in this folder:

| File | What it does |
|---|---|
| `Dockerfile` | Builds the app (CPU-only PyTorch, OCR model included, no secrets) |
| `docker-compose.yml` | Runs the app plus Caddy, which handles HTTPS |
| `Caddyfile` | Gets a free certificate for your domain and forwards visitors to the app |
| `setup-server.sh` | One-time server setup: Docker, firewall, deploy key, first start |
| `../../.github/workflows/deploy-oracle.yml` | Redeploys from the Actions tab (manual) |

---

## 1. Create the Oracle Cloud account

1. Sign up at https://www.oracle.com/cloud/free/.
2. **Home region:** pick one in India (e.g. *India West (Mumbai)* or
   *India South (Hyderabad)*). It can't be changed later, and free servers
   can only be created in it.
3. Verify with your card. Always Free resources cost nothing.

## 2. Create the server

Console → **Compute → Instances → Create instance**:

| Setting | Choose |
|---|---|
| Name | `khurakh` |
| Image | **Canonical Ubuntu 24.04** |
| Shape | **Ampere → VM.Standard.A1.Flex**, 2 OCPUs and 12 GB memory (Always Free allows up to 4 OCPUs / 24 GB in total) |
| Networking | Create a new virtual cloud network with a **public subnet**; **assign a public IPv4 address** |
| SSH keys | **Generate a key pair for me → Save private key** (keep this file safe; you need it twice below) |
| Boot volume | Default (about 50 GB) is enough |

Click **Create**. When it says *Running*, copy its **Public IP address**.

> "Out of capacity for shape VM.Standard.A1.Flex": free ARM servers are popular.
> Try another *availability domain* on the same page, or try again later.

## 3. Open the web ports in Oracle's network firewall

Instance page → **Virtual cloud network** link → **Security** (or *Security
Lists*) → **Default Security List** → **Add Ingress Rules**, twice:

| Source CIDR | IP protocol | Destination port |
|---|---|---|
| `0.0.0.0/0` | TCP | `80` |
| `0.0.0.0/0` | TCP | `443` |

(The server's own firewall is opened by `setup-server.sh`; both are needed.)

## 4. Get a free domain

**Free:** https://www.duckdns.org → sign in with GitHub → add the subdomain
`khurakh` (or any free name) → set **current ip** to the server's public IP →
**update ip**. Your domain is then `khurakh.duckdns.org`.

**Your own name:** if you have a domain (e.g. free for a year from the GitHub
Student Developer Pack), add an **A record** pointing to the server's public IP.

## 5. Set up the server

On your laptop, in PowerShell, from the Khurakh folder. Replace `KEY` with
the path of the private key you saved and `IP` with the public IP.

Windows refuses keys that other users can read; fix the file's permissions once:

```powershell
icacls KEY /inheritance:r /grant:r "$($env:USERNAME):R"
```

Copy the setup script to the server and log in:

```powershell
scp -i KEY deploy\oracle\setup-server.sh ubuntu@IP:~/
ssh -i KEY ubuntu@IP
```

On the server:

```bash
bash setup-server.sh
```

The first run installs Docker, opens the firewall and prints a **deploy key**.
Add it on GitHub: repo → **Settings → Deploy keys → Add deploy key**, title
`oracle-server`, paste the key, leave **Allow write access unticked** (the
server only needs to read). Then run it again:

```bash
bash setup-server.sh
```

It asks for your **Groq API key** (typing is hidden; use a separate key just
for the website) and your **domain**, then builds and starts the app. The
first build takes 10–20 minutes. Watch it with:

```bash
sudo docker compose -f ~/Khurakh/deploy/oracle/docker-compose.yml logs -f app
```

When you see `Application startup complete`, open `https://<your-domain>`.

## 6. Turn on automatic deploys

GitHub repo → **Settings → Secrets and variables → Actions → Secrets → New
repository secret**, three times:

| Name | Value |
|---|---|
| `ORACLE_HOST` | the server's public IP |
| `ORACLE_USER` | `ubuntu` |
| `ORACLE_SSH_KEY` | the whole contents of the private key file, including the `-----BEGIN` and `-----END` lines |

Test it: **Actions → Deploy to Oracle Cloud → Run workflow**. A green ✅
means the server pulled the latest `main`, rebuilt, and answered its health
check (about 2–5 minutes; longer when `requirements.txt` changes).

The workflow is manual-only for now, because the live site is on Render. To
redeploy on every push to `main`, add these lines under `on:` in
`.github/workflows/deploy-oracle.yml`:

```yaml
  push:
    branches: [main]
```

## 7. Check it's working

- `https://<your-domain>/health` → `"status":"ok"` and `"medicines":222832`
- Search **dolo 650**, ask Ask AI a question, open **Pharmacy & Labs**, try one scan.

## Troubleshooting

| Problem | Fix |
|---|---|
| Site doesn't load at all | Step 3's ingress rules for 80 and 443 are missing, or the domain doesn't point to the server's IP yet (DuckDNS: update ip) |
| Browser says the certificate is invalid | Caddy couldn't get one because the domain didn't point to the server yet; fix DNS, then `sudo docker compose -f ~/Khurakh/deploy/oracle/docker-compose.yml restart caddy` |
| Action ❌ "Add these secrets" | Add the missing secret from step 6 |
| Action ❌ "Permission denied (publickey)" | `ORACLE_SSH_KEY` must be the full private key file, unchanged |
| Action ❌ "The app did not answer" | The log lines printed under it show why; usually a missing or wrong `backend/.env` on the server |
| Ask AI says "not available" | Check `GROQ_API_KEY` in `~/Khurakh/backend/.env` on the server, then `sudo docker compose -f ~/Khurakh/deploy/oracle/docker-compose.yml up -d` |
| Change the Groq key | Edit `~/Khurakh/backend/.env` on the server (`nano`), then run the same `up -d` command |

Oracle may reclaim Always Free servers it considers idle for a long time;
check Oracle's current Always Free terms if your server stops unexpectedly.
