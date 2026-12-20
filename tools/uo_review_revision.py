"""Promote an explicitly selected trial to a pending PC15 project, with pinned game inputs."""
import fcntl
import json
import shutil
import subprocess
from pathlib import Path
from PIL import Image
import uo_pc15 as pc
from uo_detail_check import color_label, color_shift


def freeze(root, files, selection):
    """Prepare a versioned input for the same candidate() reader used on approval."""
    tag = pc.digest(json.dumps(selection, sort_keys=True).encode())[:16]
    target = root / ".review-versions" / tag
    if (target/"selection.json").is_file():
        if pc.read(target/"selection.json") != selection:
            raise ValueError("Version archive conflict")
        return str(target.relative_to(root))
    sprites = target / "sprites"
    pc.ensure_art_dir(sprites / "4x")
    pc.ensure_art_dir(sprites / "input")
    checks, metadata, cards = {}, {}, {}
    for c, spec in selection.items():
        old = json.loads(files[f"statics/{c}/meta.json"])
        directory = pc.OUT/spec["folder"]
        if not directory.resolve().is_relative_to(pc.OUT.resolve()):
            raise ValueError(directory)
        m = pc.read(directory/"metrics.json")
        receipt = pc.read(directory/"attempt-1/receipt.json")
        if m["files"] != spec["hashes"] or receipt["prompt_id"] != m["promptId"]:
            raise ValueError("Changed trial " + c)
        src = files[f"statics/{c}/original.png"]
        if pc.digest(src.read_bytes()) != spec["original"]:
            raise ValueError("Different original " + c)
        shutil.copyfile(src, sprites/"input"/src.name)
        for role in pc.CHANNELS:
            image = directory/(role+".png")
            if pc.digest(image.read_bytes()) != m["files"][role]:
                raise ValueError(image)
            shutil.copyfile(image, sprites/"4x"/(c+(".png" if role=="albedo" else "-"+role+".png")))
        with Image.open(src) as ref, Image.open(directory/"albedo.png") as hd, Image.open(directory/"faces.png") as faces:
            if hd.getchannel("A").point(lambda p: 85 if p else 0).tobytes()!=faces.tobytes():
                raise ValueError("Invalid face coverage " + c)
            color = color_shift(ref, hd)
            metadata[c] = dict(sourceSize=list(ref.size), name=old["name"])
        checks[c]=dict(sha256=m["files"]["albedo"],material=old["material"],color=color,
                       channels=m["files"],warnings=[])
        generation=dict(stage=spec["stage"], attempt=1, profile="Palette V5 · C 4/5",
                        model=m["settings"]["visualEdit"]["model"],promptId=m["promptId"],
                        generatedAt=pc.melbourne_time(receipt["completedAtMs"]))
        note = m["settings"].get("reviewerNotes",{}).get(c,{}).get("note")
        notes = [color_label(color),spec["verdict"]]
        if note:
            notes.append("原审核笔记 · "+note)
        cards[c]=dict(generation=generation,notes=notes,reports=spec["reports"])
    pc.write(sprites/"input/metadata.json",metadata)
    pc.write(sprites/"report.json",dict(checks=checks))
    pc.write(target/"cards.json",cards)
    pc.write(target/"selection.json",selection)
    return str(target.relative_to(root))


def overlay(root, version, files, bundle, local):
    folder=root/version
    if not folder.resolve().is_relative_to((root/".review-versions").resolve()):
        raise ValueError(version)
    cards=pc.read(folder/"cards.json")
    if cards.keys()!=bundle["items"].keys():
        raise ValueError("Mismatched review set")
    for c, details in cards.items():
        item, paths, hashes, revision, _=pc.candidate(folder,c,{})
        prev=bundle["items"][c]
        if hashes["original.png"]!=prev["hashes"]["original.png"]:
            raise ValueError("Original changed")
        links=details["reports"]
        if any(".reports/"+r["path"] not in files for r in links):
            raise ValueError("Missing trial report")
        historical=[dict(r,label="历史 · "+r["label"]) for r in prev["reports"]]
        bundle["items"][c]=dict(revision=revision,hashes=hashes,reports=links+historical)
        bundle["generation"][c]=details["generation"]
        local[c]=dict(revision=revision, folder=version)
        path=f"statics/{c}/meta.json"
        meta=json.loads(files[path])
        meta.update(item,note=" · ".join(details["notes"]))
        files[path]=json.dumps(meta,ensure_ascii=False).encode()
        for name,src in paths.items():
            files[f"statics/{c}/{name}"]=src
    files[".uo.json"]=json.dumps(bundle,sort_keys=True).encode()


