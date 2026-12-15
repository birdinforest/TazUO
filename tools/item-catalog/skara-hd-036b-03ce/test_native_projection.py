"""Render the 0380 projection test with one uniform resize and a translation."""
from argparse import ArgumentParser

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import assembly_review as assembly
import audit_r3_joins as joins
from batch_prepare import OUT, read, write
from finish_masters import SCALE, channels

GRAPHIC = "0380"
TEST = OUT / "review/0380-native-projection"


def bounds(image):
    return image.getchannel("A").point(lambda v: 255 if v >= 128 else 0).getbbox()


def premultiplied_resize(image, size):
    return image.convert("RGBa").resize(size, Image.Resampling.LANCZOS).convert("RGBA")


def export(master, item, *, align_height=False, registration_offset=(0, 0)):
    painted = bounds(master)
    if not painted:
        raise ValueError("Empty or fully transparent painted master")
    padding = 3
    crop = master.crop(tuple(v+d for v,d in zip(painted,(-padding,-padding,padding,padding))))
    w, h = (v*SCALE for v in item["size"])
    left,top,right,bottom = (v*SCALE for v in item["bbox"])
    ww, hh = painted[2]-painted[0], painted[3]-painted[1]
    factor = min((right-left)/ww,(bottom-top)/hh)
    if align_height:
        factor = min(w/ww,(bottom-top)/hh)
    size = round(crop.width*factor),round(crop.height*factor)
    resized = premultiplied_resize(crop,size)
    offset_x = round(left + ((right-left)-ww*factor)/2 - padding*factor)
    if align_height:
        offset_x = max(round(-padding*factor),
                       min(offset_x,round(w-(ww+padding)*factor)))
    offset_y = round(bottom - (hh+padding)*factor)
    offset_x += registration_offset[0]
    offset_y += registration_offset[1]
    canvas = Image.new("RGBA",(w,h))
    canvas.paste(resized,(offset_x,offset_y))
    pixels = np.array(canvas)
    pixels[pixels[...,3]==0] = 0
    return crop,pixels,{"scaleX":factor,"scaleY":factor,"translation4x":[offset_x,offset_y]}


def measures(original, pixels, item, graphic=GRAPHIC):
    shape = pixels[...,3]>=128
    target = np.asarray(original)[...,3]>=128
    result = []
    x_anchor,y_anchor=item["anchor"]
    for (_,edge,slope),segments in assembly.native_lines({graphic:np.asarray(original)},{graphic:item}).items():
        for phase,left,right in segments:
            x=np.arange(left*SCALE+SCALE,right*SCALE-SCALE)
            covered=shape[:,x].any(axis=0)
            record={"edge":edge,"spanOriginalPx":[left,right],"slope":slope,"covered":float(covered.mean())}
            if covered.sum()>=3:
                x=x[covered]
                y=assembly.profile(shape[:,x],edge)
                expected=(phase-y_anchor+slope*x_anchor)*SCALE+slope*x
                angle=np.degrees(np.arctan(np.polyfit(x,y,1)[0]))
                record.update(angleDifferenceDeg=round(abs(angle-45*slope),4),
                              maxYDifferenceOriginalPx=float(np.max(np.abs(y-expected))/SCALE))
            result.append(record)
    match=np.repeat(np.repeat(target,SCALE,axis=0),SCALE,axis=1)
    base=Image.fromarray(pixels)
    frame=bounds(base)
    target_frame=tuple(v*SCALE for v in item["bbox"])
    w,h=frame[2]-frame[0],frame[3]-frame[1]
    return {"bbox4x":frame,"targetBbox4x":target_frame,"aspectRatio":w/h,
            "targetAspectRatio":(target_frame[2]-target_frame[0])/(target_frame[3]-target_frame[1]),
            "bboxDeltaOriginalPx":[(a-b)/SCALE for a,b in zip(frame,target_frame)],
            "silhouetteIoU":float(np.count_nonzero(shape&match)/np.count_nonzero(shape|match)),
            "edges":result}


