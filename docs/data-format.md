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
| `category` | An object with the exact `id` and `name` of the active top category. |
| `subcategory` | An object with the exact `id` and `name` of an active subcategory whose `parent_id` is the term's category ID. |
| `vehicle_types` | An array of applicable types from the list below. Use `["non_vehicle"]` for products that are not vehicle parts, such as apparel, shop merchandise, gift cards and collectables. Do not mix `non_vehicle` with any vehicle type. An empty array is treated the same as `non_vehicle` for older records. |
| `attributes` | Optional. A `position` array lists distinct locations for variants of this part. |
| `weight_lb` | Optional. An object with `min`, `mean` and `max` estimated packaged weights in pounds (`lb`), satisfying `0 < min <= mean <= max`. Used as a shipping fallback when an item has no weight and to flag weight outliers. Omitted for digital or non-physical items such as software. |
| `related_terms` | Optional. An array of `{id, name, relation}` links to physically distinct active terms that belong to the same assembly or pair directly with this part (for example `Tie Rod` linking to `Inner Tie Rod` and `Tie Rod End`). |
| `shopify` | Optional. An object with the official category's short `id`, full `gid` and full `path`. |
| `google` | Optional. An object with the Google category's string `id` and full `path` from the corresponding Shopify crosswalk. Requires a Shopify mapping. |

Supported vehicle types are `car`, `light_truck`, `hd_truck`, `motorcycle`, `scooter`, `atv_utv`, `snowmobile`, `pwc`, `marine`, `rv`, `bicycle_ebike` and `non_vehicle`.

For parts such as Brake Pads that come in front and rear variants, store `"attributes": {"position": ["Front", "Rear"]}`. Each value describes a possible position for products under the term. A single product can fit a subset. Supported values are `Front`, `Rear`, `Left`, `Right`, `Upper`, `Lower`, `Inner` and `Outer`. Omit `attributes` when there are no known position values. Consult the [naming rules](naming-rules.md) for established part names that contain a position word.

Because each term groups physically similar items, `weight_lb` stays tight enough to catch mis-entered weights or fill missing product weights.

When physically distinct parts belong to the same parent assembly or are commonly paired (such as `Tie Rod` with `Inner Tie Rod` and outer `Tie Rod End`), link them with `related_terms`. Supported `relation` values are `has_part` (parent or kit includes the linked part; reciprocal `part_of`), `part_of` (component belongs to the linked parent or kit; reciprocal `has_part`), and `paired_with` (mating or complementary sibling part; reciprocal `paired_with`). Every link must point to an active term with its exact canonical `name` and have the matching reciprocal link on the target term.

Mapping versions apply at the file level. See the [crosswalk documentation](crosswalks.md).

## Renames, merges and splits

A rename changes the display name and adds the old name to `synonyms`. The term keeps its ID. A move updates its `category` and `subcategory` references together.

When two IDs represent the same part, choose one canonical ID. Keep its mappings on that record, include the old names among its searchable names, and retain relevant positions and synonyms. The retired term carries exactly `id`, `name`, `synonyms` and `merged_into`. Its `merged_into` value points directly to the active term ID. Use the same direct-target rule for retired browse nodes. If a target later merges again, update every redirect that points to it.

For a split, retain the existing ID for the part it still describes and allocate a new ID for each newly distinguished kind of part. Each active term needs its own definition.

## Assigning IDs

Part IDs start at `FRS-T-0001`. Category and subcategory IDs share a sequence starting at `FRS-C-0001`. Each number uses at least four decimal digits with leading zeroes as needed. Maintainers assign the next free number in sequence at merge time. A proposal can use `FRS-T-TBD` until its ID is assigned.

Every issued ID occupies one record permanently, including after a merge. Review new IDs against the highest assigned ID in the relevant file, counting redirects. Validate both files together with `python3 scripts/validate.py`.
