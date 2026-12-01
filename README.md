# FR SPORT Parts Taxonomy

An open-source parts terminology for all motorized and non-motorized vehicles: cars, light and heavy trucks, motorcycles and powersports, marine, RV, bicycles, e-bikes and scooters.

**Browse and search: https://taxonomy.frsport.com**

Terms use the words shoppers and mechanics actually search for, such as Brake Pads or Cold Air Intake. Each part type has a stable ID, synonyms, vehicle-type tags, and, where one fits, a link to a Shopify Standard Product Taxonomy category and the matching Google product category.

## What is in this repository

| Path | What it is |
|---|---|
| `data/terms.json` | All part types (`FRS-T-####`) with synonyms, family, group, vehicle types, Shopify and Google links |
| `data/categories.json` | The tree: families (level 1) and groups (level 2), `FRS-C-####` |
| `scripts/validate.py` | Checks the data. Must pass before a merge |
| `scripts/build_site.py` | Builds the static site into `site/` |
| `wrangler.jsonc` | Cloudflare Workers static-assets config for taxonomy.frsport.com |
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

Auto Care Association PIES, PCdb, ACES, or related licensed data, including IDs, hierarchies, official term names, and descriptions, does not appear in this public repository or on the public site.

## License

MIT. See `LICENSE` and `NOTICE`. Shopify's Standard Product Taxonomy is copyright Shopify and is also MIT-licensed; attribution is retained.

Owned by FR SPORT (frsport.com).
