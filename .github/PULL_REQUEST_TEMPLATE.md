## What this PR changes

<!-- One idea per PR. Example: "Add synonym 'Carrier Bearing' to FRS-T-0999" -->

- Term IDs touched (or `FRS-T-TBD` for a new term):
- Shopper wording and why it fits the chosen family and group:

## Checklist

- [ ] I searched [taxonomy.frsport.com](https://taxonomy.frsport.com/search/) and this repo for an existing term or synonym first.
- [ ] Names and synonyms are common shopper or mechanic wording, not copied from a licensed catalog.
- [ ] I did **not** add any Auto Care PIES, PCdb, ACES, VCdb, PAdb or Brand Table data (names, IDs, descriptions, hierarchy or extracts).
- [ ] Shopify IDs and paths are official Shopify Standard Product Taxonomy values. Google IDs come only from Shopify's MIT Shopify-to-Google crosswalk. Nothing is invented.
- [ ] `vehicle_types` only uses the allowed tags in CONTRIBUTING.md.
- [ ] `python3 scripts/validate.py` passes.
- [ ] I did not renumber or reuse existing IDs and did not reformat unrelated lines.

Maintainers review every PR. Only Dung Nguyen merges.
