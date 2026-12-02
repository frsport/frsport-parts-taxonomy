# Unused-terms AGREE drafts, slice 2

Added on 2 December 2026 from the already-agreed unused-terms drafts under `draft/unused-terms` (2,547 AGREE rows, 1,945 unique draft ids, 1,932 unique shopper names after rewrite and intra-slice merges).

Official names, IDs, and descriptions from paid industry catalogs are not in this file or in `data/`. Licensed identifiers were stripped before the public commit. Original draft wording is kept as a synonym when the shopper name was rewritten.

## Counts

- Unique shopper names considered: 1,932
- New terms: 1,905
- Already covered, added as synonyms: 20
- Skipped (not a vehicle or shop part type): 7
- Active terms after this slice: 6,442 (6,543 records including redirects)

## Rules applied

- Plain shopper or mechanic wording
- Position is an attribute unless it is part of the real name
- Exactly two navigation levels, using the current 20-category tree (old family/group names were mapped, then overridden when the name clearly belonged elsewhere, especially shop tools that had been dumped under Filters & Fluids)
- Products under one term should look the same; a draft was added as a synonym only when its rewritten name already matched an existing term or synonym, not when a neighboring part appeared in the draft's synonym list

The 7 skipped names are office or household items that are not a vehicle or shop part type (for example printers and plotters, pocket knives, snow shovels).

Catalog bots can keep classifying against the closest existing term and use the missing-term form when something is still absent.


## Review fixes (2 December 2026)

Clear filing mistakes from this slice were corrected before asking to put it live:

- Restored EVAP (evaporative emissions, not the A/C evaporator) on FRS-T-4693, FRS-T-5613 and FRS-T-5620.
- Merged FRS-T-4954 Window Glass into existing Back Glass (FRS-T-4058).
- Restored Rear on rear parcel-shelf and rear-deck terms FRS-T-5168, FRS-T-5169 and FRS-T-5170, and moved them from Tools & Garage > Storage & Organization to Interior > Dash, Console & Trim.
- Moved FRS-T-5535 Taillight Bulb Carriers and Socket Boards to Lighting > Tail Lights & Signals.
- Moved coolant hardware FRS-T-4819, FRS-T-4820 and FRS-T-5362 to Cooling, Heating & AC > Coolant Hoses & Tanks.
- Restored Rear in established names: Rear Seat Monitoring Camera, Rear Window / Rear Deck hardware, and Rear Cab Fairing Lights. Power Rear Sunshade Relays and Lighted Rear Reflectors already had Rear in the name.

Active terms after these fixes: 6,441 (6,543 records including redirects). Borderline position cases (hatch already being rear; "Upper Engine" as a product phrase) are left for a later Astra review.

Also in this change: "HPS Cold Air Intake" and "HPS Short Ram Intake" stay searchable on FRS-T-0001 and FRS-T-0002, but are tagged as brand names (`brand:HPS`) rather than general synonyms.


## Near-duplicate merges (2 December 2026)

After this slice was rebased onto the live dedupe (PR #25), 11 more slice-2-only duplicates were merged into existing terms. The older id and the common shopper name were kept; the other id redirects.

- FRS-T-5640 Dpf Pressure Sensor Line → FRS-T-3991 DPF Pressure Sensor Lines
- FRS-T-6535 Headlight Wiper Motors → FRS-T-4206 Headlight Wiper Motor
- FRS-T-6387 Transmission Control Valve Springs → FRS-T-1108 Transmission Valve Body Springs
- FRS-T-5500 Wiring Harness Clips and Mounting Hardware → FRS-T-3641 Wiring Harness Clips
- FRS-T-5714 Wiring Harness Retainer Clips → FRS-T-3641 Wiring Harness Clips
- FRS-T-6388 Transmission Valve Bore Plugs → FRS-T-3646 Valve Body End Plugs
- FRS-T-5659 Timing Gear and Chain Idler Bearings → FRS-T-4006 Timing Idler Gear Bearings
- FRS-T-5766 Parking and Backup Cameras → FRS-T-4061 Backup Camera
- FRS-T-5974 Power Steering Assist Control Valves → FRS-T-4262 Power Steering Control Valve
- FRS-T-5616 Secondary Air Pump Mount Bushings → FRS-T-5611 (renamed from Smog Pump Vibration Isolators)
- FRS-T-6437 Differential Repair Sleeves → FRS-T-6395 Differential Seal Repair Sleeves

Active terms after these merges: 6,389 (6,543 records including redirects). PR #24 is still not merged.


## Astra review of leftover filing items (2 December 2026)

Astra Ultra reviewed the nine leftover borderline items. Five names were kept (hatch already implies rear; Upper Engine is a product phrase; Front stays a position on valance end caps and grille crossbars). Three filing changes were applied:

- FRS-T-5142 renamed to Tail Light Access Covers and moved to Lighting > Tail Lights & Signals.
- FRS-T-5602 renamed to End-of-Frame Air Wiring Harness (the established heavy-truck circuit name).
- FRS-T-5774 moved to Electrical & Electronics > Audio, Video & Navigation.
- FRS-T-5947 moved to Tools & Garage > Painting, Welding & Fabrication.
