# Shopify and Google mappings reviewed by Gemini (chunk 1, 2026.12.02)

This slice fills official Shopify 2026-08 categories, and the matching Google 2021-09-21 categories from Shopify’s MIT crosswalk, on terms that were still unmapped after release 2026.12.02.6.

The draft proposals were reviewed by Gemini 4 Hydrogen High (`agy --model gemini-4-hydrogen-high`), one batch at a time. Agreements were accepted. Where Gemini chose a different official Shopify id, that id was used if it exists in the official 2026-08 taxonomy. Terms Gemini marked unsure, or whose change id was not official, were left unmapped.

The already-mapped 3,954 terms were not changed. Mappings were applied by FRS id on the current published list, not from pre-reset history.

This is the first chunk: the first 27 review batches (1,620 terms), which were the low-confidence draft rows. Later batches will follow in a second slice.

## Method

1. A draft proposer suggested an official Shopify 2026-08 category for each unmapped term, using official leaves, sibling examples, and the official Google crosswalk.
2. Gemini reviewed the terms in batches of 60, starting with low-confidence rows, with a fixed instruction prefix and official candidate ids in each prompt.
3. For each term, Gemini agreed, changed the official Shopify id, or left the term unsure.
4. Google categories were filled only from the official Shopify-to-Google crosswalk. Every applied Shopify id in this chunk had a crosswalk row.

## Counts

- Previously mapped: 3,954 / 6,389
- Reviewed in this chunk: 1,620
- Agreed: 1,159
- Changed to a different official category: 419
- Left unmapped: 42
- After this slice: 5,532 / 6,389 Shopify and 5,532 / 6,389 Google
- Still unmapped after this slice: 857, including the 42 unsure terms and the batches that had not finished review when this chunk was cut

## Sample changes

- Bike Rack Locks (FRS-T-5144): Sporting Goods > Outdoor Recreation > Cycling > Bicycle Accessories → Vehicles & Parts > Vehicle Parts & Accessories > Vehicle Storage & Cargo > Motor Vehicle Carrying Rack Accessories > Vehicle Bicycle Rack Accessories
- Bike Rack Straps (FRS-T-5145): Sporting Goods > Outdoor Recreation > Cycling > Bicycle Accessories → Vehicles & Parts > Vehicle Parts & Accessories > Vehicle Storage & Cargo > Motor Vehicle Carrying Rack Accessories > Vehicle Bicycle Rack Accessories
- Bike Rack Wheel Holders (FRS-T-5146): Sporting Goods > Outdoor Recreation > Cycling > Bicycle Accessories → Vehicles & Parts > Vehicle Parts & Accessories > Vehicle Storage & Cargo > Motor Vehicle Carrying Rack Accessories > Vehicle Bicycle Rack Accessories
- Bike Travel Cases (FRS-T-5143): Sporting Goods > Outdoor Recreation > Cycling > Bicycle Accessories → Sporting Goods > Outdoor Recreation > Cycling > Bicycle Accessories > Bicycle Transport Bags & Cases
- Bumper Grille Mounting Brackets (FRS-T-4864): Vehicles & Parts > Vehicle Parts & Accessories > Motor Vehicle Parts > Motor Vehicle Frame & Body Parts > Bumpers → Vehicles & Parts > Vehicle Parts & Accessories > Motor Vehicle Parts > Motor Vehicle Frame & Body Parts > Grilles
- Cab and Body Mount Covers (FRS-T-5135): Vehicles & Parts > Vehicle Parts & Accessories > Motor Vehicle Parts > Motor Vehicle Frame & Body Parts > Bumpers → Vehicles & Parts > Vehicle Parts & Accessories > Motor Vehicle Parts > Motor Vehicle Frame & Body Parts
- Frame (FRS-T-4155): Vehicles & Parts > Vehicle Parts & Accessories > Motor Vehicle Parts > Motor Vehicle Frame & Body Parts > Bumpers → Vehicles & Parts > Vehicle Parts & Accessories > Motor Vehicle Parts > Motor Vehicle Frame & Body Parts
- Grille Crossbar (FRS-T-4959): Vehicles & Parts > Vehicle Parts & Accessories > Motor Vehicle Parts > Motor Vehicle Frame & Body Parts → Vehicles & Parts > Vehicle Parts & Accessories > Motor Vehicle Parts > Motor Vehicle Frame & Body Parts > Grilles

## Sample terms left unmapped

- Protective Work Sleeves (FRS-T-4664): Protective work sleeves are industrial/shop PPE rather than motorcycle helmet parts or vehicle protective gear, and no valid work-safety category ID is in the candidates.
- Respirator Plugs (FRS-T-6175): Respirator plugs are shop/industrial PPE accessories rather than motorcycle protective gear, and no valid work-safety category ID is in the candidates.
- Sanding Gloves (FRS-T-6124): Sanding gloves are shop/bodywork work gloves rather than motorcycle or racing gloves, and no valid work-safety glove category ID is in the candidates.
- Shop Respirators (FRS-T-6213): Shop respirators are industrial/paint PPE rather than motorcycle protective gear, and no valid respirator category ID is in the candidates.
- Supplied-Air Respirator Systems (FRS-T-4662): Supplied-air respirator systems are shop/industrial PPE rather than motorcycle protective gear, and no valid respirator category ID is in the candidates.
- Winter Hard Hat Liners (FRS-T-5898): Winter hard hat liners are work-safety PPE rather than motorcycle protective gear, and no valid hard-hat/PPE category ID is in the candidates.
- Commercial Vehicle Data Tags (FRS-T-6026): Commercial vehicle data tags cover truck, trailer, dolly, and data storage tags, and no confident official category is present in the candidates.
- Fan Ditch (FRS-T-4418): The term 'Fan Ditch' is ambiguous and lacks synonyms or clear context to determine whether it is a cooling fan duct/shroud or a body trim/drain piece.
