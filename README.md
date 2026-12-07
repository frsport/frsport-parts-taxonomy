# FR SPORT Parts Taxonomy

An open-source parts terminology for all motorized and non-motorized vehicles: cars, light and heavy trucks, motorcycles and powersports, marine, RV, bicycles, e-bikes and scooters.

**Browse and search: https://taxonomy.frsport.com**

Terms use the words shoppers and mechanics actually search for, such as Brake Pads or Cold Air Intake. Each part type has a stable ID, synonyms, vehicle-type tags, and, where one fits, a link to a Shopify Standard Product Taxonomy category and the matching Google product category.

## What is in this repository

| Path | What it is |
|---|---|
| `data/terms.json` | All part types (`FRS-T-####`) with synonyms, category, subcategory, vehicle types, Shopify and Google links |
| `data/categories.json` | The two-level navigation tree: categories and subcategories (`FRS-C-####`) |
| `scripts/validate.py` | Checks the data. Must pass before a merge |
| `scripts/build_site.py` | Builds the static site into `site/` |
| `wrangler.jsonc` | Cloudflare Workers static-assets config for taxonomy.frsport.com |
| `contrib/` | Suggest-a-change form, Worker API, and review panel (see `docs/CONTRIBUTIONS.md`) |
| `docs/` | How the data works, how to edit it, review flow, crosswalks, build and deploy |
| `AGENTS.md` | Short rules for AI agents and bots that work in this repo |

## Quick start

```bash
python3 scripts/validate.py
python3 scripts/build_site.py      # output in site/
```

## Contributing

Read [CONTRIBUTING.md](CONTRIBUTING.md) and [docs/editing-terms.md](docs/editing-terms.md). Every change goes through a pull request. Only Dung Nguyen merges.

## What this repository will not contain

Licensed third-party catalog identifiers, official term lists, hierarchies and descriptions from paid industry catalog standards do not appear in this public repository or on the public site.

## License

- **Data and documentation (`data/`, `docs/`):** [Creative Commons Attribution 4.0 International (`CC BY 4.0`)](LICENSE). Commercial use, sharing, and adaptation are permitted — credit **FR SPORT** and link to `https://taxonomy.frsport.com` (see [CITATION.cff](CITATION.cff) and https://taxonomy.frsport.com/license/).
- **Code and scripts (`scripts/`, `contrib/`):** [MIT License](LICENSE-CODE).
- **Upstream notices:** Shopify's Standard Product Taxonomy (`MIT`) and open government/Wikipedia crosswalks retain their notices in [NOTICE](NOTICE).

Owned by FR SPORT (frsport.com).
