# AGENTS.md: rules for AI agents and bots

Read this before you change anything in this repository. Details are in `docs/`.

## Hard rules

1. **No licensed catalog data, ever.** Do not add Auto Care PIES, PCdb, ACES, VCdb, PAdb or Brand Table names, IDs, descriptions, hierarchy or extracts. Do not add fields such as `pies_id`. `scripts/validate.py` rejects unknown fields. Any private crosswalk lives outside this repo.
2. **Our own wording.** Names and synonyms are plain shopper or mechanic words, not copied word for word from a licensed catalog.
3. **IDs are permanent.** Never renumber, reuse or delete an `FRS-T-####` or `FRS-C-####` id. New ids use the next free number (see `docs/data-format.md`).
4. **Do not invent Shopify or Google IDs.** Use official Shopify taxonomy ids and the Shopify-to-Google crosswalk only (`docs/crosswalks.md`).
5. **Pull requests only.** Work on a branch, open a PR, fill the template. Only Dung Nguyen merges. Do not push to `main` directly unless the owner told you to for that change.
6. **Secrets.** Never commit tokens, keys or `.env` files. Deploy credentials come from Google Secret Manager by name (`docs/build-and-deploy.md`). Never print their values.
7. Run `python3 scripts/validate.py` and `python3 scripts/build_site.py` before you open a PR.

## Where things are

- Data format and id scheme: `docs/data-format.md`
- How to add or edit terms: `docs/editing-terms.md`
- Review and contribution flow: `docs/review-flow.md`
- Shopify and Google crosswalk: `docs/crosswalks.md`
- Build and deploy to taxonomy.frsport.com: `docs/build-and-deploy.md`
