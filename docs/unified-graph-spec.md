# Unified Commerce Graph: Vehicles, Brands, Attributes & Part Applicability

This specification extends the FR SPORT Parts Taxonomy into a single open catalog graph (published under **CC BY 4.0** for data/documentation in `LICENSE`, and **MIT** for code in `LICENSE-CODE`) linking **Parts** (`FRS-T-####`), **Canonical Brands** (`FRS-B-####`), **3-Level Vehicles** (`FRS-V-####`), and **Product Attributes / Metafields** (`FRS-A-####`) — using only plain shopper wording, public-domain government data (NHTSA vPIC, Japan MLIT, Canada NRCan), and open-licensed references (Wikipedia `CC BY-SA 4.0`).

---

## 1. Why one unified graph instead of multiple separate catalogs

Legacy automotive catalog standards split vehicles, parts, attributes, brands, and fitment into six separate databases and explode every cab, bed length, wheelbase, engine, and appearance trim into thousands of vehicle variants. That creates two everyday problems for shops and shoppers:

1. **Combinatorial vehicle bloat:** A truck shopper buying floor mats, wiper blades, or an intake does not need to wade through hundreds of cab-by-bed-by-trim combinations when parts do not split on them.
2. **Name & brand mismatch:** Official records say `"MX-5"`, `"Impreza (WRX STI)"`, `"Chevrolet"`, `"Volkswagen"`, or `"Dorman - HELP!"`, while customers type `"05 sti"`, `"miata"`, `"chevy"`, `"vw"`, or `"dorman stud"`.

Our approach reverses that:

- **Shop-facing simplicity first:** Keep the vehicle tree strictly **3 levels** (`Year → Make → Model`), keep one **short canonical title per brand**, and use plain counter names everywhere.
- **Promote only what matters:** Important performance or mechanically distinct trims (`WRX`, `STI`, `F-150 Raptor`, `Mazdaspeed Miata`) live directly at Level 3 (`Model`). Appearance/comfort trims (`Base`, `Touring`, `Limited`, `XL`, `XLT`) collapse into the parent model.
- **Clarify only when a part needs it:** Truck bed length or cab style is stored as a **part-driven fitment facet** on terms that care about it (such as `Tonneau Cover`), instead of multiplying every truck into hundreds of vehicles.
- **Keep official provenance in crosswalks:** Every vehicle and model keeps explicit references back to NHTSA vPIC (`Make_ID`, `Model_ID`, official model/trim names), MLIT Japan (`車名`, `型式`, `原動機`), NRCan Canada, and Wikipedia (`url`, `pageid`, `revid`).

---

## 2. Canonical Brands (`data/brands.json`, `FRS-B-####`)

A single brand registry serves **both** vehicle makes (`vehicle_make`) and aftermarket/OEM part brands (`part_brand`), because makes like `VW` and `Chevy` are also OEM part brands, while aftermarket brands like `Dorman`, `Whiteline`, and `HPS` live alongside them.