def comparison(original, previous, master, candidate, guide, output):
    w,h=268,420
    board=Image.new("RGBA",(w*5,h),"#253138")
    font=ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc",16)
    draw=ImageDraw.Draw(board)
    draw.text((10,9),"0380  /  Native projection test",font=font,fill="#f5f0e5")
    versions=(("UO source",original),("Previous HD",previous),("Projection guide",guide),
              ("Painted master",master),("Uniform 4× export",candidate))
    for i,(label,im) in enumerate(versions):
        cropped=im.crop(bounds(im))
        target=280/cropped.height
        zoom=Image.Resampling.NEAREST if i==0 else Image.Resampling.LANCZOS
        view=cropped.resize((round(cropped.width*target),280),zoom)
        draw.text((i*w+10,48),label,font=font,fill="#edefee")
        board.alpha_composite(view,(int((i+.5)*w-view.width/2),82))
        draw.text((i*w+10,383),f"Width / height {cropped.width/cropped.height:.3f}",font=font,fill="#edefee")
    board.save(output)


def join_test(item, original, previous, pixels, entries, items, output_directory):
    other="038E"
    members={GRAPHIC:item,other:items[other]}
    originals={GRAPHIC:np.asarray(original),other:assembly.rgba(OUT/items[other]["source"])}
    photo=assembly.rgba(OUT/entries[other]["channels"]["albedo"]["file"])
    before={GRAPHIC:np.asarray(previous),other:photo}
    after={GRAPHIC:pixels,other:photo}
    fixture={"id":f"{GRAPHIC}-{other}-synthetic-x","graphics":[GRAPHIC,other],
             "names":[members[g]["name"] for g in (GRAPHIC,other)],
             "tileOffset":[1,0,0],"example":{"map":"synthetic"},"extent":"interface"}
    fixture["features"]=assembly.get_pair_features(fixture,assembly.native_lines(originals,members),members)
    fixture["trim"]=joins.wood_features(fixture)
    fixture["before"]=joins.measure(fixture,before,originals,members)
    fixture["after"]=joins.measure(fixture,after,originals,members)
    joins.REVIEW=output_directory
    joins.write_boards([fixture],originals,before,after,members)
    return fixture


def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("master")
    parser.add_argument("--result-directory")
    args=parser.parse_args()
    items=read(OUT/"items.json")
    entries=read(OUT/"manifest.json")["items"]
    item=items[GRAPHIC]
    entry=entries[GRAPHIC]
    master=Image.open(args.master).convert("RGBA")
    original=Image.open(OUT/item["source"]).convert("RGBA")
    previous=Image.open(OUT/entry["channels"]["albedo"]["file"]).convert("RGBA")
    guide=Image.open(TEST/"projection-guide.png").convert("RGBA")
    directory=TEST if args.result_directory is None else TEST/args.result_directory
    directory.mkdir(parents=True,exist_ok=True)
    crop,pixels,transform=export(master,item)
    crop.save(directory/"0380-master-crop.png")
    for name,data in channels(pixels,"plaster").items():
        Image.fromarray(data).save(directory/f"0380-{name}.png")
    candidate=Image.fromarray(pixels)
    comparison(original,previous,master,candidate,guide,directory/"comparison.png")
    master_bounds=bounds(master)
    result=measures(original,pixels,item)
    report={"graphic":GRAPHIC,"canvas":list(candidate.size),"worldAnchor":item["anchor"],
            "transform":transform,"measurements":result,
            "masterAspectRatio":(master_bounds[2]-master_bounds[0])/(master_bounds[3]-master_bounds[1]),
            "mapFixtures":0,"controlledAssembly":join_test(item,original,previous,pixels,entries,items,directory),
            "status":"offline experiment"}
    write(directory/"measurement.json",report)
    print(f"Master aspect {report['masterAspectRatio']:.5f}; export aspect {result['aspectRatio']:.5f}; "
          f"box offsets {result['bboxDeltaOriginalPx']}; assembly "
          f"{report['controlledAssembly']['after'].get('maxDeviationOriginalPx')}")


if __name__ == "__main__":
    main()
