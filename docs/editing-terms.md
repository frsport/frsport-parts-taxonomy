# How to add or edit terms

1. Search https://taxonomy.frsport.com/search/ and `data/terms.json` first. Prefer adding a synonym to an existing term over adding a near-duplicate term.
2. Create a branch. Edit `data/terms.json` (and `data/categories.json` only for an approved tree change).
3. **New term:** append to `terms`, use `FRS-T-TBD` as id (maintainers set the next free id), set `name`, `synonyms`, `family`, `group`, `vehicle_types`. Add `shopify` / `google` only with official values (see `crosswalks.md`). Update `term_count`.
4. **Rename:** change `name`; keep the `id`. Put the old name in `synonyms` if shoppers still use it.
5. **Synonym:** add to `synonyms`. No duplicates of the name or other synonyms.
6. **Move:** change `family` and `group` to existing nodes (ids and names must match `categories.json`).
7. **Tree change** (new family or group): open an issue first. Do not mix with term edits.
8. Never delete a term. If a term is wrong, open an issue; maintainers decide whether to merge it into another term (the id stays reserved).
9. Run `python3 scripts/validate.py` and `python3 scripts/build_site.py`, then open a PR and fill the template.

Wording: use the words people type into a store search box. Plural for part types where natural ("Brake Rotors"). Title Case. No supplier jargon or catalog-style inverted names ("Pump, Water"). Never paste names from a licensed catalog.

9. **Near-duplicates:** do not add a new term whose name is the same as an existing term after ignoring case, spaces, hyphens, punctuation, `&`/`and`, and simple plurals (for example "Mass Airflow Sensor" when "Mass Air Flow Sensor" already exists). Add a synonym on the existing term instead. `scripts/validate.py` fails on that kind of name collision.