### Rules
- **One canonical record per brand:** Sub-lines (`Dorman - HELP!`, `Dorman OE Solutions`, `Dorman - First Stop`) and long corporate forms (`Dorman Products, Inc.`, `Chevrolet`, `Volkswagen`) belong in `official_name`, `synonyms`, `sub_brands`, and `notes`.
- **Short, recognized title:** Use the short name people type and say at the counter (`Dorman`, `Whiteline`, `HPS`, `Chevy`, `VW`, `Subaru`, `Mazda`, `Nissan`, `Ford`, `Honda`, `Tesla`).
- **Supplier line-card normalization:** Distributor and manufacturer line-card strings — slash groupings, corporate divisions, and catalog labels — belong in `synonyms`, `sub_brands`, and `notes` under each short canonical brand (e.g., `Mann` ← `Mann-Filter`, `GKN` ← `Löbro/GKN`, `Cohline` ← `Cohnen`, `MagnaFlow` ← `Car Sound`, `Spicer` ← `Dana Spicer Drivetrain Products` / `Spicer Select`, `Clay Smith` ← `Mr. Horsepower` / `Nic Woods Racing`, `AFR` ← `Airflow Research (AFR)`, `Kroil` ← `kano Labs/Kroil`, `Torq-Masters` ← `Aussie Locker` / `TORQ Locker`, `PWR` ← `C&R Racing`, `TeraFlex` ← `Falcon Shocks`, `Holley` ← `Brawler` / `PROConnect` / `RetroBright`), while keeping distinct companies separate (`Koyo` bearings vs `Koyorad` radiators, `ICON Pistons` vs `ICON Vehicle Dynamics`, `Wagner` vs `Wagner Tuning`, `Walker` vs `Walker Radiator`, `APEX Chassis` vs `Apex`, `Axiom Supply` vs `Axiom`, `Trail Gear Oasis` vs `Trail Gear`).
- **Permanent IDs:** Sequential `FRS-B-0001`, `FRS-B-0002`, ... with `merged_into` redirects if two brand records ever merge.
- **Bidirectional site links:** Existing `brand:<name>` tags on part synonyms (`brand:HPS`) link directly from `/t/<id>/` to `/b/<FRS-B>/`, and each `/b/<FRS-B>/` brand page links back to all referencing parts and vehicles.

---

## 3. Vehicles: 3-Level YMM (`data/vehicles.json`, `FRS-V-####`)

The storefront dropdown and counter workflow is strictly 3 levels:

```text
Year (e.g. 2005)  ──▶  Make (FRS-B-####, e.g. Subaru)  ──▶  Model (FRS-V-####, e.g. STI)
```

### Rules
1. **Colloquial `name` in Level 3:** Use `Miata` (not `MX-5`), `GTI` (not `Golf GTI`), `STI` (not `Impreza WRX STI`). Keep official NHTSA/badge strings in `synonyms` so searching `"mx-5"`, `"mx5"`, `"golf gti"`, or `"wrx sti"` still lands on the right vehicle.
2. **Trim promotion criteria ("only if it's important"):**
   - **Promote to its own `FRS-V-####` Model** when shoppers treat it as its own identity **and/or** major mechanical systems (drivetrain, engine, forced induction, brakes, suspension) differ materially from the base car:
     - `2005 Subaru`: `Impreza`, `WRX`, `STI`
     - `2004–2005 Mazda`: `Miata`, `Mazdaspeed Miata`
     - `2020 Ford`: `F-150`, `F-150 Raptor`
   - **Collapse into the parent Model** when differences are minor trim/package options (`Base`, `Limited`, `Touring`, `XLT`, `Lariat`, `SV`, `Sport`). Record collapsed official trims in the crosswalk for VIN/lookup clarity.
3. **Year-scoped `generations` (not a 4th dropdown level):**
   - Each model stores `years` (explicit integers, accurately omitting skipped years such as no 1998 US `Miata`) and optional `generations` (`code`, `years`, `aliases`, and generation-specific `traits`).
   - Searches like `"05 sti"`, `"gdb sti"`, `"blobeye"`, `"na miata"`, or `"s14 240sx"` resolve directly to the exact year span without adding a 4th picker level.
   - A generation can narrow coverage to a nonempty subset of the model's `markets`. Omit this field to inherit the model markets.
     With a market selected, keep each year covered by at least one visible generation. Years with no generation detail stay available.
     Put regional nicknames on the generation. Model synonyms apply to all years and markets.
     For example, the A80 Supra was still on sale in Japan in 2002. A US search for that year excludes the Supra.
4. **Anti-bloat truck rule:**
   - `F-150` and `Silverado` remain single Model entries per year (aside from distinct performance models like `F-150 Raptor`).
   - Optional `fitment_facets` on the model (`["bed_length", "cab_style"]`) tell storefront filters which clarifiers *can* matter when a selected part requires them.

