# Data format and ID scheme

## Files

- `data/terms.json`: object with metadata (`name`, `version`, `license`, `term_count`, taxonomy versions) and `terms` (array).
- `data/categories.json`: same metadata and `categories` (array).

## Term (`terms[]`)

```json
{
  "id": "FRS-T-0001",
  "name": "Cold Air Intake",
  "synonyms": ["CAI", "Cold Air Intake Kit"],
  "family": {"id": "FRS-C-0001", "name": "Intakes"},
  "group": {"id": "FRS-C-0002", "name": "Cold Air Intakes"},
  "vehicle_types": ["car", "light_truck"],
  "shopify": {"id": "vp-1-4-23", "gid": "gid://shopify/TaxonomyCategory/vp-1-4-23", "path": "Vehicles & Parts > ... > Motor Vehicle Air Intake"},
  "google": {"id": "899", "path": "Vehicles & Parts > Vehicle Parts & Accessories > Motor Vehicle Parts"}
}
```

- `name`: one best shopper or mechanic name. Unique across all terms (case-insensitive).
- `synonyms`: other common wordings. No duplicates. Brand-generic words only, except well-known product names shoppers search for.
- `family` / `group`: must exist in `categories.json`; the group's `parent_id` must be the family.
- `vehicle_types`: only `car`, `light_truck`, `hd_truck`, `motorcycle`, `scooter`, `atv_utv`, `snowmobile`, `pwc`, `marine`, `rv`, `bicycle_ebike`.
- `shopify`: optional. Official Shopify Standard Product Taxonomy category (version in metadata).
- `google`: optional, only when `shopify` is set. From the Shopify-to-Google crosswalk for that Shopify category.
- No other fields are allowed.

## Category (`categories[]`)

`{"id": "FRS-C-0002", "level": 2, "name": "Cold Air Intakes", "parent_id": "FRS-C-0001", "description": "..."}`. Level 1 is a family (`parent_id` null). Level 2 is a group under a family.

## ID scheme

- Part types: `FRS-T-` plus a zero-padded number (`FRS-T-0001` … `FRS-T-4025`). Next free id at release 2026.12.01: `FRS-T-4026`.
- Tree nodes: `FRS-C-` plus a zero-padded number.
- Ids are assigned by maintainers at merge time, in order, with no gaps. Contributors may use `FRS-T-TBD`.
- Ids are permanent. A retired id is never reused. Renaming a term keeps its id.
- The ids are our own. Do not copy id schemes from any other catalog into the `FRS-` namespace.
