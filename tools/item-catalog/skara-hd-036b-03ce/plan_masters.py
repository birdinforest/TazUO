"""Prepare native source references and authored, material-family master prompts."""
from batch_prepare import OUT, read, write
from PIL import Image

GROUPS = (
 ("tent", "undyed pale weathered linen and oiled wooden tent pole", "036B 036C 036D 036E 036F 0370 0371",
  ["single extremely narrow straight vertical rope-wrapped tent upright","curving triangular left-falling canopy with pole on right","right-falling mirroring canopy with pole on left","narrow hanging sheet with descending top edge left-to-right and right pole","opposite hanging sheet with left pole","short upward right-sloping hanging linen, no visible pole","short downward right-sloping hanging linen, no visible pole"]),
 ("patch", "cord and linen hand-sewn repair patches", "0372 0373 0374 0375 0376 0377",
  ["tiny round loose ring of tan stitches with hole","tall tilted elongated loop of tan stitches with hole","tiny round loose ring of tan stitches with hole, different lacing","tiny tilted ring of tan stitches with hole","tall tilted elongated loop of tan stitches with hole, different lacing","tiny low circular ring of tan stitches with hole"]),
 ("dagges", "beaten slate-gray metal eave fittings", "0378 0379 037A 037B 037C 037D",
  ["descending right-sloping short beam with three visible downward triangles beneath it","ascending right-sloping beam with three downward triangles","plain short descending narrow bar, one face and bevel","plain short ascending narrow bar, one face and bevel","descending plain narrow bar, length of the cell's subject outline","ascending plain narrow bar, length of the cell's subject outline"]),
 ("plaster-braced-a", "cream lime plaster in dark walnut half timber framing", "037F 0380 0381 0383 0384 0385",
  ["two V-shaped faces meeting at low front corner, each with wood diagonal brace","single descending right-sloping panel with diagonal timber brace","single ascending right-sloping panel with diagonal timber brace","two V-shaped faces meeting at low front corner, one clearly visible diagonal per face","single descending right-sloping panel with alternate diagonal","single ascending right-sloping panel with alternate diagonal"]),
 ("plaster-braced-b", "quiet rough ivory plaster with warm chestnut framing", "0386 0387 0388 0389 038A 038B 038C",
  ["single descending tall panel with diagonal in the source direction","single ascending tall panel with diagonal in the source direction","single descending tall panel with diagonal, simplified end-cap framing","single ascending tall panel with diagonal, simplified end-cap framing","two plaster faces meeting in V, mainly upright timber joints","single narrow descending wall, plain plaster with timber post","single narrow ascending wall, plain plaster with timber post"]),
 ("plaster-solid-a", "aged pale lime plaster and dark chestnut caps, no diagonal braces", "038D 038E 038F 0390 0391 0392",
  ["solid V corner with two undecorated plaster faces","plain descending solid wall, dark horizontal caps","plain ascending solid wall, dark horizontal caps","plain descending wall with sparse worn lime texture","plain ascending wall with sparse worn lime texture","V corner wall, aged plain plaster"]),
 ("plaster-solid-b", "old cream lime plaster in warm chestnut edge caps", "0393 0394 0395 0396",
  ["plain descending solid wall","plain ascending solid wall","plain descending solid wall with the edge treatment of its source slot","plain ascending solid wall with the edge treatment of its source slot"]),
 ("plaster-arches", "cream plaster and wood trim arch segments with real open negative space", "0397 0398 0399 039A 039B 03A0",
  ["thin tall V corner pillar with two rising wooden cap arms","tall narrow ascending arch jamb with post below cap","short descending overhead quarter arch, open below, no tall pillar","tall narrow descending arch jamb with post below cap","short ascending overhead quarter arch, open below, no tall pillar","thin V arch junction with warm chestnut cap and long central post"]),
 ("timber", "solid warm chestnut carpentry and small timber end grain", "0382 039C 039D 039E 039F 03B6",
  ["slender tall single squared vertical post with cap","V-shaped low corner molding, two diagonal bars connected, no wall below","single short descending right diagonal molding","single short ascending right diagonal molding","tiny single diamond end cap end-grain block","extremely slender single vertical fence post"]),
 ("metal", "dark brushed iron and muted flat silver", "037E 03A3 03A4 03B1 03B2",
  ["closed narrow gray metal wall descending to right with beveled horizontal upper and lower seams","flat opaque square gray plate rotated as isometric diamond","open steel lattice floor grate rotated as isometric diamond with clear transparent rectangular holes","tall thin ascending single gray metal door with round embossed center motif, solid panels","tall thin descending single gray metal door with round center embossing, solid panels"]),
 ("console", "dark smoked glass with dull silver sheet steel angled console body", "03A1 03A2",
  ["small upright control terminal facing one diagonal, beveled screen enclosure and tiny green blue lights","mirrored upright control terminal facing opposite diagonal, beveled screen enclosure and tiny green blue lights"]),
 ("rope-pier", "oak cross-cut pier posts with natural hemp and slight dark-teal water splash", "03A5 03AA 03AB 03AC 03AD 03AE 03AF 03B0",
  ["single short cylindrical bare oak pier post with end grain atop","cylindrical pier post with two round close-wound rope rings and no loose tail","cylindrical pier post with diagonal rope wrap and short loose end","cylindrical pier post with opposite diagonal rope wrap","cylindrical pier post with prominent rope tails","bare cylindrical oak pier post with blue-gray splash at base, no rope","another bare oak pier post with slightly different splash at base","bare cylindrical pier post with the broadest blue-gray splash at base"]),
 ("rope-fence", "natural hemp rope and brown unpainted timber fencing", "03A6 03A7 03A8 03A9 03B3 03B4 03B5",
  ["single taut loose straight thin rope diagonal falling to right","straight thin rope rising to right","straight thin rope falling to right, original length","straight thin rope rising to right, original length","low V-corner fence of individual vertical narrow wood stakes","single descending fence segment of vertical narrow wood pickets","single ascending fence segment of vertical narrow wood pickets"]),
 ("rubble", "weathered ochre limestone rubble in original pile footprints", "03B7 03B8 03B9 03BA 03BB 03BC 03BD 03BF",
  ["narrow diagonal heap of several stones","irregular low V-shaped jumble with standing stones at both ends","low angled clusters with a bigger stone at upper right","mirroring low angled clusters","small squat narrow heap","small isolated chunky rock","small irregular narrow heap with high shoulder","squat V-shaped partially intact ruined wall, preserve upper corner"]),
 ("rough-stone-low", "rough ochre split limestone wall masonry", "03BE 03C0 03C1 03C2 03C3 03C4 03C5 03C6",
  ["low V corner stone wall two joined sides","low descending stone wall panel","low ascending stone wall panel","very narrow low stone end post","broken low slab with uneven silhouette descending on one end","broken low slab with opposite descending shoulder","rising uneven ruined wall fragment part","opposite rising uneven ruined wall fragment part"]),
 ("rough-stone-high", "weathered ochre squared limestone block masonry", "03C7 03C8 03C9 03CA",
  ["tall solid V stone wall corner","tall solid descending wall leaf","tall solid ascending wall leaf","tall thin stone end column"]),
 ("rubble-mortar-high", "warm cream mortar and small rounded honey limestone setts", "03CB 03CC 03CD 03CE",
  ["tall V wall corner faced with small mottled setts in pale joints","tall narrow descending wall faced with small rounded setts","tall narrow ascending wall faced with small rounded setts","tall slim single end pillar with same small rounded setts"]),
)


