"""Write the reproducible painted-board provenance log for 0x201D."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from PIL import Image


ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / "art/human-animation/equipment-0x201D-native-4x-v2"
OLD_MASTER = ROOT / "art/human-animation/equipment-0x201D-painted-v1/boards/painted/0x201D-board-000.jpg"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    plan = json.loads((WORK / "board-plan.json").read_text())
    boards = []
    for entry in plan["boards"]:
        number = int(entry["boardId"][-3:])
        painted = WORK / entry["painted"]
        adjusted = WORK / "boards/adjusted" / painted.name
        image = Image.open(painted)
        prompt = ("first-board" if number == 0 else
                  "early-bulk" if number <= 4 else
                  "background-repair" if number == 11 else
                  "geometry-repaint" if number in (34, 51, 54) else
                  "bulk-board")
        previous = WORK / "boards/archive" / painted.name
        if number == 11:
            previous = WORK / "boards/archive/0x201D-board-011-white-draft.png"
        boards.append({
            "boardId": entry["boardId"], "promptId": prompt,
            "guide": entry["guide"], "guideSha256": digest(WORK / entry["guide"]),
            "painted": entry["painted"], "paintedSha256": digest(painted),
            "adjusted": str(adjusted.relative_to(WORK)),
            "adjustedSha256": digest(adjusted),
            "paintedSize": list(image.size), "paintedMode": image.mode,
            "cellCount": len(entry["cells"]),
            "previousDraft": str(previous.relative_to(WORK)) if previous.exists() else None,
            "previousDraftSha256": digest(previous) if previous.exists() else None,
        })
    sample = WORK / "boards/painted/0x201D-g00-d2.png"
    log = {
        "graphic": "0x201D", "runtimeGraphic": "0x01A4",
        "method": "native per-pose transparent RGBA board, then one associated-alpha Lanczos export to 4x",
        "prompts": "generation-prompts.md",
        "oldAppearanceReference": str(OLD_MASTER.relative_to(ROOT)),
        "oldAppearanceReferenceSha256": digest(OLD_MASTER),
        "nativeStyleReference": "boards/painted/0x201D-board-001.png",
        "nativeStyleReferenceSha256": digest(WORK / "boards/painted/0x201D-board-001.png"),
        "sampleBoard": "boards/painted/0x201D-g00-d2.png",
        "sampleBoardSha256": digest(sample),
        "sampleGuide": "boards/guides/0x201D-g00-d2-source-guide.png",
        "sampleGuideSha256": digest(WORK / "boards/guides/0x201D-g00-d2-source-guide.png"),
        "boardCount": len(boards) + 1, "frameCount": 1050,
        "boards": boards,
    }
    (WORK / "generation-log.json").write_text(json.dumps(log, indent=2) + "\n")
    print(f"Logged {len(boards) + 1} painted boards")


if __name__ == "__main__":
    main()
