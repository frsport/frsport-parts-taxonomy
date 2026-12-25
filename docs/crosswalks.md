# Shopify and Google crosswalk

- **Shopify:** each term may link to one category in the [Shopify Standard Product Taxonomy](https://github.com/Shopify/product-taxonomy) (MIT), version shown in `shopify_taxonomy_version` (now `2026-08`). Store the short id (`vp-1-4-23`), the full gid (`gid://shopify/TaxonomyCategory/vp-1-4-23`) and the official full path. Most vehicle parts sit under `Vehicles & Parts > Vehicle Parts & Accessories`.
- **Google:** the Google product category comes only from Shopify's official MIT-licensed Shopify-to-Google mapping file for that Shopify version (the `integrations.google` mapping published with each Shopify/product-taxonomy release). Take the Google id and full name that Shopify maps the term's Shopify category to. Google taxonomy version: `2021-09-21`.
- A term with no good Shopify category has no `shopify` and no `google` link. That is better than a wrong link.
- Never invent ids. Never republish the full Google taxonomy here.
- When Shopify releases a new version: update the ids and paths from the new release, check the crosswalk again, bump `shopify_taxonomy_version`, and run `validate.py`.


# Marketplace mappings

Optional sidecar files in `data/mappings/{amazon,ebay,meta,microsoft}` link FR SPORT terms to official marketplace categories. The explorer already reads these files when present. They are not stored as fields on `data/terms.json`.

- **Microsoft Advertising:** official product taxonomy linked from Microsoft Advertising docs (`Taxonomy.en-US.txt` in the published taxonomy zip). Each mapping stores the official numeric `id` when the official file has one, and the official full `path`. Some official rows have a path but no id; those mappings omit `id` and do not invent one. Version metadata is in the sidecar file. A term with no good official category is left out of the file.
- **Meta / Facebook:** official U.S. English Facebook product category list (`fb_product_category`). Each mapping stores the official numeric `id` (also as `category_id`) and official `path` under a `facebook` / `meta_commerce` object. Apparel and shop merchandise are not mapped to car parts unless the item is truly a vehicle accessory. A term with no good official category is left out of the file.
- **eBay** uses the [June 2026 US structure](https://ir.ebaystatic.com/cr/v/c01/US_New_Structure_Jun2026.csv).
  Each `ebay` object contains the category number in `id` and `category_id`, plus the official `path`.
  Test, wholesale, salvage and “Other …” catch-alls are excluded.
  Four historic targets are parent categories (33683, 33726, 262215 and 33579). They need a more specific match.
  Check these exceptions again when updating the US structure.
  For listing fields, resolve the current marketplace tree and verify the category ID, name and leaf status.
  Read [item specifics](https://developer.ebay.com/api-docs/user-guides/static/trading-user-guide/item-specifics-requirements.html)
  with `getItemAspectsForCategory`. Use `aspectRequired` before `aspectUsage`.
  Keep current marketplace rules separate from the open [spec sheet definitions](unified-graph-spec.md).
- Amazon sidecars will use the same pattern once an official Product Type or browse-node tree can be obtained without inventing ids.

# Supplier crosswalks

Optional sidecar files in `data/crosswalks/{turn14,motorstate}` link FR SPORT terms to official supplier category or department names. The explorer already reads these files when present. They are not stored as fields on `data/terms.json`.

- **Turn 14 Distribution:** official public line-card departments from [turn14.com/linecard.php](https://turn14.com/linecard.php) (retrieved December 2, 2026). Two sidecars are used. `turn14.json` maps FR SPORT terms to the official department that part type belongs in on the line card (the official department name as `branch` and `path`, plus a confidence value, under a `turn14` object). `turn14-categories.json` is the placement index: each official department is mapped to the FR SPORT category or, when the department is clearly one part type, the FR SPORT term where those products belong. The official department string is stored as `branch`, `category`, and `path` on that node so the explorer can show it as the vendor synonym. No official public numeric part-type or category code list was available, so no ids are stored or invented. A term or department with no unique home, or one Gemini left unsure, is left out of the file. Existing term-to-department rows in `turn14.json` are not changed by the placement file. Licensed industry catalog category names are not published.
- **Motor State Distributing:** official Lane Automotive public catalog leaves (Motor State's parent-company catalog, https://catalog.laneautomotive.com/, retrieved December 2, 2026; NonStock omitted) plus official Open Wheel Parts and Accessories print-catalog section titles. Two sidecars are used. `motorstate.json` maps FR SPORT terms to the official Lane leaf that part type belongs in (the official `branch` (parent or print-catalog title), `category` (leaf or section name), and `path`, plus a confidence value, under a `motorstate` object). `motorstate-categories.json` is the placement index: each official parent, leaf, or print-catalog section is mapped to the FR SPORT category or, when the label is clearly one part type, the FR SPORT term where those products belong. The official string is stored as `branch`, `category`, and `path` on that node so the explorer can show it as the vendor synonym. No official public numeric part-type or category code list was available, so no ids are stored or invented. A term, parent, leaf, or section with no unique home, or one Gemini left unsure, is left out of the file. Existing term-to-leaf rows in `motorstate.json` are not changed by the placement file. Licensed industry catalog category names are not published.

# Vehicle crosswalks

Sidecar files under `data/crosswalks/` map `FRS-V-####` models back to public-domain government and open-licensed references:

- **`nhtsa-vehicles.json`** (`Public Domain`, US NHTSA vPIC): year spans to official `make_id`, `make_name`, `model_id`, `model_name`, and collapsed `official_trims`.
- **`mlit-vehicles.json`** (`Public Data License 1.0`, MLIT Japan 国土交通省): current Japanese domestic models and 25-year imports linked to official `車名`, `通称名`, `型式`, and engine codes.
- **`canada-nrcan-vehicles.json`** (`Open Government Licence - Canada`, Natural Resources Canada): Canada-market models matched to NRCan fuel consumption model lists.
- **`wikipedia-vehicles.json`** (`CC BY-SA 4.0`, Wikipedia): attribution links (`title`, `url`, `pageid`, `revid`) for global platforms, chassis codes, pre-1981 classics, race cars and kit cars.
- **`maker-vehicles.json`** (links only): the public page of the maker or race sanctioning body (`title`, `url`, `retrieved`), for kit cars, low-volume cars and race classes that Wikipedia does not cover well. No page text is copied.
