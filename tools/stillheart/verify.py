"""Verify the same eight graphics in the installed game and both renderer packages."""
from pathlib import Path
import hashlib,json,struct
from PIL import Image
root=Path('bin/Expedition')
base=root/'Data Files'
tiles=(base/'fe-verdata.mul').read_bytes()
art=(base/'artidx.mul').read_bytes()
assert hashlib.sha256((base/'tiledata.mul').read_bytes()).hexdigest()==(base/'fe-tiledata-base.sha256').read_text().strip()
blocks={}
for i in range(struct.unpack_from('<I',tiles)[0]):
    file,group,start,size,extra=struct.unpack_from('<5I',tiles,4+i*20)
    assert file==30 and group not in blocks and start+size<=len(tiles)
    blocks[group]=tiles[start:start+size]
for app in ('Mac','TazUO'):
    data=root/app/'Data'
    assert (data/'QuestJournal/manifest.json').exists()
    assert (data/'Frostward/frostward.mesh').is_file()
    assert (data/'WorldModels/mob.dragon.normal/mob.dragon.normal-v10.glb').read_bytes()[:4]==b'glTF'
    assert {m['graphic'] for m in json.loads((data/'WorldModels/Statics/manifest.json').read_bytes())['models']} >= {0x7818,0x7819}
    hd=data/'WorldMaterials/SkaraHD'
    registry=json.loads((hd/'world-statics.json').read_bytes())['tiles']
    with (base/'art.mul').open('rb') as stream:
        for graphic in (0x7818,0x7819,*range(0x7820,0x7826)):
            row=4+graphic%32*41
            assert any(blocks[0x200+graphic//32][row+21:row+41])
            offset,length,_=struct.unpack_from('<iii',art,(graphic+0x4000)*12)
            assert offset>=0 and length>8
            stream.seek(offset)
            raw=stream.read(length)
            assert len(raw)==length
            w,h=struct.unpack_from('<HH',raw,4)
            tile,=[t for t in registry if t['graphic']==graphic]
            assert (tile['width'],tile['height'],tile['scale'])==(w,h,4)
            if graphic >= 0x7820:
                with Image.open(hd/f'{graphic:04x}-world-icon.png') as icon:
                    assert icon.size==(w,h)
                    icon.verify()
            for key in ('albedo','farAlbedo','normal','roughness','occlusion','faces'):
                with Image.open(hd/tile[key]) as img:
                    assert img.size==(w*4,h*4)
                    img.verify()
            print(app,hex(graphic),w,h,'OK')
print('verified',hashlib.sha256(tiles).hexdigest())
