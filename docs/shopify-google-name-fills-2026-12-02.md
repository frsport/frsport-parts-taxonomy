# Shopify and Google mappings replayed by name (2026.12.02)

This slice fills official Shopify 2026-08 categories, and the matching Google 2021-09-21 categories from Shopify’s MIT crosswalk, on terms that already had a reviewed mapping in the pre-reset t3 work.

Mappings are applied by **name**, never by FRS id. After the coverage pass, ids from `FRS-T-4026` onward were reused for different parts, so the old id-keyed table cannot be replayed.

Terms that already had a Shopify mapping are left unchanged.

## Method

1. Load the reviewed t3 term list (4,364 mapped parts) and the official Shopify 2026-08 category paths.
2. For each current unmapped term, if exactly one official Shopify category is attached to an old term with the same name, use that category (and its official path, not a stored path).
3. If the current name also matched a different old term only as a synonym, the same-name match wins. That resolved six cases that would otherwise have been conflicts:

   - Pit Boards → Sporting Goods > Athletics > Coaching & Officiating (not paper products)
   - Radiator Mounting Brackets → Motor Vehicle Cooling Systems (not radiator panels)
   - Radiator Support Covers → Radiator Panels
   - Lap Timers → Stopwatches (not digital dashes)
   - LED Bulb Conversion Kits → Light Bulbs (not headlight retrofit kits)
   - Face Masks → Protective Masks (not only dust masks)
4. A smaller set of synonym-only matches was kept only when the two names are clearly the same part (for example Starter Motor / Starter, Brake Drum / Brake Drums). Five synonym matches were dropped because the inherited category was for a different part: Shop Clipboards, Oil Pump Bushings, Anti-Rattle Clips and Fasteners, Bike Pump Heads and Adapters, and Wiring Harness Support Brackets.
5. Every Shopify id is then given its Google category from the official Shopify-to-Google crosswalk.

## Counts

- Previously mapped: 3,150 / 6,389
- Added in this slice: 804 (794 same-name, 10 same-part synonyms)
- After this slice: 3,954 / 6,389 Shopify and 3,954 / 6,389 Google
- Still unmapped: 2,435 (mostly coverage and slice-2 terms that never had a t3 mapping)
