"""Validate the 100 individual source lineage records and archive review boards."""
from collections import Counter, defaultdict
from hashlib import sha256
from html import escape
from shutil import copy2
from urllib.parse import quote
from pathlib import Path

import numpy as np
from PIL import Image

from batch_prepare import OUT, ROOT, read, write

RETRY_MEMBERSHIP = {
    "010-plain-metal": "037E 03A3 03A4",
    "013-rope-retry": "03A6 03A7 03A8 03A9",
    "013-fence-retry": "03B3 03B4 03B5",
    "03A4-grate": "03A4",
    "037E-balanced": "037E",
    "037E-narrow": "037E",
    "03B0-pier": "03B0",
    "plaster-narrow-038f-0391": "038F 0391",
    "ruins-03bd-03bf": "03BD 03BF",
    "stone-balanced-03c9-03ce": "03C9 03CC 03CD 03CE",
    "stone-narrow-03c9-03ce": "03C9 03CC 03CD 03CE",
    "braces-narrow-0380-0385": "0380 0381 0384 0385",
    "braces-narrow-0389-038c": "0389 038B 038C 0398",
    "stone-narrow-03c0-03c1": "03C0 03C1",
    "stone-narrow-03c3-03c6": "03C3 03C4 03C5 03C6",
    "iron-037e-fit": "037E",
    "plaster-038f-0391-fit": "038F 0391",
    "tallstone-03c9-03ce-fit": "03C9 03CC 03CD 03CE",
    "lowstone-03be-03bf-fit": "03BE 03BF",
    "timber-03b0-03b6-fit": "03B0 03B6",
    "038f-0391-final-ratio": "038F 0391",
    "03b6-final-ratio": "03B6",
    "r2-metal": "037E 03A3 03A4",
    "r2-rope": "03A6 03A7 03A8 03A9",
    "r2-037E-front": "037E",
    "r2-tent-loops": "036E 036F 0370 0371",
}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def validate(entries, items):
    assert len(entries) == len(items) == 100 and set(entries) == set(items)
    for g,record in entries.items():
        source = items[g]
        assert digest(OUT/source["source"]) == source["sourceSha256"] == record["sourceSha256"],g
        assert record["anchor"] == source["anchor"],g
        master = OUT/record["masterSheet"]
        assert digest(master) == record["masterSha256"],g
        assert (OUT/record["prompt"]).is_file(),g
        if "channels" not in record:
            assert record["status"] == "needs-new-master",g
            continue
        with Image.open(master) as image:
            assert list(image.size) == record["masterSize"],g
            l,t,r,b = record["measurements"]["cellRect"]
            assert 0<=l<r<=image.width and 0<=t<b<=image.height,g
        assert digest(OUT / record["masterCrop"]) == record["masterCropSha256"],g
        w,h = (s*4 for s in source["size"])
        assert record["size"] == [w,h],g
        channels = {"albedo":"RGBA","normal":"RGB","roughness":"L","faces":"L","ao":"L"}
        assert channels.keys() == record["channels"].keys(),g
        for kind, mode in channels.items():
            data = record["channels"][kind]
            path = OUT/data["file"]
            assert digest(path) == data["sha256"],g
            with Image.open(path) as image:
                assert image.size == (w,h) and image.mode == mode,g
                if kind == "albedo":
                    pixels=np.asarray(image)
                    assert pixels[:,:,3].any(),g
                    clear = pixels[:,:,3] == 0
                    assert not pixels[clear].any(),g
                else:
                    fill = {"normal":(128,128,255),"roughness":255,"faces":0,"ao":255}[kind]
                    assert (np.asarray(image)[clear] == fill).all(),(g,kind)
        if record["status"] == "visual-pass":
            review = record["visualReview"]
            assert review["masterSha256"] == record["masterSha256"] and review["cellRect"] == record["measurements"]["cellRect"],g
            assert not review["blocking"] and sum(review["scores"].values())>=8 and min(review["scores"].values())>=1,g


