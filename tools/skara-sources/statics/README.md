# Skara static sprite masters

These PNGs are registered RGBA masters at four times the logical size. `tools/skara-hd.py` packs them directly and derives preliminary auxiliary textures from the registered art when no authored maps are supplied.

`0E57.png` is the approved Grok Bot v2 albedo. Its four authored maps, `0E57-normal.png`, `0E57-ao.png`, `0E57-roughness.png` and `0E57-faces.png`, are packed with the albedo as a set. This format uses one base face normal. All four maps must be present at the albedo dimensions, with face ID 85 inside the alpha coverage and 0 outside. See the [material generation and verification record](../../../art/skara-static-stump-grok-material-review/README.md).

`0E56.png` (stump, v5), `0E42.png` (wooden chest) and `0E41.png` (metal chest) are approved Grok Bot albedos, each with the same four authored maps packed as a set. `0E56` and `0E42` are registered as wood and `0E41` as metal. The packer assigns metal to every other `metal chest` graphic, such as the mirrored `0E40`. `0E41` was reduced from the master with pixel blending, so its edges keep fractional alpha instead of a stair-stepped cutout. Its face ID 85 still covers every pixel with alpha above 0. `0E41` has no Skara map instance in the resource catalog yet, so the packer does not emit it until the catalog lists one.

`0E43.png` is the approved wooden-chest albedo, accepted from `art/skara-static-chest-grok-fullflow-review/0E43-v12.png`. It is registered as wood and packed with `0E43-normal.png`, `0E43-roughness.png`, `0E43-ao.png` and `0E43-faces.png`. The lid is transverse plates of the body material, and the brass ring sits on the chest's own side. Face ID 85 covers every pixel with alpha above 0. The installed manifest entry keeps width 50, height 62, scale 4, anchor `[-3, -18]` and face normal `(0, 1, 0)`.

`0A0C.png` is the approved wall-torch albedo, accepted from `art/skara-static-torch-0A0C-grok-fullflow-review/0A0C-v3.png`. It is registered as detail and packed with `0A0C-normal.png`, `0A0C-roughness.png`, `0A0C-ao.png` and `0A0C-faces.png`. The wall bar is the back, and the burning end of the stick is the front. Face ID 85 covers every pixel with alpha above 0. The installed manifest entry keeps width 44, height 44, scale 4, anchor `[0, 0]`, face normal `(1, 0, 0)` and `animationBase` 2572. The other flame frames `0A0D` and `0A0E` stay on their previous art.

`1274`–`127C` are nine registered slices of one assembled prop. They use the existing sprite rectangles at the Skara map placements around `(6916, 204, 0)`. The internal cuts overlap slightly where opaque and retain a single owner for fractional-alpha pixels. Review changes to these nine pieces as a group.

To re-cut `chopping-station-master.png`, run this from the TazUO root with the adjacent UO-Memento checkout. Review the staged nine PNGs before replacing the registered sources.

```sh
skara_slices="$(mktemp -d)"
python3 tools/skara-slice-chopping-station.py \
  ../UO-Memento/art/skara-resource-catalog/catalog.json \
  tools/skara-sources/statics/chopping-station-master.png "$skara_slices"
```

## Current artwork references

The registered PNGs use the corresponding source sprite as ImageGen's image reference. The chopping station uses the original nine-part assembly. The selected raw drafts are in UO-Memento under `art/hd-2d-ingame/skara-hd/reference-redraw-review/`:

- `0E57-revised.png` archives an earlier version that kept the cut face and bark while drawing the roots and chips closer together.
- `0B24-revised.png` keeps the shaft and yellow glass while balancing the width of the roof and foot. The second edit corrected the roof width after the first widened it too far.
- `076C-draft.png` retains the warm, low sandstone block. The raw draft was retained after the silhouette check.
- `1274-127C-revised.png` has a smaller axe head and slimmer handle. The entire prop is registered before slicing.

The installed comparison is `art/hd-2d-ingame/skara-hd/skara-four-static-installed-v3.png`. The raw drafts are useful for future registration changes. The registered master and numbered PNGs in this repository are the build inputs.

