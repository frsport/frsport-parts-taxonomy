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
- **eBay:** official US category structure effective June 2026 (public CSV from eBay’s Category Changes page). Each mapping stores the official Cat ID as `id` and `category_id`, plus the official `path`, under an `ebay` object. Test, wholesale, salvage, and “Other …” catch-alls are not used. A term with no unique official leaf, or one Gemini left unsure, is left out of the file rather than mapped to a broad branch parent.
- Amazon sidecars will use the same pattern once an official Product Type or browse-node tree can be obtained without inventing ids.

# Supplier crosswalks

Optional sidecar files in `data/crosswalks/{turn14,motorstate}` link FR SPORT terms to official supplier category or department names. The explorer already reads these files when present. They are not stored as fields on `data/terms.json`.

- **Turn 14 Distribution:** official public line-card departments from [turn14.com/linecard.php](https://turn14.com/linecard.php) (retrieved December 2, 2026). Each mapping stores the official department name as `branch` and `path`, plus a confidence value, under a `turn14` object. No official public numeric part-type or category code list was available, so no ids are stored or invented. A term with no unique official department, or one Gemini left unsure, is left out of the file.
- **Motor State Distributing:** official Lane Automotive public catalog leaves (Motor State's parent-company catalog, https://catalog.laneautomotive.com/, retrieved December 2, 2026; NonStock omitted) plus official Open Wheel Parts and Accessories print-catalog section titles. Each mapping stores the official `branch` (parent or print-catalog title), `category` (leaf or section name), and `path`, plus a confidence value, under a `motorstate` object. No official public numeric part-type codes were available, so no ids are stored or invented. A term with no unique official leaf, or one Gemini left unsure, is left out of the file.
