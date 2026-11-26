"""Create fixed-pose source-vs-2x review sheets from exported frames."""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[2] / "art/human-animation/player-hd-v1"
SOURCE = ROOT / "source"
REVIEW = ROOT / "review-2x"
HD = ROOT / "hd-2x"
FONT_PATH = "/System/Library/Fonts/HelveticaNeue.ttc"
FONT = ImageFont.truetype(FONT_PATH, 20)
SMALL = ImageFont.truetype(FONT_PATH, 15)


def sample(label, group, direction=2, frame=0, right_dir=REVIEW):
    relative = Path(label) / f"group-{group:02}" / f"direction-{direction}" / f"frame-{frame:02}.png"
    with Image.open(SOURCE / relative) as image:
        original = image.convert("RGBA")
    with Image.open(right_dir / relative) as image:
        hd = image.convert("RGBA")
    return original, hd


def sheet(filename, title, rows, row_height, magnification, right_dir=REVIEW):
    width = 1500
    canvas = Image.new("RGB", (width, 90 + row_height * len(rows) + 35), "#172027")
    draw = ImageDraw.Draw(canvas)
    draw.text((28, 18), title, font=FONT, fill="#f3f0e8")
    right_label = "material-detail HD draft" if right_dir == HD else "registered 2x sampling baseline"
    draw.text((28, 52), f"Left: source nearest-neighbor enlargement  |  Right: {right_label}", font=SMALL, fill="#bbcad0")
    for row, (label, group, direction, frame) in enumerate(rows):
        original, hd = sample(label, group, direction, frame, right_dir)
        y = 90 + row * row_height
        draw.rounded_rectangle((20, y, width - 20, y + row_height - 10), radius=10, fill="#243039")
        draw.text((35, y + 15), f"{label}  group {group} / direction {direction} / frame {frame}", font=SMALL, fill="#f2d28e")
        for column, image, factor in ((0, original, magnification * 2), (1, hd, magnification)):
            enlarged = image.resize((image.width * factor, image.height * factor), Image.Resampling.NEAREST)
            center_x = 375 if column == 0 else 1125
            origin = (center_x - enlarged.width // 2, y + 48 + (row_height - 65 - enlarged.height) // 2)
            canvas.paste(enlarged, origin, enlarged)
    footer = ("Material-detail draft; inspect motion and hue in game before art approval."
              if right_dir == HD else "Sampling review only. No new painted details; do not approve as finished HD artwork.")
    draw.text((26, canvas.height - 26), footer, font=SMALL, fill="#bbcad0")
    canvas.save(ROOT / filename, optimize=True)


sheet("dragon-review.png", "Dragon animation source and 2x sampling", [
    ("dragon-unmounted", 0, 2, 0),
    ("dragon-mounted", 0, 2, 0),
], 650, 1)
sheet("player-equipment-review.png", "Player and equipment source and 2x sampling", [
    ("player-male", 4, 2, 0),
    ("dragon-robe", 4, 2, 0),
    ("leather-cap", 4, 2, 0),
    ("katana", 4, 2, 0),
], 350, 2)
sheet("dragon-hd-review.png", "Dragon source and 2x material-detail draft", [
    ("dragon-unmounted", 0, 2, 0),
    ("dragon-mounted", 0, 2, 0),
], 650, 1, HD)
sheet("player-hd-review.png", "Player equipment source and 2x material-detail draft", [
    ("player-male", 4, 2, 0),
    ("dragon-robe", 4, 2, 0),
    ("leather-cap", 4, 2, 0),
    ("katana", 4, 2, 0),
], 350, 2, HD)
