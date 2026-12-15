# Contributing to the FR SPORT Parts Taxonomy

Thank you for helping improve the public parts vocabulary used at [taxonomy.frsport.com](https://taxonomy.frsport.com) and in this repository.

This taxonomy is an open, shopper-first list of vehicle and performance part terms, with common names, synonyms, vehicle-type tags, and mappings to the [Shopify Standard Product Taxonomy](https://github.com/Shopify/product-taxonomy) and Google product categories. Taxonomy data and docs are released under [Creative Commons Attribution 4.0 International (CC BY 4.0)](LICENSE), and build/review scripts under the [MIT License](LICENSE-CODE). By submitting a pull request or proposal, you agree your data contributions are licensed under CC BY 4.0 (and code contributions under MIT).

To suggest a change, [use the email form](https://taxonomy.frsport.com/suggest/). No GitHub account is required.
Include the record ID and a public example if you know them.
Your email stays private. Your suggestion and example may appear publicly.

Please read this guide and the [NOTICE](NOTICE) before you open a pull request.

## What belongs here

- New or clarified **part terms** (`FRS-T-####`, the name a shopper or mechanic would search for)
- **Synonyms** and alternate wordings for an existing term
- Fixes to **family or group placement**, **vehicle-type tags**, or **Shopify / Google mappings**
- **Vehicles (`FRS-V-####`), canonical brands (`FRS-B-####`), product metafields (`FRS-A-####`), and car ↔ part rules** following [docs/unified-graph-spec.md](docs/unified-graph-spec.md)
- Documentation and site improvements that do not add licensed third-party data

## What must never be contributed

Do not add, paste, or reconstruct any of the following in this repository, in pull requests, in issues, or in comments:

- Auto Care Association **PIES**, **PCdb**, **ACES**, **VCdb**, **PAdb**, or Brand Table data, including official names, IDs, descriptions, hierarchy, translations, or aggregate extracts
- A full republication of the **Google product taxonomy** (map only official Shopify-to-Google IDs and paths from Shopify’s MIT-licensed crosswalk)
- Other licensed catalogs or share-alike sources that we cannot release under CC BY 4.0 / MIT (for example Bike Index ODbL data)

If a suggestion depends on licensed data, describe the shopper-facing wording only. Maintainers keep any private crosswalks in a separate, private repository.

## How to propose a term or synonym

1. Search this repository and the live site for an existing term or synonym that already covers the idea.
2. Prefer **improving an existing term** over adding a near-duplicate. Add a synonym when people use another common name for the same part.
3. Use the words people actually search for (`Brake Pads`, `Cold Air Intake`), not supplier jargon, when a clearer name exists.
4. The tree is **part type first**, then tagged by vehicle type. Do not invent a parallel tree that starts with vehicle type.
5. Open an issue with the **New term** or **Synonym or rename** template, or send a pull request that edits only the public taxonomy files (see [docs/unified-graph-spec.md](docs/unified-graph-spec.md) for joint vehicle/brand/attribute/graph changes).
6. Every change goes through a **pull request**. FR SPORT reviews it, and **Dung Nguyen merges** approved PRs. Do not merge your own work.

### Fields we expect for a new term

- `common_name`: one best shopper or mechanic name
- `synonyms`: other common wordings, if any
- `family` and `group`: must already exist in the public tree; do not invent new families or groups in a term PR (propose a tree change in a separate issue first)
- `vehicle_types`: only these tags, and only those the part type can fit: `car`, `light_truck`, `hd_truck`, `motorcycle`, `scooter`, `atv_utv`, `snowmobile`, `pwc`, `marine`, `rv`, `bicycle_ebike`. Use `non_vehicle` alone for products that are not vehicle parts, such as apparel or shop merchandise.
- `shopify_path` / `shopify_id`: an official Shopify Standard Product Taxonomy path and short id (for example `vp-1-4-1-1`). Do not invent Shopify IDs. If you are not sure, leave the id empty and tell us the path you considered
- `google_path` / `google_id`: only from Shopify’s MIT-licensed Shopify-to-Google crosswalk for the same Shopify category. Do not invent Google IDs

## ID policy

- Permanent IDs share one sequential format per entity type: `FRS-C-0001` (categories/subcategories), `FRS-T-0001` (part terms), `FRS-V-0001` (3-level vehicles), `FRS-B-0001` (canonical brands), and `FRS-A-0001` (product attributes/metafields).
- IDs are assigned by maintainers at merge time so they stay unique, dense, and gap-free.
- In a pull request, you may leave new IDs as `-TBD` (such as `FRS-T-TBD` or `FRS-V-TBD`) and reference the common name in the PR description.
- Do not reuse a retired ID for a different entry. Do not renumber existing IDs in a contribution.
- Do not copy ID schemes from PIES, Shopify, Google, or any other catalog into the `FRS-` namespace.

## Pull requests

- One logical idea (or coherent graph batch) per PR, with a short description of the shopper wording and why it fits.
- Fill out the pull request template, including the licensed-data checklist.
- Run `python3 scripts/validate.py`, `python3 scripts/test_graph.py`, and `python3 scripts/build_site.py`.
- Keep diffs small and do not reformat unrelated files.
- A FR SPORT reviewer must approve the PR. **Only Dung merges.**

## Issues

Use an issue template when you can. If something is a mapping mistake or a missing synonym, say so in the title. Please do not attach licensed data files.

## Classifying products when a term is missing

Do not stop a catalog job because the exact part is not in the list yet.

1. Choose the closest existing term on [taxonomy.frsport.com](https://taxonomy.frsport.com) and tag the product with that term.
2. On that term's page, click **Missing term**. After email verification, send the shopper-facing name you need plus the product title or SKU.
3. The existing research agent and review panel treat this like a new-term suggestion. When the term is added, the product is listed in `data/reassign-queue.jsonl` so catalog bots can move it off the placeholder. That list does not write to Shopify or any store by itself.

The same [suggest form](https://taxonomy.frsport.com/suggest/) also handles renames, synonyms, mapping fixes, vehicles, canonical brands, attributes, and car ↔ part applicability links.

## Questions

Open an issue. Do not send licensed datasets to maintainers by issue, pull request, or email.