### Markets & Official Vehicle Crosswalks
- **`markets` tag on `vehicles.json`**: Optional array of market/class codes (`US`, `CA`, `MX`, `JP`, `EU`, `UK`, `AU`, `ME`, `KR`, `TRACK`) so 25-year JDM imports (`JP`), Canada/Mexico models (`CA`, `MX`), European/UK platforms (`EU`, `UK`), Australia and New Zealand (`AU`), Gulf and Middle East (`ME`) and Korea (`KR`) models, and race cars (`TRACK`) stay searchable cleanly without polluting everyday domestic YMM pickers.
- **`data/crosswalks/nhtsa-vehicles.json`**: Maps each US `FRS-V-####` by year span to NHTSA vPIC `make_id`, `make_name`, `model_id`, `model_name`, and `official_trims`. Handles upstream shifts automatically (for example, NHTSA places `WRX STI` under `Impreza` in 2004–2014 and under `WRX` in 2015–2021, while FR SPORT keeps `STI` continuous).
- **`data/crosswalks/mlit-vehicles.json`**: Maps both current Japanese domestic models (kei cars/trucks, passenger cars, MPVs, commercials) and 25-year-importable models back to official **MLIT Japan (国土交通省)** type-designation sheets (`車名`, `通称名`, `型式` katashiki, and `原動機` engines under PDL 1.0), covering 100% of Japanese-automaker MLIT entries in the cached snapshot.
- **`data/crosswalks/canada-nrcan-vehicles.json`**: Maps Canada-market models back to **Natural Resources Canada (NRCan)** Fuel Consumption Ratings model records under the Open Government Licence - Canada.
- **`data/crosswalks/wikipedia-vehicles.json`**: Stores Wikipedia `title`, `url`, `pageid`, `revid`, and `CC BY-SA 4.0` attribution for non-US / JDM / European / Mexican vehicles, factory race cars, pre-1981 classics, and enthusiast chassis codes.
- **`data/crosswalks/maker-vehicles.json`**: Links kit cars, low-volume cars and race classes to a public page of the maker or sanctioning body (`title`, `url`, `retrieved`). Links only, no copied text.

### Race cars and kit cars
- **Race classes** that many chassis shops build (`Sprint Car`, `Midget Car`, `Dirt Late Model`, `Dragster`) use the make `Race Car` and the class as the model. The make is not a company; its brand record says so.
- **Race cars from a named maker** stay under that maker (`Porsche 911 GT3 Cup`, `Mazda Global MX-5 Cup`, `Radical SR3`).
- Race classes have no model year, so every `Race Car` model carries every year the taxonomy covers (now 1920-2027). Extend them together with the newest model year; `test_graph.py` checks this.
- **Kit cars** use the kit maker as the make and the years the maker sold the kit. A finished car can be titled under another year, such as the donor car or the car it copies. Use the kit years, not the title year.
- **`factory_race_car`** means built or fully rebuilt for racing: cage and harness, no airbags. It covers race classes made from street cars, such as `Street Stock`. On race cars `gasoline` also covers spark-ignition engines on methanol or nitro.

---

## 4. Product Attributes / Metafields (`data/attributes.json`, `FRS-A-####` & `data/term-attributes.json`)

Open a part type and select **Download blank spec sheet (CSV)** under **Product metafields**.
The sheet lists the part's `product_spec` fields in binding order. Vehicle filters stay separate.
Record one variant per sheet. Keep its evidence with each value. Leave unknown values blank.
Use the part ID and attribute ID for joins. Keep the stable handle when a display label changes.
The unit gives the collection target. Preserve original units, test conditions and qualifiers with the evidence.
Do not infer unit conversions, product claims or comparison eligibility from a label.

