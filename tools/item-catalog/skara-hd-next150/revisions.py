"""Create focused redraw boards for Graphics that require another pass."""
import argparse
import json
from PIL import Image
from prepare import OUT, export

SPECIAL={
 '0035':'Plain single brick wall with rising right cap, continuous dark bricks. No flag, shield, decorative recess or hardware.',
 '0037':'Single solid brick wall with a timber edge. Solid all across, no window, niche or opening.',
 '004B':'Single plain solid brick wall rising toward the right. Full plane of plain continuous brick courses, no installed window, no slit.',
 '004C':'Single plain solid brick wall rising toward the right. Full plane of plain continuous brick courses, no installed window, no slit.',
 '004D':'Single plain solid brick wall descending toward the right. Full plane of plain continuous brick courses, no installed window, no slit.',
 '0067':'Short solid square post, bevel and four stone blocks. No window, slits, outlines or perforations.',
 '0072':'Solid triangular tapering masonry wedge, narrow high edge on the left and broad base. Straight uninterrupted slope, no stepped crenels.',
 '0073':'A single tapering pyramid-like square masonry spire, both faces visible, uniform smooth triangular contour above a base. No carvings or crenels.',
 '0074':'Solid opposite triangular tapering wedge, high point to the right, broad base, simple slanted roof line. No crenels or banners.',
 '0075':'Solid tapering wall with a continuous descending slope to the right, broad lower base. No windows, steps, or crenels.',
 '0076':'Solid tapering wall with a continuous rising slope to the right, broad lower base. No windows, steps, or crenels.',
 '007A':'Small solid chunky top corner block with a short downward projecting tip on the LEFT. No arch or opening.',
 '007B':'Small solid chunky top corner block with a short downward projecting tip on the RIGHT. No arch or opening.',
 '007C':'One solid squat beveled square cap block, viewed as a diamond, with continuous bottom edge. No arch, no holes.',
 '007D':'One solid squat beveled square cap block, opposite visible joint, diamond footprint, no arch, no holes.',
 '007E':'Solid elongated square masonry pillar with a bulbous beveled cap, no hole, no opening, no split vertical shafts.',
 '007F':'Solid elongated square masonry pillar with a bulbous beveled cap, facing opposite cap seam. No opening or split leg.',
 '0083':'Solid square masonry pier, continuous stone on two faces and a broad cap. No window or perforations, although its catalog name says window.',
 '0085':'Solid squared pier with a bevelled square cap. No window or perforations, the entire front is filled stone.',
 '0086':'Solid beveled squared cap and one downturned corner shoulder on the LEFT. No freestanding arch or openings.',
 '0087':'Solid beveled squared cap with one downturned corner shoulder on the RIGHT. No freestanding arch or openings.',
 '008A':'One solid pillar with a chunky stone cap and LEFT-side tapered shoulder. No openings, wing gaps or tracery.',
 '008B':'One solid pillar with a chunky stone cap and RIGHT-side tapered shoulder. No openings, wing gaps or tracery.',
 '008D':'Square solid masonry pillar with an etched shallow arched outline on its left face. Under that outline is solid dark stone. No transparency inside the outline, no window opening.',
 '008F':'Square solid masonry pillar with an etched shallow arched outline on its right face. Under that outline is solid dark stone. No transparency inside the outline.',
 '00B7':'Single vertical plank wall with no corner, top and bottom both slope down-right, narrow one flat plank face.',
 '00B8':'Single vertical plank wall with no corner, top and bottom both slope up-right, narrow one flat plank face.',
 '00B9':'Single timber wall, with one plain quadrilateral window cutout. Use one open window hole, no tracery or second opening.',
 '00C3':'Single upright steel panel on the diagonal from bottom-left toward upper-right. Flat sections interrupted by a small inlaid row of colorful red, amber, and green indicators, no giant ornamental window.',
 '00C4':'Large front-facing slate cave rock portal. Dark near-black opaque interior inside the doorway, mottled slate sides and grounded rubble. Exterior transparent. The doorway itself is visibly black, not transparent.',
}


def make(name,graphics):
    n=len(graphics)
    rows=2 if n>=4 and n%2==0 else 1
    cols=n//rows
    assert cols<=4
    out=Image.new('RGBA',(320*cols,480*rows))
    current={r['graphic']:r for r in json.loads((OUT/'selection.json').read_text())}
    cells=[]
    for i,g in enumerate(graphics):
        item=current[g]
        im=Image.open(OUT/'source'/f'{g}.png').convert('RGBA')
        im=im.crop(im.getchannel('A').getbbox())
        stretch=min(240/im.width,383/im.height)
        dimensions=[int(round(v*stretch)) for v in im.size]
        out.alpha_composite(im.resize(dimensions,Image.Resampling.NEAREST),
            ((i%cols)*320+(320-dimensions[0])//2,(i//cols)*480+(480-dimensions[1])//2))
        desc=SPECIAL.get(g,item['name'])
        cells.append(f'Cell {i+1}: {desc} Visible width to height ratio {im.width/im.height:.2f}. Follow the respective reference silhouette for its handedness and opening, including whether it is a solid masonry piece. Ignore exact original markings.')
    out.save(OUT/'reference-boards'/f'{name}.png')
    prompt=(f'Paint {n} original unadorned rustic fantasy game asset sprites in a transparent grid of {cols} columns and {rows} rows. '
        'One isolated object per cell, row-major. Keep each asset in the same projection and construction class shown in its reference cell. '
        'Treat a filled portion as solid. Preserve only openings seen in that cell; no inferred complete arches, no additions beyond the visible outline. '
        'Wood must be plain plank grain; stone must be fresh matte handpainted ashlar, with weathering and irregular individual grout lines. '
        'No ornaments, banners, carvings, ground, clutter, framing, labels, white fill, or shadow outside the object. Leave transparent gutters.\n'+'\n'.join(cells))
    f=OUT/'revision-plan.json'
    note=json.loads(f.read_text()) if f.exists() else {}
    note[name]={'columns':cols,'rows':rows,'graphics':graphics}
    export.write_json(f,note)
    f=OUT/'prompts.json'
    note=json.loads(f.read_text())
    note[name]=prompt
    export.write_json(f,note)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('name')
    p.add_argument('graphics',nargs='+')
    opts=p.parse_args()
    make(opts.name,opts.graphics)
