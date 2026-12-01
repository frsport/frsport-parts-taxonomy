# Review and contribution flow

1. **Issue or PR.** Anyone can open an issue (templates: New term, Synonym or rename) or a pull request.
2. **Automatic check.** GitHub Actions runs `scripts/validate.py` and `scripts/build_site.py` on every PR. It must pass.
3. **Maintainer review.** An FR SPORT reviewer checks:
   - the wording is plain shopper wording and is not copied from a licensed catalog;
   - no licensed data or extra fields were added;
   - family, group and vehicle types fit the part;
   - Shopify and Google links are official values;
   - new ids follow `docs/data-format.md`.
   Large or bulk changes also get a second review by a larger AI model before merge.
4. **Merge.** Only Dung Nguyen merges.
5. **Release.** After merge, a maintainer bumps `version` in both data files, builds and deploys (see `build-and-deploy.md`).
