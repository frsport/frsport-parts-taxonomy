# Naming parts

Use the name someone would ask for at the counter. A shopper looking for a Battery, Shift Knob or set of Floor Mats should see those words on the part page. Put the part in the right aisle with its category and subcategory. Its name only needs enough detail to identify the item.

## Choosing a primary name

- Start with what the customer sees in the box. Products under one term should look like the same kind of part and fall within a close normal weight range (`weight_lb`), so reference shipping weights stay reliable and outliers stand out. A caliper, a caliper bracket and a caliper rebuild kit are three separate purchases. Call a set a kit when the pieces are sold together for one job.
- Use plain, people-centric car terms with no supplier, salvage-yard or OEM jargon. Write what shoppers type into a search box: `AC Compressor` (not `A/C Compressor`), `Engine Computer` (not `Powertrain Control Module`), `Third Brake Light` (not `Center High Mount Stop Light`), `Trunk Lid` (not `Deck Lid Assembly`), and `Liftgate` (not `Back Door`). Keep acronyms, alternate spellings and technical names in `synonyms`.
- Match natural shopper search popularity for singular vs. plural rather than forcing one rule everywhere: `Brake Pads`, `Bucket Seats`, `Floor Mats`, `Wiper Blades` and `Lug Nuts` are naturally plural, while `AC Compressor`, `Headlight`, `Tail Light`, `Seat Belt`, `Driveshaft` and `Brake Booster` are naturally singular. Keep the alternate form searchable as a synonym.
- Use standard US everyday spellings (`AC` without a slash, `Tail Light`, `Fog Light`, `Seat Belt`, `Driveshaft`, `Light` over `Lamp`, `Transmission` over `Gearbox`, `Gas` over `Petrol`, `Molded` over `Moulded`). Avoid inverted catalog commas (`Oil Pump, Engine`), awkward slashes (`Radio / Cd`), and raw salvage-yard notes (`see also`, `display w image`).
- A loose part and a complete assembly can look and function differently. Give each a clear, non-circular definition that helps someone decide where a listing belongs. Keep former primary names searchable.

## Position

Store Front, Rear, Left, Right, Upper, Lower, Inner and Outer in the position attribute when they describe where a version of the same part fits. Brake Pads can carry Front and Rear. Control Arm Bushings can also carry Upper and Lower. The values describe options across the part type. Fitment for a particular product comes from that product’s listing.

Group the same kind of part across mounting locations. A subframe that supports the front suspension and one that supports the rear suspension share the Subframe ID. Keep former IDs accessible through direct redirects. For a rename, keep the existing ID and preserve the old primary name in its search names.

## Exceptions

Keep a direction in the primary name when the whole expression identifies a distinct component or assembly. Apply the same test to its dedicated service parts. These decisions cover the directional names in the current release.

| Part | ID | Reason |
| --- | --- | --- |
| Downpipe | FRS-T-0037 | The pipe begins at the turbo outlet. Its attachment and place in the exhaust identify a particular section. |
| Front Splitter | FRS-T-0130 | The horizontal blade under the nose divides airflow above and below it. The name identifies that blade. |
| Rear Diffuser | FRS-T-0131 | The expanding channels at the tail guide air out from under the car. Their shape and job define this panel. |
| Rear Main Seal | FRS-T-0219 | The crankshaft exits the engine block at the flywheel or flexplate. The seal at that opening has its own shape, mounting and service procedure. |
| Rear Main Seal Housing | FRS-T-0318 | This housing locates the rear main seal against the engine block. The seal it carries gives the housing its name. |
| Rear Window Wiring Harness | FRS-T-0952 | The back glass has its own loom for the defroster or other equipment. A door glass mechanism uses different wiring. |
| Rear Fog Lights | FRS-T-1650 | This bright, rear-facing warning lamp makes a vehicle visible in fog. A forward fog lamp projects a beam onto the road. |
| Inner Tubes | FRS-T-2173 | The tube is a separate inflatable bladder inside a tire casing. Inner describes the component itself. |
| Rear Sprockets | FRS-T-2881 | The large driven sprocket bolts to the wheel carrier. The smaller drive sprocket fits the gearbox output shaft. |
| Rear Seat Delete Kits | FRS-T-3158 | This kit replaces a removed passenger bench with a platform or panel shaped for that space. |
| Front End Conversion Kits | FRS-T-3405 | The front end is the nose assembly. These kits fit a matched set of panels or trim around that assembly. |
| Rotary Engine Front Cover Gaskets | FRS-T-3762 | A rotary engine’s front cover closes the pulley end of the engine. The gasket follows the outline of that specific casting. |
| Inner Tie Rod | FRS-T-7712 | The long straight rod with an enclosed rack-side ball socket looks completely different from an outer `Tie Rod End` (`FRS-T-0111`). Both link to `Tie Rod` (`FRS-T-4331`) and each other via `related_terms`. |

Front Pipe is the named forward section in an exhaust system that uses one. A Front Lip follows the lower edge of the bumper. Use those names for those specific parts when product evidence calls for them. Check the product geometry before treating a lip as a splitter or a front pipe as a downpipe. An Upper Control Arm may merit its own term when its construction and service parts distinguish it from the lower arm. The current general Control Arm term carries position values. When physically distinct components belong to the same parent assembly or pair directly (such as `Tie Rod`, `Inner Tie Rod` and outer `Tie Rod End`), keep them as separate terms so each stays visually consistent and link them with `related_terms`.

A manufacturer’s service instructions identify the crankshaft seal by its flywheel-end installation. The motorcycle sprocket application chart distinguishes the wheel sprocket from the gearbox sprocket. [Fel-Pro rear main seal guide](https://www.felpro.com/technical/tecblogs/how-to-install-rear-main-seal.html) · [Vortex sprocket application chart](https://www.vortexracing.com/wp-content/uploads/2026/03/Vortex-Sprocket-Gearing-Chart.pdf)
