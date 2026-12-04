# How to add or edit terms

1. Search https://taxonomy.frsport.com/search/ and `data/terms.json` first. Prefer adding a synonym to an existing term over adding a near-duplicate term.
2. Create a branch. Edit `data/terms.json` (and `data/categories.json` only for an approved tree change).
3. **New term:** append to `terms`, use `FRS-T-TBD` as id (maintainers set the next free id), set `name`, `definition`, `synonyms`, `category`, `subcategory`, `vehicle_types` and `weight_lb` (`min`, `mean`, `max` in pounds for physical items). Add `shopify` / `google` only with official values (see `crosswalks.md`). Update `term_count`.
4. **Rename:** change `name`; keep the `id`. Put the old name in `synonyms` if shoppers still use it.
5. **Synonym:** add to `synonyms`. No duplicates of the name, other synonyms, or another active term's canonical name.
6. **Move:** change `category` and `subcategory` to existing nodes (ids and names must match `categories.json`).
7. **Tree change** (new category or subcategory): open an issue first. Do not mix with term edits unless approved.
8. Never delete a term. If a term is wrong or a duplicate, merge it into the active canonical term with `merged_into` (the id stays reserved permanently).
9. **Near-duplicates:** do not add a new term whose name is the same as an existing term after ignoring case, spaces, hyphens, punctuation, `&`/`and`, and simple plurals (for example "Mass Airflow Sensor" when "Mass Air Flow Sensor" already exists). Add a synonym on the existing term instead. `scripts/validate.py` fails on that kind of name collision.
10. Run `python3 scripts/validate.py`, `python3 scripts/test_explorer.py` and `python3 scripts/build_site.py`, then open a PR and fill the template.

Wording: use plain, people-centric words shoppers actually type into a search box. Use natural search-popular singular or plural (`Brake Pads`, `Bucket Seats`, `AC Compressor`, `Headlight`, `Tail Light`, `Seat Belt`, `Driveshaft`), Title Case, `AC` without a slash, and no supplier, OEM or salvage-yard jargon or inverted catalog names (`Pump, Water`). Keep each term visually consistent so its normal `weight_lb` range stays tight. Never paste names from a licensed catalog.