## First iteration prompts

### Oak stump · 0E57

Generate one original transparent PNG game sprite: a low cut weathered oak stump, no axe. Isometric RPG camera looking down 30 degrees, full object with a wide exposed oval sawn top, four irregular flaring roots, a few detached bark chips. Three to five bold eccentric visible growth rings and a hairline split across the pale honey-colored cut face, sharp separation at the bark lip, dark warm brown fibrous bark, highlights on individual wood ridges. Draw crisp individual shapes, restrained texture, semi-realistic hand-painted game asset. Sprite silhouette moderately compact, width about 1.02 times height. Neutral daylight from upper left, no ground, no cast shadow, no surrounding scene, no labels, no glow. Distinct original design. Fill the canvas with a small transparent margin.

### Iron lamp · 0B24

Generate a single original transparent game sprite: tall, very slender blackened wrought-iron fantasy streetlamp, full post with integrated small metal foot. Isometric 2D RPG orthographic camera looking slightly down, two sides visible. Overall silhouette width is close to one quarter of height, a straight slender dark midnight-blue/charcoal post, foot centered beneath the post. Lamp head in upper quarter, compact roof with a pointed hexagonal finial, two individually outlined bright golden amber glass panes, glow contained within the panes, dark central iron mullion. A pair of short simple curved brackets above a collar. Sharp clean dark contours and thin steel-blue specular accents. The shaft is about 55 percent of total height. Ornamental but distinct original design, painterly precise game sprite, full object, transparent background, no floor/plinth or cast shadow, no halo, no text.

### Sandstone · 076C

Generate one original transparent PNG modular game sprite: single medieval weathered pale grey-beige sandstone square masonry pillar block. Strict orthographic isometric RPG view, projection where top diamond upper and lower vertices are centered and diamond side edges run exactly at 45 degrees screen slope, east and west corners are aligned at the same height. Overall width to height about 0.70. Four small cap slabs form one perfect square cap (each individually visible with narrow crisp dark mortar seams in a cross), below cap one square upright masonry pillar segment whose rectangular side planes have subtle individual ashlar seam and bevel lines. Cap edge and pillar vertical edges aligned at outer corners, an unbroken straight vertical silhouette with crisp planes. Direct neutral daylight from upper left, clear brighter top versus two different darker side planes. Subtle chisel marks and low contrast mineral grain inside each stone, no large cracks. Full object isolated, true alpha, no floor or cast shadow, no text, original design.

### Chopping station · 1274–127C

Generate one original transparent PNG isometric medieval RPG prop sprite. Show the fully assembled compact chopping station from the orthographic 2D RPG camera, centered, full object. A low square oak plank platform has a clean 45-degree isometric diamond footprint with its four vertices at 12, 3, 6 and 9 o'clock, all edges straight at plus/minus 45 degrees, showing shallow straight sidewalls and wooden bevels. Surface divided into clearly delineated golden brown planks. On the center of the platform sits a compact dark split-log chopping block with very sparse dull burgundy stains on the cut top, no gore. A simple asymmetric iron woodcutting axe rests lodged diagonally on the block, its steel blade to the upper right of the center of the block and long dark wooden handle extending diagonally up and left. Crisp light along the blade bevel, faceted steel, distinct wood grain; keep the plank seams crisp and clear. Platform is visually the largest part and the axe stays within its width. Neutral daylight upper left, semi-realistic hand-painted sharp game art, new original artwork. No ground, no other objects, no cast shadow outside the asset, no words or border. Small transparent padding.

#### Handle revision

Edit the supplied original isometric chopping-station game sprite. Keep the platform, timber chopping block, metal blade, colors, viewing angle, transparent background, and entire arrangement. Change only the wooden axe handle to a narrow absolutely straight shaft with a small rounded smooth end, no flared cap and no curvature. Rotate the handle upwards about 20 degrees around its connection to the axe head, so it points toward 10:30 and ends above and more directly over the center-left of the wooden platform; keep the endpoint between 37% and 43% of the canvas width, farther right than it is now, and about 6–8% from the top. Natural proportions, sharp boundaries, preserve whole asset and true alpha, no text.