def main():
    plan = read(OUT / "master-plan.json")
    entries = read(OUT / "manifest.json")["items"]
    items = read(OUT / "items.json")
    validate(entries,items)
    archives = ROOT/read(ROOT/"workspace.json")["paths"]["itemHdPrototypes"]/"036B-03CE"
    archives.mkdir(parents=True,exist_ok=True)
    archive_index=archives/"画板索引.json"
    previous=read(archive_index)["boards"] if archive_index.is_file() else []
    retry_numbers={
        Path(entry["source"]).stem:entry["boardNumber"]
        for entry in previous
        if Path(entry["path"]).stem.endswith("_生成补板")
    }
    next_retry=max((int(n) for n in retry_numbers.values()),default=200)+1
    index = []
    def save(record, tag, source, graphics, prompt=None, selected=None):
        actual = sorted(set(graphics))
        label = actual[0] if len(actual)==1 else f"{actual[0]}-{actual[-1]}"
        directory=archives/label
        directory.mkdir(parents=True,exist_ok=True)
        full=directory/f"{record}_{label}_{tag}.png"
        copy2(OUT/source,full)
        row={"path":str(full.relative_to(archives)), "boardNumber":record, "graphics":actual,
             "source":str((OUT/source).relative_to(ROOT)), "sha256":digest(full),"bytes":full.stat().st_size}
        if prompt:
            row["prompt"]={"file":str((OUT/prompt).relative_to(ROOT)),"key":record}
        if selected is not None:
            row["selectedFor"]=selected
        index.append(row)
    counters=Counter(e["status"] for e in entries.values())
    tested = sum(bool(e.get("channels")) for e in entries.values())
    candidate_pages = [
      '<!doctype html><html lang="zh"><meta charset="utf-8"><title>036B–03CE 新批高清候选</title>',
      '<style>body{background:#0e171e;color:#ebece6;font:16px/1.5 system-ui;margin:35px auto;max-width:1000px;padding:0 16px}a{color:#c9e8fd}img{max-width:100%;height:auto}details{border-bottom:1px solid #334455;padding:12px}summary{cursor:pointer}</style>',
      '<h1>0x036B–0x03CE 高清候选</h1>',
      f'<p>100 件独立物品母本画格，{tested} 件已导出五通道。逐件复核通过 {counters["visual-pass"]} 件，其余按原型记录待返工。</p>',
      '<p><a href="selection.json">选件</a> · <a href="manifest.json">母图、裁框和五通道索引</a> · <a href="review/scores.json">逐件复核</a> · <a href="review/round-01-scores.json">首轮评分</a></p>'
    ]
    for assembly in ("review/assembly.html","review/assembly/index.html","review/assembly-review.html","assembly/index.html","assembly.html"):
        if (OUT/assembly).is_file():
            candidate_pages.append(f'<p><a href="{assembly}">地图试拼对照与测量</a></p>')
    revision_links = (
        ("review/revision-4/assembly.html","重制批次 · 地图试拼与量测"),
        ("review/revision-4/plaster.png","重制木撑与灰泥墙 · 原图、修改前、修改后"),
        ("review/revision-4/arch.png","重制灰泥拱件 · 原图、修改前、修改后"),
        ("review/revision-4/stone.png","重制 03CC · 原图、修改前、修改后"),
        ("review/revision-3/assembly.html","本轮地图试拼 · 原图、修改前后与实测"),
        ("review/revision-3/r3-plaster.png","木撑和灰泥墙 · 原图与修改前后"),
        ("review/revision-3/r3-arch.png","灰泥拱件 · 原图与修改前后"),
        ("review/revision-3/r3-rubble.png","碎石和低墙 · 原图与修改前后"),
        ("review/revision-3/stone.png","石墙和端柱 · 原图与修改前后"),
        ("review/revision-2/walls-review.html","墙体与石遗迹复查"),
        ("review/revision-2/interfaces.png","金属件、绳索和帆布 · 原图、修改前、母本、修改后"),
    )
    for path,label in revision_links:
        if (OUT/path).is_file():
            candidate_pages.append(f'<p><a href="{path}">{label}</a></p>')
    for number,group in plan.items():
        graphics=group["graphics"]
        save(number,"原图参考",group["reference"],graphics)
        used = [g for g in graphics if entries[g]["masterSheet"]==group["master"]]
        save(number,"生成01",group["master"],graphics,group["prompt"],used)
        alternatives=defaultdict(list)
        for g,record in entries.items():
            if g in graphics and record["masterSheet"]!=group["master"]:
                alternatives[(record["masterSheet"],record["prompt"])].append(g)
        dark=f"review/{number}-compare.png"
        light=f"review/{number}-compare-light.png"
        save(number,"审核对照",dark,graphics)
        save(number,"浅底审核对照",light,graphics)
        caption=f'{graphics[0]}–{graphics[-1]} · {group["name"]} · {len(graphics)} 件'
        linked = [f'<a href="{group["master"]}">首轮全母板</a>']
        linked += [f'<a href="{file}">补板 {escape(", ".join(active))}</a>' for (file,_),active in alternatives.items()]
        linked += [f'<a href="{light}">浅底</a>']
        candidate_pages.append(f'<details><summary>{escape(caption)}</summary><p>{" · ".join(linked)}</p><img src="{dark}" alt="{escape(caption)}" loading="lazy"></details>')
    attempts = dict(RETRY_MEMBERSHIP)
    revision_paths = (
        "review/revision-2/interface-review.json",
        "review/revision-2/walls-report.json",
        "review/revision-3/stone-report.json",
        "review/revision-3/plaster-rubble-report.json",
        "review/revision-3/assembly-audit.json",
        "review/revision-4/review.json",
        "review/revision-4/assembly-audit.json",
    )
    explicit_prompts={}
    explicit_references={}
    for report in (OUT/path for path in revision_paths if (OUT/path).is_file()):
        sheets=read(report).get("masters",[])
        for sheet in (sheets.values() if isinstance(sheets,dict) else sheets):
            name=Path(sheet["file"]).stem
            attempts[name]=" ".join(sheet["graphics"])
            explicit_prompts[name]=sheet["prompt"]
            if sheet.get("reference"):
                explicit_references[name]=sheet["reference"]
    for key,group in plan.items():
        path = OUT / "boards" / f"{key}-retry.png"
        if path.is_file():
            attempts[f"{key}-retry"] = " ".join(group["graphics"])
    chosen_retry_members = defaultdict(list)
    for g,entry in entries.items():
        if entry["masterSheet"] != plan[entry["board"]]["master"]:
            chosen_retry_members[Path(entry["masterSheet"]).stem].append(g)
    for name,members in chosen_retry_members.items():
        attempts.setdefault(name," ".join(members))
    for name,scope in sorted(attempts.items()):
        file = f"boards/{name}.png"
        if not (OUT/file).is_file():
            continue
        number=retry_numbers.get(name)
        if number is None:
            number=f"{next_retry:03d}"
            next_retry+=1
        active = [g for g,e in entries.items() if e["masterSheet"]==file]
        prompt = entries[active[0]]["prompt"] if active else explicit_prompts.get(name,f"boards/{name}-prompt.txt")
        save(number,"生成补板",file,scope.split(),prompt,active)
        reference = explicit_references.get(name,f"reference-boards/{name}.png")
        if (OUT/reference).is_file():
            save(number,"原图参考",reference,scope.split())
    assembly_file = OUT/"assembly-verification.json"
    if assembly_file.is_file():
        assembly_report = read(assembly_file)
        for index_number,page in enumerate(assembly_report["boards"],101):
            save(f"{index_number:03d}","地图试拼审核对照",page["file"],page["graphics"])
    revision_index = []
    next_revision_board = 301
    for path in revision_paths:
        if not (OUT/path).is_file():
            continue
        revision_index.append(path)
        revision = read(OUT/path)
        pages = revision.get("boards",[])
        if revision.get("comparison"):
            pages = [{"file":revision["comparison"],"graphics":revision["graphics"]},*pages]
        for file in revision.get("comparisonBoards",[]):
            graphics=[g for g,entry in entries.items() if entry.get("visualReview",{}).get("comparison")==file]
            if graphics:
                pages=[*pages,{"file":file,"graphics":graphics}]
        for page in pages:
            save(f"{next_revision_board:03d}","复查修订对照",page["file"],page["graphics"])
            next_revision_board += 1
        for page in revision.get("referenceBoards",[]):
            save(f"{next_revision_board:03d}","复查原图参考",page["file"],page["graphics"])
            next_revision_board += 1
    for group in index:
        file=archives/group["path"]
        assert digest(file)==group["sha256"] and file.stat().st_size==group["bytes"]
    write(archive_index,{"schemaVersion":1,"batch":"036B-03CE","graphicCount":len(entries),
                                  "rangeFolders":len({str(Path(r["path"]).parent) for r in index}),"boards":index})
    (OUT/"index.html").write_text("\n".join(candidate_pages)+"\n</html>\n",encoding="utf-8")
    write(OUT/"verification.json",{
        "graphicCount":len(entries),"individualMasterCount":len({(e["masterSheet"],tuple(e["measurements"]["cellRect"]))
                                                                 for e in entries.values() if "measurements" in e}),
        "assetCandidates":tested,"channelsVerified":tested*5,
        "visualStatuses":dict(counters),"archiveBoardCount":len(index),
        "notPassed":[g for g,e in entries.items() if e["status"] != "visual-pass"],
        "selection":"selection.json","sourceMasterPlan":"master-plan.json",
        "assemblyReview":next((path for path in ("review/revision-4/assembly-audit.json","review/revision-3/assembly-audit.json","assembly-verification.json")
                               if (OUT/path).is_file()),None),
        "revisionReviews":revision_index,
    })
    print("Verified",len(entries),"items",tested*5,"channels",len(index),"archived boards",dict(counters))

if __name__ == "__main__":
    main()
