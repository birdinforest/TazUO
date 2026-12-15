"""Stage original catalog entries and generate source-only reference sheets."""
from pathlib import Path
from struct import unpack_from
import argparse
import hashlib
import json

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[3]
WORK = ROOT/'art/item/skara-hd-first50-v1'
DEFAULT_GAME = ROOT.parent/'UO-Memento/Client/Data Files'


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rgba(payload, original):
    w,h=original['sizePx']
    assert unpack_from('<hh',payload,4)==(w,h)
    data=bytearray(w*h*4)
    for y in range(h):
        offset=8+2*h+2*unpack_from('<H',payload,8+2*y)[0]
        x=0
        while True:
            skip,n=unpack_from('<HH',payload,offset)
            if not (skip or n):
                break
            offset+=4
            x+=skip
            assert x+n<=w
            for i in range(n):
                pixel=unpack_from('<H',payload,offset+2*i)[0]
                if pixel:
                    r,g,b=((pixel>>shift)&31 for shift in (10,5,0))
                    data[(y*w+x+i)*4:(y*w+x+i)*4+4]=bytes(
                      (r<<3|r>>2,g<<3|g>>2,b<<3|b>>2,255))
            x+=n
            offset+=2*n
    image=Image.frombytes('RGBA',(w,h),bytes(data))
    assert image.getbbox()==(tuple(original['bboxPx']) if original['bboxPx'] else None)
    return image


def selected(mode):
    with (ROOT/'art/item/items.jsonl').open() as lines:
        ordinary=[json.loads(line) for line in lines]
    if mode=='catalog':
        return ordinary[:50]
    pending=json.loads((ROOT/'docs/hd-static-pending.json').read_text())['items']
    indexed={item['id']:item for item in ordinary}
    chosen=[indexed[item['graphic']] for item in pending]
    if mode=='pending-plus':
        ids={entry['id'] for entry in chosen}
        chosen.extend(item for item in ordinary if item['id'] not in ids)
    return chosen[:50]


def reference_board(ids,name,columns):
    size=360
    rows=(len(ids)+columns-1)//columns
    canvas=Image.new('RGBA',(size*columns,size*rows))
    for i,g in enumerate(ids):
        im=Image.open(WORK/'source'/f'{g}.png').convert('RGBA')
        im=im.crop(im.getbbox())
        scale=min(272/im.width,272/im.height)
        im=im.resize((round(im.width*scale),round(im.height*scale)),Image.Resampling.NEAREST)
        canvas.alpha_composite(im,(i%columns*size+(size-im.width)//2,i//columns*size+(size-im.height)//2))
    canvas.save(WORK/'reference-boards'/f'{name}.png')


def main():
    options=argparse.ArgumentParser()
    options.add_argument('--scope',choices=['catalog','pending','pending-plus'],default='catalog')
    options.add_argument('--data',type=Path,default=DEFAULT_GAME)
    args=options.parse_args()
    for folder in ('source','reference-boards','boards','masters','review'):
        (WORK/folder).mkdir(parents=True,exist_ok=True)
    items=selected(args.scope)
    with (args.data/'art.mul').open('rb') as art:
        for position,item in enumerate(items,1):
            source=item['originalArt']
            art.seek(source['offset'])
            payload=art.read(source['length'])
            path=WORK/'source'/f'{item["graphic"]}.png'
            rgba(payload,source).save(path)
            item['order']=position
            item['referenceSha256']=sha(path)
            item['sourceRleSha256']=hashlib.sha256(payload).hexdigest()
    write_json(WORK/'selection.json',{'scope':args.scope,'items':items})
    canvas=Image.new('RGB',(960,((len(items)+9)//10)*134),'#202620')
    draw=ImageDraw.Draw(canvas)
    font=ImageFont.load_default(size=13)
    for i,item in enumerate(items):
        x,y=i%10*96,i//10*134
        draw.text((x+5,y+5),item['graphic'],fill='#f1e7d0',font=font)
        im=Image.open(WORK/'source'/f'{item["graphic"]}.png').convert('RGBA')
        if im.getbbox():
            im=im.crop(im.getbbox())
            scale=min(82/im.width,99/im.height)
            im=im.resize((round(im.width*scale),round(im.height*scale)),Image.Resampling.NEAREST)
            canvas.paste(im,(x+(96-im.width)//2,y+22+(102-im.height)//2),im)
    canvas.save(WORK/'review/source-overview.png')
    print(len(items),items[0]['graphic'],items[-1]['graphic'])


if __name__=='__main__':
    main()
