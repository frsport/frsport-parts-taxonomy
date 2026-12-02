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
