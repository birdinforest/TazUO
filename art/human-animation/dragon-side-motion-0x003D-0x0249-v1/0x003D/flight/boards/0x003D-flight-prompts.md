# 0x003D side flight board generation

The three boards use the built-in ImageGen editor with `transparent_background=true`. Each call used its matching `0x003D-flight-board-*-source.png` as the edit target and `art/human-animation/player-hd-v1/dragon-walk-review/reference-master.png` as the style reference. ImageGen returned 1254 × 1254 RGBA. The bake script normalizes each board to 1024 × 1024 before using its corresponding cell's RGB. The `0x0249` flight source pixels match these ten `0x003D` source pixels, so the painted cells are shared while the GraphID and anchors remain separate.

## Board a: frames 00–03

```text
Image 1 is an EDIT TARGET: a transparent 1024×1024 four-cell animation board. Repaint all four dragon sprites separately in their existing quadrants. Cell order: upper left 0x003D flight frame 00, upper right frame 01, lower left frame 02, lower right frame 03. Image 2 is the MATERIAL AND STYLE REFERENCE ONLY: red scarlet layered dragon scales, warm ochre amber translucent wing membranes, ivory horns and wing hooks, hand-painted classic isometric 2D Ultima Online sprite texture. Preserve for EACH cell the exact side-facing leftward pose, head count, wing count, body and tail direction, wing hinge and endpoint positions, silhouette, openings, limb visibility, perspective, position and transparent margins from Image 1. Paint new detailed surface RGB for every visible area, including formerly dark undersides, in the visual style of Image 2. Keep wing bones and membrane separated; scales and membrane veins should follow the moving part across cells. Keep exactly one dragon per occupied quadrant; do not let any part cross a quadrant boundary. No scenery, text, labels, extra parts, glow, shadows, background or grid. Return a single transparent RGBA board with the same four cell positions and dimensions.
```

## Board b: frames 04–07

```text
Image 1 is an EDIT TARGET: a transparent 1024×1024 four-cell animation board. Repaint each of the four side-facing leftward dragons in exactly its own quadrant. Cell order: upper left 0x003D flight frame 04, upper right frame 05, lower left frame 06, lower right frame 07. Image 2 is the approved MATERIAL STYLE REFERENCE only: red scarlet hand-painted scales, warm ochre amber wing membrane, restrained vein texture, bone wing ribs, ivory horns, classic painted isometric Ultima Online sprite. For EACH cell preserve the source pose, head count, neck, tail, wing hinge and tip, folded/extended wing state, body position, limb visibility, silhouette and transparent margins from Image 1. Repaint the FULL dragon surface with rich detailed new colors in the style of Image 2. Keep membrane, wing bones, claws and scales anatomically connected, with painted details tracking the same parts between quadrants. Exactly one dragon per occupied cell. Do not cross quadrant boundaries. Transparent RGBA background; no scenery, text, labels, shadows, glow, additional parts, second heads or grid. Return one complete four-cell board in the same layout.
```

## Board c: frames 08–09

```text
Image 1 is an EDIT TARGET: transparent 1024×1024 animation board with only TWO occupied cells. Upper left is 0x003D side flight frame 08 and upper right is frame 09; the bottom two quadrants MUST stay completely empty and transparent. Repaint just the two dragons in the two top quadrants. Image 2 is a MATERIAL STYLE REFERENCE only: red scarlet hand-painted scales, amber gold wing membranes with subtle veins, reddish wing ribs, ivory horns and claws in classic Ultima Online 2D painted sprite style. Preserve the exact left-facing original pose and location of each dragon: high raised wing, visible lower/far wing, head and neck, trailing tail, limbs, silhouette and transparent margins. Paint all visible surfaces in the approved detailed style, with consistent materials between cells and with the previous flight phases. Exactly one dragon in each top cell, no cross-cell elements. Bottom half totally empty. No background, text, labels, grid, scenery, shadows or glow. Return one transparent RGBA board in the same layout.
```
