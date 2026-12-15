# Build and deploy (taxonomy.frsport.com)

The production Worker serves the static taxonomy and handles email suggestions under `/api/*`.
Use the repository root `wrangler.jsonc` for both on `taxonomy.frsport.com`.
The config under `contrib/worker/` serves the restricted preview only.
See [the contribution gateway](CONTRIBUTIONS.md) for its database and required bindings.

## Build

```bash
python3 scripts/validate.py
python3 scripts/test_explorer.py
python3 scripts/test_graph.py
node --test scripts/test_search.mjs contrib/worker/test.mjs  # Node 24, local fixtures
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

Before deployment, check the live D1 binding, static asset path, and required Worker secret names.
Use `npx wrangler@4 deploy --dry-run` to check the bundle.
A static-only deployment would disconnect email suggestions.

After deployment, check the homepage, a few permanent records, and `/suggest/`.
Verify that `/api/config` returns `email_available: true` and the expected email mode.
An anonymous `/api/me` request should return `verified: false`.
Verify that production downloads match the approved release.

Rules: deploy only merged `main`. A deploy of new data needs Dung's approval. Roll back with `npx wrangler@4 rollback` (same credentials).
