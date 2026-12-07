# Review and contribution flow

1. **Issue or PR.** Anyone can open an issue (templates: New term, Synonym or rename) or a pull request.
2. **Automatic check.** GitHub Actions runs `scripts/validate.py`, `scripts/test_explorer.py`, `scripts/test_graph.py`, and `scripts/build_site.py` on every PR. All must pass.
3. **Maintainer review.** An FR SPORT reviewer checks:
   - the wording is plain shopper or mechanic wording and is not copied from a licensed catalog;
   - no licensed data or extra fields were added;
   - family, group and vehicle types (or vehicle traits, canonical brands, metafields, and applicability links in `docs/unified-graph-spec.md`) fit cleanly;
   - Shopify, Google, and vehicle crosswalk links are official public/open values;
   - new ids follow `docs/data-format.md` and `docs/unified-graph-spec.md`.
   Large or bulk changes also get a second review by a larger AI model before merge.
4. **Merge.** Only Dung Nguyen merges.
5. **Release.** After merge, a maintainer bumps `version` across updated data files (and `scripts/seed_vehicles.py` if vehicles/brands changed), builds and deploys (see `build-and-deploy.md`).