[Brake Fluid](https://taxonomy.frsport.com/t/FRS-T-0176/) distinguishes bottle volume from package quantity and dry from wet boiling points.
Manufacturer references include [ENDLESS](https://endless-sport.co.jp/products/chemical/index_rf650_series.html)
and [Motul](https://azupim01.motul.com/media/motulData/DO/base/rbf_600_factory_line_en_fr_motul.pdf).
These definitions contain no product values.
Marketplace applications can join the same term to its [eBay mapping](crosswalks.md).
Check the live listing category before mapping an attribute to a marketplace field.


Every `FRS-T-####` part type can declare typed attributes modeled like Shopify metafields without altering `data/terms.json` compatibility:

- **Definitions (`data/attributes.json`)**: Permanent `FRS-A-####` IDs with `handle`, `name`, `value_type` (`enum`, `boolean`, `number`, `text`), optional `unit`, allowed `values`, and `scope` (`product_spec` vs `fitment_facet`). Covers wheel dimensions & bolt pattern (`PCD`), rotor size & surface style, spring rate & damping adjustment, injector flow (`cc/min`), clutch disc diameter, AN line sizing, sensor pin count, bulb size & Kelvin temperature, trailer hitch class, safety homologation (`FIA`/`SFI`/`DOT`), and conditional truck bed/cab fitment facets.
- **Term bindings (`data/term-attributes.json`)**: Lists which `FRS-A-####` attributes apply to each `FRS-T-####` term (for example: `Brake Pads` carries `position`, `brake_pad_compound`, `wear_sensor_included`; `Wheel Stud` carries `position`, `material`, `finish`, `thread_size`, `knurl_diameter_mm`, `under_head_length_mm`; `Lug Bolts` carries `thread_size`, `wheel_lug_seat_type`, `under_head_length_mm` and more; `Tonneau Cover` carries `material`, `color`, and the conditional facet `bed_length`).

---

## 5. Car ↔ Part Applicability Graph

Instead of maintaining a sparse `12,518 × 20,000` matrix, vehicle-to-part applicability combines **trait rules** with **explicit overrides**:

1. **Vehicle traits** (on `vehicles[].traits` and `generations[].traits`):
   - Powertrain (`gasoline`, `diesel`, `hybrid`, `ev`), engine architecture (`piston`, `rotary`, `boxer`), aspiration (`naturally_aspirated`, `turbocharged`, `supercharged`), drivetrain (`fwd`, `rwd`, `awd`, `4wd`), transmission (`manual`, `automatic`, `dct`, `cvt`, `sequential`), steering & chassis (`rear_disc`, `rear_drum`, `hydraulic_ps`, `eps`, `coil_spring`, `leaf_spring`, `air_suspension`), and regional/track markers (`rhd`, `lhd`, `kei`, `factory_race_car`).
2. **Part applicability rules (`data/part-applicability.json`)**:
   - Each rule attaches `requires_all`, `requires_any`, and `excludes` trait conditions to an `FRS-T-####` term (plus optional `fitment_facets` like `bed_length` and `cab_style`).
   - Example: `Spark Plugs` (`FRS-T-0156`) requires `["gasoline"]` or `["hybrid"]` (excluding `diesel`, `ev`); `Turbocharger` (`FRS-T-0019`) requires `["turbocharged"]`; `Rotary Engine Rotor` (`FRS-T-5696`) requires `["rotary"]`; `Glow Plugs` (`FRS-T-0226`) requires `["diesel"]`; `High Voltage Battery Pack` (`FRS-T-4485`) requires `["ev"]` or `["hybrid"]`.
3. **Explicit edge overrides (`data/vehicle-part-edges.json`)**:
   - Direct `include` or `exclude` links between `(vehicle_id, year_span)` and `term_id` for exceptions that traits alone do not capture (for example, `2004–2007 Subaru STI` and `2003–2006 Mitsubishi Evo` include `Intercooler Sprayers`; `2015–2026 WRX` uses a timing chain instead of a timing belt; air-cooled `VW Vocho` excludes liquid radiators and water pumps; `Nissan GT-R` DCT transaxle excludes dry clutch/master cylinder components).

---

## 6. Joint Submissions ("Either or Both") & Verification

Because parts, vehicles, brands, attributes, and graph links live in one repository:

- A single proposal can submit a batch of operations (`add_term`, `add_brand`, `add_vehicle`, `set_vehicle_traits`, `attach_term_attributes`, `link_part_vehicle`, `exclude_part_vehicle`) in one review pass and one PR.
- Run `python3 scripts/validate.py`, `python3 scripts/test_graph.py`, `python3 scripts/test_explorer.py`, and `python3 scripts/build_site.py` before opening a PR.
