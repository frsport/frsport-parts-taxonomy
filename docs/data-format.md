# Data format and permanent IDs

`data/categories.json` contains the navigation tree. `data/terms.json` contains the parts. Both files include release metadata, license, repository and homepage URLs, and the versions used for external mappings. Their `term_count` and `category_count` fields count all permanent IDs, including redirects. To count current parts or browse nodes, count the records without a `merged_into` field.

## Categories and subcategories

Every active term has one path through exactly two levels of navigation.

| Record | Required fields | Parent |
| --- | --- | --- |
| Top category | `id`, `name`, `description`, `level`, `parent_id` | `level` is `1` and `parent_id` is `null`. |
| Subcategory | Same fields | `level` is `2` and `parent_id` is an active top category ID. |
| Retired node | `id`, `name`, `merged_into` | `merged_into` gives the active category or subcategory ID. |

Names are unique among the children of one parent. A subcategory such as Accessories can appear under several top categories. Use the permanent ID to distinguish them.

## Part terms

| Field | Meaning |
| --- | --- |
| `id` | Permanent FR SPORT part ID. |
| `name` | The plain name a shopper or mechanic uses. Active terms have unique names across the entire taxonomy, ignoring case. |
| `definition` | A short description of the kind of product that belongs here. Describe what the item is and what distinguishes it from similar products. |
| `synonyms` | An array of alternate names, including former primary names. Each synonym appears once, ignoring case. Use an empty array if there are none. A maker's own wording (for example "HPS Cold Air Intake") stays in this array so it remains searchable, and is tagged `brand:<name>` in `data/synonym-sources.json` so the site can list it as a brand name rather than a general synonym. The array order is the published rank: common mechanic names first, brand or rare variants last. |
| `shopper_search` | Optional. Its `names` array contains reviewed complete queries. Each entry must appear in the term name or synonyms. Match the entire query after normalizing case and punctuation. A store can bind an approved query to a specific local product type. |
| `category` | An object with the exact `id` and `name` of the active top category. |
| `subcategory` | An object with the exact `id` and `name` of an active subcategory whose `parent_id` is the term's category ID. |
| `vehicle_types` | An array of applicable types from the list below. Use `["non_vehicle"]` for products that are not vehicle parts, such as apparel, shop merchandise, gift cards and collectables. Do not mix `non_vehicle` with any vehicle type. An empty array is treated the same as `non_vehicle` for older records. |
| `attributes` | Optional. A `position` array lists distinct locations for variants of this part. |
| `shopify` | Optional. An object with the official category's short `id`, full `gid` and full `path`. |
| `google` | Optional. An object with the Google category's string `id` and full `path` from the corresponding Shopify crosswalk. Requires a Shopify mapping. |

Supported vehicle types are `car`, `light_truck`, `hd_truck`, `motorcycle`, `scooter`, `atv_utv`, `snowmobile`, `pwc`, `marine`, `rv`, `bicycle_ebike` and `non_vehicle`.

For parts such as Brake Pads that come in front and rear variants, store `"attributes": {"position": ["Front", "Rear"]}`. Each value describes a possible position for products under the term. A single product can fit a subset. Supported values are `Front`, `Rear`, `Left`, `Right`, `Upper`, `Lower`, `Inner` and `Outer`. Omit `attributes` when there are no known position values. Consult the [naming rules](naming-rules.md) for established part names that contain a position word.

Mapping versions apply at the file level. See the [crosswalk documentation](crosswalks.md).

### Spanish headlight terminology

HELLA uses *faros* for vehicle headlamps in its Spanish technical guide. The complete shopper phrase `faros` selects Headlights (`FRS-T-0140`). Modifiers can identify other parts, such as *faros antiniebla* for fog lights. [HELLA headlamp guide](https://www.hella.com/techworld/mx/informacion-tecnica/iluminacion/faros/) · [HELLA lighting terminology](https://www.hella.com/techworld/mx/lineas-de-producto/iluminacion/faros-principales/)

### Sound damping

Sound damping covers mats, sheets and coatings. The general term is Sound Deadeners (`FRS-T-7326`). A store can prioritize spray for the exact query `sound damping` while also offering sheets. Sheet and mat queries belong to Sound Deadening Mats (`FRS-T-0538`). [Design Engineering damping sheets](https://www.designengineering.com/boom-mat-vibration-damping-material-12-5-x-12-2-sheets/).

Spray-specific names belong to Spray-On Thermal / Acoustic Barriers (`FRS-T-6985`). Design Engineering sells an aerosol for this use. Second Skin sells a sprayable liquid and distinguishes it from a mat. [Design Engineering damping spray](https://www.designengineering.com/spray-on-vibration-damping/) · [Second Skin spray-on sound deadener](https://www.secondskinaudio.com/products/spectrum-liquid)

## Renames, merges and splits

A rename changes the display name and adds the old name to `synonyms`. The term keeps its ID. A move updates its `category` and `subcategory` references together.

When two IDs represent the same part, choose one canonical ID. Keep its mappings on that record, include the old names among its searchable names, and retain relevant positions and synonyms. The retired term carries exactly `id`, `name`, `synonyms` and `merged_into`. Its `merged_into` value points directly to the active term ID. Use the same direct-target rule for retired browse nodes. If a target later merges again, update every redirect that points to it.

For a split, retain the existing ID for the part it still describes and allocate a new ID for each newly distinguished kind of part. Each active term needs its own definition.

## Assigning IDs

Part IDs start at `FRS-T-0001`. Category and subcategory IDs share a sequence starting at `FRS-C-0001`. Each number uses at least four decimal digits with leading zeroes as needed. Maintainers assign the next free number in sequence at merge time. A proposal can use `FRS-T-TBD` until its ID is assigned.

Every issued ID occupies one record permanently, including after a merge. Review new IDs against the highest assigned ID in the relevant file, counting redirects. Validate all data files together with `python3 scripts/validate.py`.

## Unified graph extensions (`FRS-V`, `FRS-B`, `FRS-A`)

See [docs/unified-graph-spec.md](unified-graph-spec.md) for the schema and ID rules of `data/vehicles.json` (`FRS-V-####`), `data/brands.json` (`FRS-B-####`), `data/attributes.json` (`FRS-A-####`), `data/term-attributes.json`, `data/part-applicability.json`, and `data/vehicle-part-edges.json`.
