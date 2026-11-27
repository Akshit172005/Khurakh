# Deploying Khurakh on Render (free, about 10 minutes)

Render runs Khurakh for free and redeploys it on every push to GitHub `main`.
No server to manage, no credit card for the free plan, free HTTPS.

```
push to main → Render pulls the code → pip install → start → live at
https://khurakh.onrender.com (or the name Render gives you)
```

Why it fits in the free plan (512 MB): strip photos are read in the visitor's
browser (Tesseract.js), so the server only does search, matching and the AI
calls, which use about 330 MB. The heavy EasyOCR scanner is not installed.

The setup is in [`render.yaml`](../../render.yaml) at the repo root, so Render
configures itself.

## Steps

1. **Sign up** at https://render.com with **"Sign up with GitHub"**.
2. Allow Render to access your GitHub. Choose **Only select repositories →
   Khurakh** (it's private, so Render needs this permission).
3. In the Render dashboard: **New → Blueprint**.
4. Pick the **Khurakh** repository. Render reads `render.yaml` and shows one
   web service, `khurakh`, on the **Free** plan.
5. It asks for **`GROQ_API_KEY`**: paste a Groq key made just for the website
   (console.groq.com → API Keys). It's stored by Render, never in the repo.
6. Click **Apply** (or **Deploy Blueprint**). The first build takes about
   3–5 minutes; watch it in the service's **Logs**.
7. When the logs show `Application startup complete` and the status says
   **Live**, open the address shown at the top (`https://khurakh-xxxx.onrender.com`).

## Check it

- `https://<your-address>/health` → `"status":"ok"`, `"medicines":222832`,
  `"server_ocr":false` (false is correct: photos are read in the browser)
- Search **dolo 650**, ask **Ask AI** a question, open **Pharmacy & Labs**
- **Scan** a strip: the first scan downloads the text reader (a few MB) into
  the browser, so it takes a few seconds; later scans take about 1–2 seconds

## Day to day

- Push to `main` → Render redeploys automatically (Events tab shows each deploy).
- Change the Groq key: service → **Environment** → edit `GROQ_API_KEY` → Save
  (Render restarts it).

## Things to know about the free plan

- **It sleeps after about 15 minutes without visitors.** The next visitor
  waits about a minute while it wakes. Fine for a personal project; a paid
  plan keeps it awake.
- **Files written at run time are lost on restart**, e.g. the AI answer cache.
  It refills as people search.
- Free-plan limits change over time; check Render's current pricing page.

## Custom domain (optional)

Service → **Settings → Custom Domains → Add**, then add the DNS record Render
shows at your domain registrar. Render provides the HTTPS certificate.

## Troubleshooting

| Problem | Fix |
|---|---|
| Build fails at `pip install` | Check the Python version: `PYTHON_VERSION` in `render.yaml` must be a 3.12 release Render supports |
| "Out of memory" / the service restarts | The free plan has 512 MB; make sure `requirements.txt` (not `requirements-ocr.txt`) is installed |
| Ask AI says "not available" | `GROQ_API_KEY` is missing or wrong under Environment |
| Scan says "The text reader couldn't start" | The visitor's browser couldn't load Tesseract.js from cdn.jsdelivr.net (offline or blocked network) |
| Repository not listed in step 4 | Render → Account Settings → GitHub → configure access → add Khurakh |
