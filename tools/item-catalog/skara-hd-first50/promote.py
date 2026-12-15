"""Promote projection-v2 files to each Graphic directory and update the catalog paths."""
import copy
from pathlib import Path
from shutil import copy2

from projection_batch import OUT, VERSION
from publish import BATCH, DEST, ROOT, export, queue, read, verify


def relocate(meta,folder):
    new=copy.deepcopy(meta)
    new['metaPath']=(folder/'meta.json').relative_to(ROOT).as_posix()
    for ch,value in new['channels'].items():
        value['file']=(folder/Path(value['file']).name).relative_to(ROOT).as_posix()
    return new


def put(source,target):
    target.parent.mkdir(parents=True,exist_ok=True)
    if source==target:
        return
    tmp=target.with_suffix(target.suffix+'.promote.tmp')
    copy2(source,tmp)
    tmp.replace(target)


def main():
    latest=read(OUT/'manifest.json')
    first=read(BATCH/'manifest.json')
    assert len(latest['items'])==50 and first['items'].keys()==latest['items'].keys()
    archives={}
    promoted={}
    remove=[]
    for g,meta in latest['items'].items():
        v1=first['items'][g]
        folder=DEST/g
        backup=BATCH/'archived-maps'/g
        v2folder=folder/VERSION
        expected={'meta.json',*[Path(ch['file']).name for ch in meta['channels'].values()]}
        if v2folder.exists():
            found={p.name for p in v2folder.iterdir()}
            if not expected<=found<=expected|{'.DS_Store'}:
                raise ValueError(f'Unexpected files in {v2folder}')
            remove.append((v2folder,found))
        old=relocate(v1,backup)
        if (backup/'meta.json').is_file():
            verify(old)
        else:
            for ch,info in v1['channels'].items():
                source=ROOT/info['file']
                if not source.is_file() or export.digest(source)!=info['sha256']:
                    source=BATCH/'staged'/g/source.name
                if export.digest(source)!=info['sha256']:
                    raise ValueError(f'Cannot reconstruct original V1 bytes for {g}/{ch}')
                put(source,ROOT/old['channels'][ch]['file'])
            verify(old)
            export.write_json(backup/'meta.json',old)
        archives[g]=old
        new=relocate(meta,folder)
        new['previousCandidate']=old['metaPath']
        for ch,info in meta['channels'].items():
            if (ROOT/info['file']).exists():
                put(ROOT/info['file'],ROOT/new['channels'][ch]['file'])
        verify(new)
        export.write_json(folder/'meta.json',new)
        promoted[g]=new
    first['items']=archives
    latest['items']=promoted
    latest['layout']='promoted'
    export.write_json(BATCH/'manifest.json',first)
    export.write_json(OUT/'manifest.json',latest)
    queue(promoted)
    for folder,expected in remove:
        for name in expected:
            (folder/name).unlink()
        folder.rmdir()
    assert all(not (DEST/g/VERSION).exists() for g in promoted)
    print(f'Promoted {len(promoted)} Graphics, removed {len(remove)} version subdirectories')


if __name__=='__main__':
    main()
