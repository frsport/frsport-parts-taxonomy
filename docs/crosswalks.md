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
- Amazon and eBay sidecars will use the same pattern once those official trees are reviewed and shipped.
