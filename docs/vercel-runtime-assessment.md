# Vercel deployment assessment

## Inspection

The existing project uses `backend.api:app`, `frontend/` for Vite, and Supabase PostgreSQL for persistence. The working tree contains uncommitted operator authentication work. Preserve it and all migrations, fixtures, prompts, reports and tests.

The Vercel import screen for the intended GitHub repository showed Hobby and the Services preset. Vercel documents `services` and ordered top-level rewrites for new projects. The browser calls the API directly on the same origin, so service bindings are unnecessary. No project or deployment has been created.

## Runtime blocker

`backend/workflow.py` uses process-local locks and a pending-stop counter to coordinate opt-outs with qualification and simulated dispatch. `backend/progress.py` stores progress in a process-local dictionary. Vercel can route requests to different instances. Those instances cannot see each other's counters or progress, so the existing single-process coordination cannot be guaranteed. Database row locks alone do not make an incoming, still-pending opt-out visible to another instance.

Before a public deployment, design and verify durable, cross-instance consent coordination and progress tracking using the existing database where possible. Check races between opt-out, handover, qualification and dispatch across independent processes, along with duplicate events and failed requests. Preserve the current safety rules and simulated-only delivery. Any required schema changes need a reviewed, compatible migration. Do not remove the current safeguards during this work.

Sequential provider calls also consume the function's request duration. Vercel documents a 300-second Hobby maximum with Fluid compute and a 500 MB Python bundle limit. Measure the built bundle and worst-case provider timeouts before deployment. Cloud Ollama must remain disabled unless a secure reachable endpoint is explicitly configured.

## Cleanup plan

- `frontend/public/_redirects` is a Cloudflare Pages SPA fallback. Replace it with verified Vercel routing after the runtime blocker is resolved.
- `docs/cloud-deployment.md` describes Render and Cloudflare Pages. Update its hosting instructions while retaining operator and database security guidance.
- No tracked Render or Cloudflare deployment manifests were found. Preserve application code, tests and database files.

Keep a recoverable diff before removing files. Do not push to `main` without the requested approval. Preview must be tested before any separately approved production deployment.

## Supabase advisory

The inspected `public.rls_auto_enable()` is a security-definer event trigger that enables RLS on newly created public tables. The advisor flags EXECUTE access for anonymous and authenticated roles. Review grants with the database owner; the function is registered as an event trigger and its body uses PostgreSQL event-trigger context. No database changes were made. See the [Supabase advisory guidance](https://supabase.com/docs/guides/database/database-linter?lint=0028_anon_security_definer_function_executable).

## References

- [Vercel Services](https://vercel.com/docs/services)
- [Vercel Functions limits](https://vercel.com/docs/functions/limitations)
- [Vercel Hobby restrictions](https://vercel.com/docs/limits/fair-use-guidelines)
