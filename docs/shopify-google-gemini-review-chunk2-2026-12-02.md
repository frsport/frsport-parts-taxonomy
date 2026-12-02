# Shopify and Google mappings reviewed by Gemini (chunk 2, 2026.12.02)

This slice fills official Shopify 2026-08 categories, and the matching Google 2021-09-21 categories from Shopify’s MIT crosswalk, on the remaining unmapped terms after release 2026.12.02.7.

Gemini 4 Hydrogen High (`agy --model gemini-4-hydrogen-high`) reviewed every remaining draft row. Agreements were accepted. Where Gemini chose a different official Shopify id, that id was used if it exists in the official 2026-08 taxonomy. Terms Gemini marked unsure, or whose change id was not official, were left unmapped.

Already-mapped terms, including the 1,578 terms shipped in chunk 1, were not changed.

## Method

Same as chunk 1: official draft proposals, batched Gemini review with a fixed instruction prefix, then Google categories from the official Shopify-to-Google crosswalk only.

## Counts

- Previously mapped (after 2026.12.02.7): 5,532 / 6,389
- Reviewed in this chunk: 815
- Agreed: 554
- Changed to a different official category: 172
- Left unmapped: 89
- After this slice: 6258 / 6389 Shopify and 6258 / 6389 Google
- Still unmapped: 131 (all Gemini-unsure rows from the full 2,435-term review)

## Full review totals (chunk 1 + chunk 2)

- Reviewed: 2,435
- Agreed: 1,713
- Changed: 591
- Left unmapped: 131

## Sample changes

- Snow Plow Cables (FRS-T-6048): Vehicles & Parts > Vehicle Parts & Accessories > Motor Vehicle Parts > Motor Vehicle Frame & Body Parts → Vehicles & Parts > Vehicle Parts & Accessories > Motor Vehicle Parts
- Snow Plow Fender (FRS-T-6049): Vehicles & Parts > Vehicle Parts & Accessories > Motor Vehicle Parts > Motor Vehicle Frame & Body Parts → Vehicles & Parts > Vehicle Parts & Accessories > Motor Vehicle Parts > Motor Vehicle Frame & Body Parts > Fenders
- Snow Plow Hydraulic Seal Kit (FRS-T-6053): Vehicles & Parts > Vehicle Parts & Accessories > Motor Vehicle Parts > Motor Vehicle Frame & Body Parts → Vehicles & Parts > Vehicle Parts & Accessories > Motor Vehicle Parts
- Snow Plow Pump Motor (FRS-T-6051): Vehicles & Parts > Vehicle Parts & Accessories > Motor Vehicle Parts > Motor Vehicle Frame & Body Parts → Vehicles & Parts > Vehicle Parts & Accessories > Motor Vehicle Parts
- Bumper-Mount Cargo Carriers (FRS-T-4863): Vehicles & Parts > Vehicle Parts & Accessories > Vehicle Storage & Cargo → Vehicles & Parts > Vehicle Parts & Accessories > Vehicle Storage & Cargo > Motor Vehicle Carrying Racks > Vehicle Cargo Racks
- Fifth-Wheel Lube Plates (FRS-T-4929): Vehicles & Parts > Vehicle Parts & Accessories > Vehicle Storage & Cargo → Vehicles & Parts > Vehicle Parts & Accessories > Motor Vehicle Parts > Motor Vehicle Towing
- Fifth-Wheel Slider Actuators (FRS-T-4930): Vehicles & Parts > Vehicle Parts & Accessories > Vehicle Storage & Cargo → Vehicles & Parts > Vehicle Parts & Accessories > Motor Vehicle Parts > Motor Vehicle Towing
- Ramp Carry Handles and Straps (FRS-T-6290): Vehicles & Parts > Vehicle Parts & Accessories > Vehicle Storage & Cargo → Vehicles & Parts > Vehicle Parts & Accessories > Vehicle Storage & Cargo > Motor Vehicle Loading Ramps

## Sample terms left unmapped

- Branch Loppers (FRS-T-6199): Branch loppers are pruning/gardening tools, not vehicle storage & cargo, and no gardening tool category id is provided in the candidates.
- Bunk and Camper Mattresses (FRS-T-5895): Bunk and camper mattresses are bedding/mattresses rather than Vehicle Storage & Cargo, and no mattress category id is in the candidates.
- Long-Reach Grill Lighters (FRS-T-5912): Long-reach grill lighters are BBQ/utility lighters rather than Vehicle Storage & Cargo, and no lighter category id is in the candidates.
- Toe Warmers (FRS-T-5900): Toe warmers are personal heating packs rather than Vehicle Storage & Cargo, and no appropriate category id is in the candidates.
- Utility Shovels (FRS-T-6135): Utility/recovery shovels are tools rather than Vehicle Storage & Cargo, and no general shovel category id is in the candidates.
- Roof (FRS-T-4297): The bare term 'Roof' under Racks, Tents & Awnings is ambiguous between a vehicle roof panel, UTV roof, or tent/awning canopy, and does not fit Carrying Rack Accessories.
- Canned Air Dusters (FRS-T-6077): Canned compressed air dusters are general electronics/shop dusters rather than vehicle cleaning supplies or household feather/cloth dusters.
- Shop Vacuum Edge Guard (FRS-T-6301): A shop vacuum edge guard is a vacuum cleaner part, not a vehicle cleaning product; no vacuum parts category is available.
