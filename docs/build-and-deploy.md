# Build and deploy (taxonomy.frsport.com)

The site is plain static HTML built from `data/`. It runs on Cloudflare Workers static assets (no Worker script), Cloudflare account of FR SPORT, custom domain `taxonomy.frsport.com` (zone `frsport.com`). Config: `wrangler.jsonc`.

## Build

```bash
python3 scripts/validate.py
python3 scripts/build_site.py    # writes site/ (not committed): home, /c/<FRS-C>/, /t/<FRS-T>/, /search/, /about/, /data/*.json, sitemap.xml
```

## Deploy (maintainers only)

Credentials come from **Google Secret Manager**, project `frsport-215817`, by name only. Never print, log or commit the values.

| Secret name | Used as |
|---|---|
| `CLOUDFLARE_GLOBAL_API` | `CLOUDFLARE_API_KEY` for wrangler (custom domains need zone access) |
| `CLOUDFLARE_EMAIL` | `CLOUDFLARE_EMAIL` for wrangler |

```bash
CLOUDFLARE_API_KEY="$(gcloud secrets versions access latest --secret=CLOUDFLARE_GLOBAL_API --project=frsport-215817)" \
CLOUDFLARE_EMAIL="$(gcloud secrets versions access latest --secret=CLOUDFLARE_EMAIL --project=frsport-215817)" \
npx wrangler@4 deploy
```

Then check: `curl -sI https://taxonomy.frsport.com/` returns 200, and a few `/t/FRS-T-####/` pages load.

Rules: deploy only merged `main`. A deploy of new data needs Dung's approval. Roll back with `npx wrangler@4 rollback` (same credentials).
