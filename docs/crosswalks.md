# Shopify and Google crosswalk

- **Shopify:** each term may link to one category in the [Shopify Standard Product Taxonomy](https://github.com/Shopify/product-taxonomy) (MIT), version shown in `shopify_taxonomy_version` (now `2026-08`). Store the short id (`vp-1-4-23`), the full gid (`gid://shopify/TaxonomyCategory/vp-1-4-23`) and the official full path. Most vehicle parts sit under `Vehicles & Parts > Vehicle Parts & Accessories`.
- **Google:** the Google product category comes only from Shopify's official MIT-licensed Shopify-to-Google mapping file for that Shopify version (the `integrations.google` mapping published with each Shopify/product-taxonomy release). Take the Google id and full name that Shopify maps the term's Shopify category to. Google taxonomy version: `2021-09-21`.
- A term with no good Shopify category has no `shopify` and no `google` link. That is better than a wrong link.
- Never invent ids. Never republish the full Google taxonomy here.
- When Shopify releases a new version: update the ids and paths from the new release, check the crosswalk again, bump `shopify_taxonomy_version`, and run `validate.py`.
