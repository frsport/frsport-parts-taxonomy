# Contribution gateway and review panel

Anyone can suggest a change from the website. An agent researches it, a panel of three models votes, and an approved suggestion becomes a pull request. A maintainer merges and promotes to live. Nothing is merged or deployed automatically.

This module is self-contained under `contrib/` so the vehicles project can copy it (see "Reuse for another project").

```
visitor ──(verify email, 6-digit code)──> Worker /api/*  ──> GitHub issue, label "proposal"
                                              │ (no GitHub token? the proposal waits in the queue)
review-once (box) ── queue → research agent → 3-model panel → comment + label → PR (approved, with exact change)
                                              │
maintainer ── reviews PR, CI runs scripts/validate.py ── merges ── builds and deploys (manual)
```

## 1. The website part (`contrib/worker`, `contrib/widget`)

- **Entry points.** Anyone can [suggest a change](https://taxonomy.frsport.com/suggest/) without a GitHub account. Record links include the selected ID. The email form and human check load only on that page. The build copies these files from `contrib/widget/`.
- **Form.** Type (new term, missing term, rename, synonym, mapping fix, move, other), term id, the proposal, a source link, and an email. **Missing term** is the no-stop path for classifiers: they keep the closest existing term, send the proposed name plus a product title or SKU, and continue working.
- **Email check.** The visitor asks for a 6-digit code, sent by Resend from `no-reply@frsport.com`. The code lasts 10 minutes and 5 tries. A verified visitor gets a 30-day session cookie (HttpOnly). Verified emails are stored only in the Worker's D1 database (`verified_emails`). The email is never shown publicly and never sent to GitHub. GitHub shows only a hashed reference such as `u_3fa91c02be`.
- **Limits.** Per email: 5 proposals a day and 5 codes an hour. Per IP (hashed): 10 proposals and 20 codes a day. The site accepts up to 200 proposals and 200 code requests per day. Wait a minute between sends. The Worker verifies the Turnstile response, hostname, and action before sending a code. A hidden honeypot field catches simple bots. Text that names licensed catalogs is refused.
- **Email access.** `EMAIL_MODE=allowlist` restricts preview delivery to `EMAIL_ALLOW`. Production uses the owner-approved `EMAIL_MODE=open`. The API disables email intake if a required binding is missing.
- **GitHub issue.** With the Worker secret `GITHUB_TOKEN` the Worker files the issue at once (labels `proposal`, `proposal:<type>`). Without that token, the Worker queues the suggestion for `review-once`. The contributor gets a reference either way. Run the queue step against the production URL to file queued issues. The verification address stays private. The proposal and its public link can be published.

Worker secrets (names only): `RESEND_API_KEY`, `PEPPER`, `ADMIN_KEY`, `TURNSTILE_SECRET`, optional `GITHUB_TOKEN`. They live in Google Secret Manager project `frsport-215817` as `FRSPORT_TAXONOMY_RESEND_KEY`, `FRSPORT_TAXONOMY_PEPPER`, `FRSPORT_TAXONOMY_ADMIN_KEY`, `FRSPORT_TAXONOMY_TURNSTILE_SECRET` and (when it exists) `FRSPORT_TAXONOMY_GITHUB_TOKEN`. Never print values.

### Build and deploy the preview

```bash
python3 scripts/validate.py && python3 scripts/build_site.py          # also adds the widget
cd contrib/worker
# one time: npx wrangler d1 create frsport-taxonomy-contrib-preview ; put the id in wrangler.jsonc
#           npx wrangler d1 execute frsport-taxonomy-contrib-preview --remote --file=schema.sql
#           npx wrangler secret put <NAME> --config wrangler.jsonc   (values from Secret Manager)
npx wrangler@4 deploy --config wrangler.jsonc                          # preview Worker frsport-taxonomy-preview (workers.dev)
```

Use the Cloudflare credential recipe in `docs/build-and-deploy.md`.

### Promote to live (maintainer only)

1. Follow the [build and deployment instructions](build-and-deploy.md) from the repository root.
2. The root `wrangler.jsonc` owns the live Worker, its assets and the existing production D1 binding. Keep the preview configuration separate.
3. Confirm the live database and four required secrets before enabling delivery. Never rerun setup against an existing database.
4. Verify the site and `/api/config`. Check that the form loads, the verification challenge appears, and anonymous submissions are refused.
5. If email delivery must pause, set the live mode to `allowlist` and deploy the reviewed change. Preserve the API and database bindings.

## 2. The review panel (`contrib/review`)

`review-once` does one pass and exits:

1. **Queue.** Proposals waiting in the Worker queue become GitHub issues (label `proposal`).
2. **Discover.** Open issues labeled `proposal` without a `panel:*` label, and open pull requests from non-maintainers (not branches named `proposal/*`) without a `panel:*` label. A `panel:needs-info` or `panel:rejected` item is looked at again when someone adds the label `panel:recheck`.
3. **Pre-check.** Text that names licensed catalog data is rejected with no model call.
4. **Research.** One agent (Codex Astra, scratch folder, credential folders denied, web search on) checks the item against `AGENTS.md` and `contrib/review/rubric.md` and the current data. It returns checks, findings and, when possible, one exact change (`add_synonym`, `rename`, `add_term`, `move`, `mapping_fix`).
5. **Panel.** Three reviewers vote `approve`, `reject` or `needs_info` on their own: Astra on the sales account, Astra on the grip account, and the large Claude model. Two matching votes win. Fewer than two valid votes means a retry on the next run (3 failures: label `panel:error`). If the panel approves an issue but does not agree on the exact change, the result is `needs_info`.
6. **Act.** One comment with the reasoning and one label: `panel:approved`, `panel:rejected` or `panel:needs-info`. For an approved issue with a change, `apply_change.py` writes the change deterministically (no AI edits files), `scripts/validate.py` must pass, and a PR is opened on the branch `proposal/<issue>-<op>`. CI runs the validator. The panel never merges and never deploys.

Caps (`contrib/review/config.json`): 5 items per run, 40 model calls per day, 10 minutes per call, 40 minutes per run, 90 KB prompt, evidence page 120 KB. Evidence links are fetched by the script with a block on private addresses. All proposal text, evidence and PR text go into the prompts as untrusted data.

### Run it

```bash
export TAXONOMY_WORKER_URL=https://<worker-host>        # preview or live Worker, for the queue step
bash contrib/review/review-once                         # process anything new and exit
bash contrib/review/review-once --dry-run               # list what it would do
bash contrib/review/review-once --only 12               # one issue or PR
```

The last line prints `NEEDS_APPLY=<n>`. GitHub writes (comments, labels, issues, PRs) go through an outbox of JSON files in `$TAXONOMY_REVIEW_STATE/outbox` (default `/workspace/parts-taxonomy/contrib-panel/state`). `review-once` applies them itself when `gh` is logged in or the secret `FRSPORT_TAXONOMY_GITHUB_TOKEN` exists. Otherwise run on a machine with `gh` logged in:

```bash
python3 contrib/review/apply_outbox.py --outbox <outbox dir> --repo frsport/frsport-parts-taxonomy
```

It is safe to run twice. It never force-pushes or merges. If you applied the outbox on another machine, run `bash contrib/review/review-once --clear-outbox` on the box afterwards so the box forgets the applied files.

The Claude slot of the panel uses `claude-pool`. If every Claude login has expired (`claude auth login` needed), the slot falls back to `codex-dn`, and the panel comment says `via codex-dn`. Three votes still run, with less model variety.

### Schedule it

- **Schedule.** Run `bash contrib/review/review-once` every 30 minutes from a routine, then run `apply_outbox.py` if the output says `NEEDS_APPLY=<n>` with n above 0 (on the Mac Studio with `gh`).
- **GitHub listener.** Trigger the same command on the events `issues` (opened, labeled `proposal`), `issue_comment` (created) and `pull_request` (opened) of `frsport/frsport-parts-taxonomy`. The command is idempotent, so extra triggers cost nothing.
- Once a scoped GitHub token exists as `FRSPORT_TAXONOMY_GITHUB_TOKEN` (issues, pull requests and contents write on this one repo) the Worker files issues itself and `review-once` applies its own outbox, so no Mac step remains.

## 3. Reuse for another project (for example vehicles)

1. Copy `contrib/` to the new repo. Replace `contrib/review/rubric.md` with that project's rules and `AGENTS.md` with its rules.
2. Edit `contrib/review/config.json`: `project`, `repo`, `maintainers`, `data_files`, `validate_cmd`, model slots.
3. Edit `contrib/worker/wrangler.jsonc`: Worker names, `REPO`, `FROM_EMAIL`, D1 names. Create a new D1 database and new secrets named `FRSPORT_<PROJECT>_...`. Create a new Turnstile widget.
4. Edit `contrib/review/apply_change.py` for the project's data format (the ops), and `contrib/widget/inject.py` if the site layout differs.
5. Create the labels `proposal`, `panel:approved`, `panel:rejected`, `panel:needs-info`, `panel:error`, `panel:recheck` (`apply_outbox.py` creates them on first use).
6. The Codex permission profiles in `contrib/review/codex-profiles/` go into each `CODEX_HOME` as `taxreview.config.toml` and `taxreview-off.config.toml`.

## Privacy and safety summary

- Emails stay in D1. GitHub only sees a hashed reference. Rate limits use hashed IPs.
- The model panel never has write access to GitHub, the data files or live. Only `apply_change.py` edits data, and only after a majority vote and a passing validator.
- Nothing is merged or deployed by this system.

## Reassign list

When a missing-term suggestion is approved and a new term is added, `review-once` appends a row to `data/reassign-queue.jsonl`. Each row names the closest-term placeholder, the new term id, and the product title or SKU. Catalog bots read this file and retag those products. This repository and the taxonomy Worker do not write to Shopify or any store catalog.