def main():
    items = read(OUT / "items.json")
    result = {}
    total = set()
    for index, (kind, material, ids, parts) in enumerate(GROUPS, 1):
        ids = ids.split()
        assert len(ids) == len(parts) and not total.intersection(ids)
        total.update(ids)
        cols = 2 if len(ids) in (2, 4, 7, 8) else 3
        rows = (len(ids) + cols - 1) // cols
        w, h = (480, 290) if cols==2 else (420, 425)
        key = f"{index:03d}"
        frame = Image.new("RGBA", (cols*w, rows*h))
        cells = {}
        for i, (g, part) in enumerate(zip(ids, parts)):
            x,y = i % cols * w,i // cols * h
            with Image.open(OUT / items[g]["source"]) as im:
                art = im.crop(items[g]["bbox"])
            scale = min((w-118)/art.width, (h-72)/art.height)
            art = art.resize((round(art.width*scale),round(art.height*scale)), Image.Resampling.NEAREST)
            frame.alpha_composite(art,(x+(w-art.width)//2,y+(h-art.height)//2))
            cells[g] = {"referenceRect": [x,y,x+w,y+h], "row":i//cols+1,"column":i%cols+1,"structure":part}
        ref = OUT / f"reference-boards/{key}-master.png"
        frame.save(ref)
        prompt = (
          f"Generate one original painted production master sheet for modular game scenery. "
          f"Transparent alpha background. Exact {cols} columns × {rows} rows of equal cells filling the canvas. "
          "Attached layout is a construction and camera reference only. Keep exact slot locations, object axis, orientation, clarity of the functional shape and openings. "
          "Redesign surface pattern, fixtures, marks and materials into original detailed hand-painted objects. "
          f"Physical matter family: {material}. This is high-resolution orthographic game art, not a scene. "
          "Consistent top-left diffuse lighting, no cast shadow, no plinth, no floor, no words, no visible dividers, no duplicate icons or additional subjects. "
          "Keep every object wholly contained in its cell, centered with wide clear spacing and the nearby slot completely clear. "
          "Keep actual negative spaces transparent, especially iron grate and curved arches. Unassigned bottom-right slots stay empty. "
          "Match the functional silhouette aspect displayed in each slot and its direction; do not widen thin beams, poles or ropes. "
          + "\n".join(f"Row {s['row']} column {s['column']}: {s['structure']}." for s in cells.values())
        )
        (OUT / f"boards/{key}-prompt.txt").write_text(prompt+"\n",encoding="utf-8")
        result[key] = {"name":kind, "material":material, "graphics":ids, "cells":cells, "grid":[cols,rows],
                       "reference":str(ref.relative_to(OUT)), "prompt":f"boards/{key}-prompt.txt", "master":f"boards/{key}-master.png"}
    assert total == set(items)
    write(OUT / "master-plan.json", result)
    print(len(result),len(total))

if __name__ == "__main__":
    main()