def verify(pid, record):
    def get(path):
        return subprocess.check_output(["curl","-kfSs","--max-time","15",pc.HOME+path])
    api="/api/projects/"+pid
    rows=json.loads(get(api+"/statics"))["items"]
    if {r["id"] for r in rows}!=record["items"].keys():
        raise ValueError("Unexpected online cards")
    pages = {}
    for row in rows:
        c=row["id"]
        entry=record["items"][c]
        _,paths,hashes,revision,_=pc.candidate(Path(record["root"])/entry["folder"],c,{})
        if revision!=entry["revision"] or revision!=row["revision"]:
            raise ValueError("Wrong approval target "+c)
        if record.get("reviewVersion"):
            expected=pc.read(Path(record["root"])/entry["folder"]/"cards.json")[c]
            if row["generation"] != expected["generation"] or row["note"] != " · ".join(expected["notes"]):
                raise ValueError("Stale review metadata "+c)
            for link in expected["reports"]:
                path = link["path"]
                if path not in pages:
                    pages[path]=get(api+"/reports/"+path)
                if link not in row["reports"] or revision.encode() not in pages[path]:
                    raise ValueError("Stale review report "+c)
        urls={Path(pc.urlsplit(i["href"]).path).name:i["href"] for i in row["images"]}
        if urls.keys()!=paths.keys():
            raise ValueError("Incomplete images "+c)
        for name,url in urls.items():
            if not url.startswith(api+"/raw/") or pc.digest(get(url))!=hashes[name]:
                raise ValueError("Wrong preview "+name)
        print(c,revision[:8],row["generation"]["generatedAt"],row["status"],flush=True)


def promote(root, selection):
    pid,files,record=pc.build(root)
    receipt=pc.LOCAL/(pid+".json")
    with (pc.LOCAL/".lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        old=pc.read(receipt)
        if old["done"] or old["items"]!=record["items"] or old["pages"]!=record["pages"]:
            raise ValueError("Review already changed")
        expected={c:v["revision"] for c,v in old["items"].items()}
        version=freeze(root,files,selection)
        if version!=old.get("reviewVersion"):
            pid2,files,new=pc.build(root,version=version)
            if pid!=pid2:
                raise ValueError("Project mismatch")
            pc.write(root/version/"previous-receipt.json",old)
            pc.upload(files,pid,"",expected=expected)
            pc.write(receipt,dict(new,done={}))
            record=new
    verify(pid,record)


def color_selection():
    from uo_color_trial import dest, previous, TYPES, SOURCE
    chosen={}
    for code in TYPES:
        wood=(previous/"fixed"/code).is_dir()
        folder=previous/"fixed"/code if wood else dest/"repair-2"/code
        verdict=next(r for r in pc.read(folder.parents[1 if wood else 0]/"review.json")["checks"] if r["id"]==code)
        label="Astra 仍有异议，待复核" if verdict["issue"]!="pass" else "Astra 初筛通过，待人工审核"
        reports=[dict(label="逐件颜色复验",path=dest.name+"/comparison.html")]
        if wood:
            reports.insert(0,dict(label="木色与锯齿复验",path=previous.name+"/comparison.html"))
        chosen[code]=dict(folder=str(folder.relative_to(pc.OUT)),hashes=pc.read(folder/"metrics.json")["files"],
                          original=pc.digest((dest/(code+".png")).read_bytes()),
                          stage="木色与轮廓返工" if wood else "色彩返工 2",
                          verdict=label+" · "+verdict["reason"],reports=reports)
    return SOURCE,chosen


if __name__=="__main__":
    promote(*color_selection())
