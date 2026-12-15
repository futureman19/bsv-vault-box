# R5 — two halls on Bennelong Point | Australia v6
Controlling brief: OWNER-REQUEST-R5.md. A miniature architectural elevation across the forward left, the two stepped runs of shell vaults standing above a shared warm sandstone-coloured podium and a narrow blue harbour margin. Pointed projecting brows, converging ribs from paired spring points, contrasting glazed ends and a broad stair distinguish a building from a boat or flower. Keep five original banded meshes as a rear ridge, original kangaroo on right, untouched finish and hardware. No skyline, lettering or bridge on the collectible.

Official references (informational only):
- https://www.sydneyoperahouse.com/our-story/the-spherical-solution — spherical derivation, precast ribs and ceramic tile finish.
- https://www.sydneyoperahouse.com/sites/default/files/collaborodam_assets/utzon-design-principles.pdf pp. 78–79 — structural rhythm and white tiled panels.
- https://www.sydneyoperahouse.com/our-story/creators-project — monumental steps, podium and enclosing glass walls.

Original procedural interpretation: simplified curved sections, exaggerated relief, dark opaque glazing and stylized shoreline. Not measured spherical construction, historical materials or geographic scale. Rear faces and internal construction extrapolated.

## Historical briefs (superseded)
# Australia — Outback sunset revision

Source: `945d263:preview/australia-v4`

Candidate: `preview/australia-v8`

Replace the unattractive all-over orange/blue painted-box treatment with a premium Outback sunset theme. Use deep reddish-brown jarrah timber with subtle wood grain on the body and feet, a matte red-ochre desert lid, antique brass hardware and restrained sunset-gold trim. Keep orange/charcoal geological bands ONLY on the five Bungle Bungle sandstone formations. Preserve the front-facing kangaroo, boomerang working clasp, Southern Cross inlay, box geometry and mechanism. The body must not retain the old bold horizontal blue-gray/orange striping; aim for elegant contrast, readable hardware and no new lid clutter.

Offline only. Preserve prior versions and production. Rebuild and fully verify actual deliverables. Parent visual review required.

## Historical context only — earlier finish and scope superseded

# australia-v4 — Bungle Bungle


Source: `origin/art/australia-v1:preview/australia-v1`

Candidate: `preview/australia-v4`

Keep the existing Bungle Bungle identity and add a clearly recognizable kangaroo with balanced pose, long tapered tail, powerful hind legs, small forearms and alert ears. Preserve the rest of the composition.

## Revision treatment

Preserve the five banded sandstone domes and add a red kangaroo on the front-left edge. Two feet and a five-part tapered tail support a buff-chested silhouette with bent arms, rounded haunches, dark paws and alert ears.

Use the pinned source as the mechanical reference. Front is −Y; all miniature parts move with Lid_Hinge. No lettering, logos, player portraits or promotional imagery. The ornament is an interpretation, not a replica. Geometry, ancestry and placement checks: verify_theme_source.py; screen contribution: verify_visibility.py.

## Historical brief below — superseded where it conflicts

# Australia / Bungle Bungle — frozen pre-model brief

## Research and respectful interpretation
Primary design reference is this written contract, not a supplied concept image.
- WA Department of Biodiversity, Conservation and Attractions: https://www.dbca.wa.gov.au/management/world-heritage-areas/purnululu-national-park-world-heritage-area — describes sandstone cone karst, orange oxidised iron bands and grey cyanobacterial bands where moisture accumulates; records continuing Aboriginal connection to the landscape.
- Australian Government DCCEEW: https://www.dcceew.gov.au/parks-heritage/heritage/places/world/purnululu — describes beehive sandstone towers and thin dark cyanobacterial coatings.
Sources retrieved through web search in this run. Direct extraction backend was unavailable; factual inspiration is limited to the returned source passages. No third-party photographs or textures are copied. This is an invented geological miniature, not a surveyed reconstruction, traditional craft reproduction, Indigenous artwork, or endorsement. Australia is much broader than this selected Western Australian landscape. No sacred symbols or cultural narrative are appropriated.

## Measurable visual contract, written before modeling
- Wide family silhouette: exterior width 3.72, depth 2.38; body z .10–1.56, lid center 1.828 and thickness .30. Continuous five-sided hollow liner inherited from the trimmed Japan mechanism.
- Body: warm ochre sandstone with irregular orange/dark horizontal surface bands, subtle granular normal and roughness maps. Target generated sRGB orange about (175,91,43), charcoal about (57,53,45); orange remains dominant. No wood joints, cedar, moss, glacier, national flag or pasted photo.
- Three compact 512×512 procedural stone maps: color, roughness, normal. Project by dominant face normal with shared world-space coordinates so side faces do not stretch into wood-like grain.
- Lid: same banded sandstone slab, restrained gold corner caps, dark narrow mineral reveal at z 1.618; rear strip narrowed to .08 depth to preserve hinge clearance. Four low stone feet.
- Five separately modeled asymmetrical beehive domes on the lid, from z 1.97 to no higher than 2.90. Cluster offset toward rear (+Y), maximum footprint x ±1.50, y -.65 to .90; tallest rear-central dome. Each has rounded narrowing top, irregular radial fluting and horizontally registered orange/charcoal bands. Gaps separate the towers. No photographic or exact geographic claim.
- Brass family latch/medallion, side ring, seated rear hinge leaves. All lid ornament and caps parented to Lid_Hinge. Front is -Y, rear +Y, right +X. Same inherited Lid_Hinge/Latch_Pivot matrices; release latch 80° first, then lid 105°.
- Source and GLB actual geometry parity under 1e-5 units; finite vertices and zero degenerate triangles. 81 collision samples across every moving/static part and latch/lid, exempt only named original mating bearings. Same-group dome gaps checked separately.
- Standalone HTML strictly <5,000,000 bytes, actual-source-render poster, embedded runtime/GLB/maps, zero external requests. Desktop and 390×844 mobile touch emulation over offline file://: rotation, open/close, reset, reduced motion, corrupt GLB poster and no-JS poster.
- Technical tests can fail and include deliberate negative controls. Visual review of real model screenshots is separate from technical acceptance. No physical-phone performance or photoreal-equivalence claim. At most two focused corrections before final honest limitations.

## Scope
Additive only in preview/australia-v4; shared kit and previous previews read-only. No blockchain, keys, minting, deployment or VPS access. Branch backup only, no merge. Human per-asset review waived by task; deliver after gates, not after art approval.