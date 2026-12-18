# Cloud deployment preparation

Public deployment remains blocked until the operator account, hosting plans and security checks are verified.

## Supabase operator setup

1. Open the existing `prewise-lead-automation` project in Supabase.
2. Under Authentication → Providers → Email, enable email sign-in. Under Authentication → Settings, disable new user signups. Keep anonymous sign-ins disabled.
3. Under Authentication → Users, invite the intended operator using their actual email. Have them accept the invitation and set their password. Copy the user's UUID from the Users screen.
4. Under Project Settings → API Keys, identify the publishable key and project URL. Store them in the backend environment only. Never paste secrets into chat.
5. Set `OPERATOR_USER_IDS` to the comma-separated UUIDs of approved operators. Each request is checked against this list after Supabase validates the access token.
6. Set the Site URL to the actual HTTPS Pages origin when available. Add only approved redirect URLs. Configure the same origin as `UI_ORIGIN` on Render.

## Backend environment

Set `PREWISE_ENV=production`, `LLM_MODE=live`, `FREE_ONLY_MODE=true`, and `ALLOW_PAID_API_USAGE=false`. Configure `DATABASE_URL` for the existing PostgreSQL project, `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY`, `OPERATOR_USER_IDS`, and `UI_ORIGIN`. Set existing eligible provider keys and model identifiers through Render's secret environment settings. Keep local Ollama disabled in the cloud unless a separately authorized secure endpoint exists. Do not configure localhost as a cloud fallback.

Use a single worker because the existing workflow locks and rate limits are process-local. Authentication uses a short-lived bearer token held in browser memory. Reloading the page requires signing in again. Logout clears the local token and requests Supabase session logout. Previously issued access tokens may remain valid until expiry.

## Hosting settings

Verify the actual account and resource plan before creating anything. Use Render Free Web Service with no disk or add-ons, repository `maheshkonduru51/prewise-agentic-lead-automation`, branch `main`, build `pip install -r backend/requirements.txt`, start `uvicorn backend.api:app --host 0.0.0.0 --port $PORT`, health path `/health`. Use Cloudflare Pages Free with root `frontend`, build `npm ci && npm run build`, output `dist`, and `VITE_API_URL` set to the actual HTTPS Render URL. Add a Pages SPA fallback by placing `/* /index.html 200` in `frontend/public/_redirects`.

Add `--no-access-log` to the Uvicorn start command to avoid logging webhook verification tokens in query strings. Configure `CONFIRMED_FREE_PROVIDERS` only for providers whose free eligibility is verified.

Verify unauthenticated and unauthorized requests, login/logout, exact CORS origin, RLS and a unique synthetic database write/read across a backend restart. Do not run LLM inference during deployment verification. Do not remove historical records. Free services have quotas and may sleep or pause. Never enable paid resources to avoid those limits.
