## What this PR changes

<!-- One idea or coherent batch per PR. Examples: "Add synonym 'Carrier Bearing' to FRS-T-0999" or "Add JDM vehicle + turbo applicability rule" -->

- Graph IDs touched (`FRS-T-####`, `FRS-V-####`, `FRS-B-####`, `FRS-A-####`, or `-TBD` for a new record):
- Shopper / mechanic wording and why it fits the chosen category, brand, vehicle, or attribute:

## Checklist

- [ ] I searched [taxonomy.frsport.com](https://taxonomy.frsport.com/search/) (and `/vehicles/` or `/brands/` if touching vehicles/brands) for an existing record first.
- [ ] Names and synonyms are plain shopper or mechanic wording, not copied from a licensed catalog.
- [ ] I did **not** add any Auto Care PIES, PCdb, ACES, VCdb, PAdb or Brand Table data (names, IDs, descriptions, hierarchy or extracts).
- [ ] Shopify IDs and paths are official Shopify Standard Product Taxonomy values; Google IDs come from the Shopify-to-Google crosswalk; vehicle crosswalks link only open/public sources (NHTSA vPIC, Japan MLIT, Canada NRCan, Wikipedia).
- [ ] `vehicle_types` / `traits` / `markets` only use allowed values checked by `scripts/validate.py` and documented in `docs/unified-graph-spec.md`.
- [ ] `python3 scripts/validate.py`, `python3 scripts/test_graph.py`, and `python3 scripts/build_site.py` pass.
- [ ] I understand data/docs in this repository are contributed under **CC BY 4.0** (`LICENSE`) and scripts under **MIT** (`LICENSE-CODE`), and I did not renumber or reuse existing IDs.

Maintainers review every PR. Only Dung Nguyen merges.
