"""Build the Skara 4x pack and print/preview its map assignments. Requires Pillow and NumPy."""
import argparse
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

parser = argparse.ArgumentParser()
parser.add_argument('catalog', type=Path, help='directory containing catalog.json and extracted PNGs')
parser.add_argument('evidence', type=Path, help='directory for inventory and validation previews')
parser.add_argument('--output', type=Path, help='stage the rebuilt pack in a separate directory')
args = parser.parse_args()
root = Path(__file__).resolve().parents[1]
out = args.output or root / 'src/ClassicUO.Client/Data/WorldMaterials/SkaraHD'
out.mkdir(parents=True, exist_ok=True)
args.evidence.mkdir(parents=True, exist_ok=True)
source = json.loads((args.catalog / 'catalog.json').read_text())['resources']
spec = importlib.util.spec_from_file_location('swatch_recipes', root / 'tools/skara-materials.py')
art = importlib.util.module_from_spec(spec)
sys.dont_write_bytecode = True
import skara_detail as detail_art
spec.loader.exec_module(art)
region = [6888, 180, 6959, 259]
size = 704
scale = 4
authored_statics = {
    0x0006: 'wood',
    0x0007: 'wood',
    0x0008: 'wood',
    0x0009: 'wood',
    0x000B: 'wood',
    0x000C: 'wood',
    0x000D: 'wood',
    0x000E: 'detail',
    0x000F: 'detail',
    0x0016: 'wood',
    0x001B: 'stone',
    0x001C: 'stone',
    0x001F: 'stone',
    0x0020: 'stone',
    0x0021: 'stone',
    0x0022: 'stone',
    0x0023: 'stone',
    0x0026: 'stone',
    0x0060: 'stone',
    0x0064: 'stone',
    0x0069: 'stone',
    0x0080: 'stone',
    0x00DB: 'stone',
    0x00DD: 'stone',
    0x012A: 'wood',
    0x012B: 'plaster',
    0x012D: 'plaster',
    0x012E: 'plaster',
    0x012F: 'plaster',
    0x0130: 'plaster',
    0x0132: 'plaster',
    0x0133: 'plaster',
    0x0134: 'plaster',
    0x0136: 'plaster',
    0x0137: 'plaster',
    0x0138: 'plaster',
    0x0139: 'plaster',
    0x013A: 'detail',
    0x013B: 'detail',
    0x014B: 'plaster',
    0x0156: 'plaster',
    0x0157: 'plaster',
    0x0158: 'stone',
    0x0159: 'stone',
    0x015A: 'stone',
    0x015B: 'stone',
    0x015C: 'stone',
    0x015D: 'stone',
    0x015E: 'stone',
    0x015F: 'stone',
    0x0160: 'stone',
    0x0161: 'stone',
    0x0162: 'stone',
    0x0163: 'stone',
    0x0165: 'stone',
    0x0166: 'stone',
    0x0168: 'stone',
    0x0169: 'stone',
    0x016A: 'stone',
    0x016B: 'stone',
    0x017A: 'detail',
    0x0194: 'stone',
    0x01A4: 'detail',
    0x01B1: 'stone',
    0x01B2: 'stone',
    0x01ED: 'detail',
    0x01FF: 'plaster',
    0x0200: 'plaster',
    0x0201: 'plaster',
    0x0202: 'stone',
    0x0203: 'plaster',
    0x0204: 'plaster',
    0x0205: 'plaster',
    0x0206: 'plaster',
    0x0207: 'plaster',
    0x020A: 'plaster',
    0x03AF: 'wood',
    0x03B0: 'wood',
    0x03EF: 'stone',
    0x03F2: 'stone',
    0x03F3: 'stone',
    0x03F6: 'stone',
    0x0459: 'detail',
    0x045A: 'detail',
    0x049E: 'stone',
    0x04AB: 'wood',
    0x04B7: 'wood',
    0x0503: 'stone',
    0x0515: 'stone',
    0x0525: 'stone',
    0x0529: 'stone',
    0x0573: 'stone',
    0x0597: 'stone',
    0x05A1: 'detail',
    0x05A2: 'detail',
    0x05A3: 'detail',
    0x05A4: 'thatch',
    0x05A5: 'thatch',
    0x05A6: 'thatch',
    0x05A7: 'thatch',
    0x05A8: 'thatch',
    0x05A9: 'thatch',
    0x05BF: 'slate',
    0x05C0: 'slate',
    0x05C1: 'slate',
    0x05CE: 'roof',
    0x05CF: 'roof',
    0x05D0: 'roof',
    0x071E: 'stone',
    0x0720: 'wood',
    0x0723: 'stone',
    0x0727: 'stone',
    0x0728: 'stone',
    0x0736: 'stone',
    0x0738: 'wood',
    0x074B: 'stone',
    0x074C: 'stone',
    0x0750: 'stone',
    0x0752: 'stone',
    0x0756: 'stone',
    0x0757: 'stone',
    0x076C: 'stone',
    0x076D: 'stone',
    0x076E: 'stone',
    0x076F: 'stone',
    0x0770: 'stone',
    0x0771: 'stone',
    0x0772: 'stone',
    0x0773: 'stone',
    0x0774: 'stone',
    0x0788: 'stone',
    0x07CB: 'wood',
    0x07CD: 'wood',
    0x085C: 'wood',
    0x085D: 'wood',
    0x085E: 'wood',
    0x085F: 'wood',
    0x0860: 'wood',
    0x0861: 'wood',
    0x0862: 'wood',
    0x0863: 'wood',
    0x0864: 'wood',
    0x0865: 'wood',
    0x0881: 'wood',
    0x0887: 'wood',
    0x08B8: 'wood',
    0x08BC: 'wood',
    0x0932: 'stone',
    0x0933: 'stone',
    0x0952: 'detail',
    0x0953: 'detail',
    0x0954: 'detail',
    0x0955: 'detail',
    0x0956: 'detail',
    0x0957: 'detail',
    0x0958: 'detail',
    0x097D: 'detail',
    0x098C: 'detail',
    0x0995: 'detail',
    0x099F: 'detail',
    0x09A0: 'detail',
    0x09A8: 'detail',
    0x09BB: 'detail',
    0x09CB: 'detail',
    0x09D7: 'detail',
    0x09D8: 'detail',
    0x09D9: 'detail',
    0x09DA: 'detail',
    0x09DB: 'detail',
    0x09F1: 'detail',
    0x09F2: 'detail',
    0x0A07: 'detail',
    0x0A08: 'detail',
    0x0A09: 'detail',
    0x0A0C: 'detail',
    0x0A0D: 'detail',
    0x0A0E: 'detail',
    0x0A12: 'detail',
    0x0A13: 'detail',
    0x0A14: 'detail',
    0x0A15: 'detail',
    0x0A16: 'detail',
    0x0A17: 'detail',
    0x0A1A: 'detail',
    0x0A1B: 'detail',
    0x0A1C: 'detail',
    0x0A1E: 'detail',
    0x0A34: 'detail',
    0x0A5C: 'detail',
    0x0A5D: 'detail',
    0x0A62: 'detail',
    0x0A63: 'detail',
    0x0A69: 'detail',
    0x0A6B: 'detail',
    0x0A6C: 'detail',
    0x0A79: 'detail',
    0x0A7C: 'detail',
    0x0A7D: 'detail',
    0x0A7E: 'detail',
    0x0A97: 'detail',
    0x0A98: 'detail',
    0x0A99: 'detail',
    0x0A9A: 'detail',
    0x0A9B: 'detail',
    0x0A9C: 'detail',
    0x0ABD: 'detail',
    0x0ABE: 'detail',
    0x0AC2: 'detail',
    0x0AC3: 'detail',
    0x0AC4: 'detail',
    0x0AC5: 'detail',
    0x0AC6: 'detail',
    0x0AC9: 'detail',
    0x0ACA: 'detail',
    0x0ACB: 'detail',
    0x0ACC: 'detail',
    0x0ACD: 'detail',
    0x0ACE: 'detail',
    0x0ACF: 'detail',
    0x0AD0: 'detail',
    0x0AD9: 'detail',
    0x0AF6: 'detail',
    0x0AF7: 'detail',
    0x0AF8: 'detail',
    0x0AF9: 'detail',
    0x0AFD: 'detail',
    0x0AFE: 'detail',
    0x0AFF: 'detail',
    0x0B00: 'detail',
    0x0B01: 'detail',
    0x0B02: 'detail',
    0x0B1B: 'detail',
    0x0B1C: 'detail',
    0x0B1D: 'detail',
    0x0B1E: 'detail',
    0x0B1F: 'detail',
    0x0B24: 'metal',
    0x0B26: 'detail',
    0x0B27: 'detail',
    0x0B28: 'detail',
    0x0B30: 'wood',
    0x0B34: 'detail',
    0x0B36: 'detail',
    0x0B3D: 'detail',
    0x0B3E: 'detail',
    0x0B3F: 'detail',
    0x0B40: 'detail',
    0x0B4C: 'detail',
    0x0B4F: 'detail',
    0x0B50: 'detail',
    0x0B52: 'detail',
    0x0B55: 'detail',
    0x0B56: 'detail',
    0x0B57: 'detail',
    0x0B70: 'detail',
    0x0B71: 'detail',
    0x0B72: 'detail',
    0x0B73: 'detail',
    0x0B74: 'detail',
    0x0B92: 'detail',
    0x0B94: 'detail',
    0x0B97: 'wood',
    0x0B9B: 'detail',
    0x0B9D: 'detail',
    0x0B9E: 'detail',
    0x0BA1: 'detail',
    0x0BA2: 'detail',
    0x0C37: 'foliage',
    0x0C38: 'foliage',
    0x0C3C: 'foliage',
    0x0C3E: 'foliage',
    0x0C45: 'foliage',
    0x0C46: 'foliage',
    0x0C47: 'foliage',
    0x0C48: 'foliage',
    0x0C49: 'foliage',
    0x0C4A: 'foliage',
    0x0C4B: 'foliage',
    0x0C4C: 'foliage',
    0x0C4D: 'foliage',
    0x0C4E: 'foliage',
    0x0C83: 'foliage',
    0x0C84: 'foliage',
    0x0C85: 'foliage',
    0x0C87: 'foliage',
    0x0C8B: 'foliage',
    0x0C8F: 'foliage',
    0x0C97: 'foliage',
    0x0C98: 'foliage',
    0x0C9E: 'wood',
    0x0C9F: 'foliage',
    0x0CA0: 'foliage',
    0x0CA1: 'foliage',
    0x0CA2: 'foliage',
    0x0CA3: 'foliage',
    0x0CA4: 'foliage',
    0x0CA5: 'foliage',
    0x0CA9: 'foliage',
    0x0CAC: 'foliage',
    0x0CAD: 'foliage',
    0x0CAE: 'foliage',
    0x0CAF: 'foliage',
    0x0CB0: 'foliage',
    0x0CB1: 'foliage',
    0x0CB5: 'foliage',
    0x0CB6: 'foliage',
    0x0CC0: 'foliage',
    0x0CCD: 'wood',
    0x0CCE: 'foliage',
    0x0CCF: 'foliage',
    0x0CD0: 'wood',
    0x0CD1: 'foliage',
    0x0CD2: 'foliage',
    0x0CD3: 'wood',
    0x0CD4: 'foliage',
    0x0CD5: 'foliage',
    0x0CD6: 'wood',
    0x0CD7: 'foliage',
    0x0CD8: 'wood',
    0x0CD9: 'foliage',
    0x0CDA: 'wood',
    0x0CDB: 'foliage',
    0x0CDC: 'foliage',
    0x0CDD: 'wood',
    0x0CDE: 'foliage',
    0x0CDF: 'foliage',
    0x0CE0: 'wood',
    0x0CE1: 'foliage',
    0x0CE2: 'foliage',
    0x0CE3: 'wood',
    0x0CE4: 'foliage',
    0x0CE5: 'foliage',
    0x0CE6: 'wood',
    0x0CE7: 'foliage',
    0x0CE8: 'foliage',
    0x0CE9: 'foliage',
    0x0CEA: 'wood',
    0x0CEE: 'foliage',
    0x0CF2: 'foliage',
    0x0CF5: 'wood',
    0x0CF6: 'wood',
    0x0CF7: 'wood',
    0x0D0C: 'foliage',
    0x0D0D: 'foliage',
    0x0D0E: 'foliage',
    0x0D0F: 'detail',
    0x0D10: 'foliage',
    0x0D11: 'foliage',
    0x0D12: 'detail',
    0x0D13: 'detail',
    0x0D14: 'detail',
    0x0D15: 'foliage',
    0x0D16: 'detail',
    0x0D17: 'detail',
    0x0D18: 'foliage',
    0x0D19: 'detail',
    0x0D94: 'wood',
    0x0D95: 'foliage',
    0x0D96: 'foliage',
    0x0D98: 'wood',
    0x0D99: 'foliage',
    0x0D9A: 'foliage',
    0x0D9B: 'foliage',
    0x0D9C: 'wood',
    0x0D9D: 'foliage',
    0x0D9E: 'foliage',
    0x0D9F: 'foliage',
    0x0DA0: 'wood',
    0x0DA1: 'foliage',
    0x0DA4: 'wood',
    0x0DA5: 'foliage',
    0x0DA6: 'foliage',
    0x0DA8: 'wood',
    0x0DA9: 'foliage',
    0x0DAA: 'foliage',
    0x0DF2: 'detail',
    0x0DF3: 'detail',
    0x0DF4: 'detail',
    0x0DF5: 'detail',
    0x0E21: 'detail',
    0x0E22: 'detail',
    0x0E23: 'detail',
    0x0E2E: 'detail',
    0x0E2F: 'detail',
    0x0E30: 'detail',
    0x0E31: 'detail',
    0x0E32: 'detail',
    0x0E33: 'detail',
    0x0E36: 'detail',
    0x0E3B: 'detail',
    0x0E3C: 'detail',
    0x0E3D: 'detail',
    0x0E3E: 'detail',
    0x0E3F: 'detail',
    0x0E40: 'metal',
    0x0E41: 'metal',
    0x0E42: 'wood',
    0x0E43: 'wood',
    0x0E56: 'wood',
    0x0E57: 'wood',
    0x0E59: 'wood',
    0x0E76: 'detail',
    0x0E77: 'wood',
    0x0E7B: 'detail',
    0x0E7E: 'detail',
    0x0E80: 'detail',
    0x0E9C: 'detail',
    0x0EA3: 'detail',
    0x0EB1: 'detail',
    0x0EB2: 'detail',
    0x0EBA: 'detail',
    0x0EC6: 'detail',
    0x0EC7: 'detail',
    0x0EC8: 'detail',
    0x0ED7: 'stone',
    0x0EE0: 'detail',
    0x0EE2: 'detail',
    0x0EE9: 'detail',
    0x0F07: 'detail',
    0x0F0C: 'detail',
    0x0F1D: 'detail',
    0x0F1E: 'detail',
    0x0F29: 'detail',
    0x0F2C: 'detail',
    0x0F34: 'detail',
    0x0F35: 'detail',
    0x0F41: 'detail',
    0x0F4F: 'detail',
    0x0F51: 'detail',
    0x0F52: 'detail',
    0x0F7B: 'foliage',
    0x0F95: 'detail',
    0x0F98: 'detail',
    0x0F9D: 'detail',
    0x0F9E: 'detail',
    0x0FA0: 'detail',
    0x0FAF: 'detail',
    0x0FB6: 'detail',
    0x0FBD: 'detail',
    0x0FBE: 'detail',
    0x0FEF: 'detail',
    0x1000: 'detail',
    0x1036: 'thatch',
    0x103A: 'detail',
    0x103B: 'detail',
    0x1067: 'detail',
    0x1069: 'detail',
    0x106A: 'detail',
    0x107A: 'detail',
    0x1085: 'detail',
    0x1087: 'detail',
    0x1088: 'detail',
    0x10DE: 'detail',
    0x10DF: 'detail',
    0x10E0: 'detail',
    0x113F: 'foliage',
    0x1150: 'foliage',
    0x1151: 'foliage',
    0x1164: 'foliage',
    0x118A: 'foliage',
    0x118B: 'detail',
    0x118D: 'detail',
    0x11C6: 'detail',
    0x11C8: 'foliage',
    0x11CA: 'foliage',
    0x11CB: 'foliage',
    0x11CC: 'foliage',
    0x11E2: 'grass',
    0x11E3: 'grass',
    0x11EA: 'detail',
    0x122A: 'detail',
    0x122B: 'detail',
    0x1274: 'wood',
    0x1275: 'wood',
    0x1276: 'wood',
    0x1277: 'wood',
    0x1278: 'wood',
    0x1279: 'wood',
    0x127A: 'wood',
    0x127B: 'metal',
    0x127C: 'wood',
    0x1364: 'detail',
    0x13B1: 'detail',
    0x13D1: 'detail',
    0x13D9: 'detail',
    0x13FB: 'metal',
    0x13FC: 'detail',
    0x1412: 'metal',
    0x142C: 'detail',
    0x142D: 'detail',
    0x142E: 'detail',
    0x14F8: 'thatch',
    0x1512: 'detail',
    0x1513: 'detail',
    0x154D: 'detail',
    0x154E: 'detail',
    0x154F: 'detail',
    0x155C: 'detail',
    0x155D: 'detail',
    0x155E: 'detail',
    0x155F: 'detail',
    0x15F8: 'wood',
    0x15FA: 'detail',
    0x15FB: 'detail',
    0x15FE: 'detail',
    0x1603: 'detail',
    0x1604: 'detail',
    0x1761: 'detail',
    0x1762: 'detail',
    0x1765: 'detail',
    0x1774: 'stone',
    0x1781: 'grass',
    0x1785: 'grass',
    0x1787: 'grass',
    0x1797: 'water',
    0x179E: 'water',
    0x179F: 'water',
    0x17A0: 'water',
    0x17A1: 'water',
    0x17A2: 'water',
    0x17A3: 'water',
    0x17A4: 'water',
    0x17A9: 'water',
    0x17AA: 'water',
    0x17AB: 'water',
    0x17AC: 'water',
    0x17AF: 'water',
    0x17B0: 'water',
    0x17B2: 'water',
    0x1852: 'metal',
    0x1872: 'detail',
    0x1874: 'detail',
    0x18C7: 'metal',
    0x18DB: 'detail',
    0x1983: 'stone',
    0x1984: 'stone',
    0x1BC8: 'detail',
    0x1BC9: 'detail',
    0x1BCA: 'detail',
    0x1BCB: 'detail',
    0x1BCC: 'detail',
    0x1BCD: 'detail',
    0x1BCE: 'detail',
    0x1BCF: 'detail',
    0x1BD3: 'detail',
    0x1BDE: 'detail',
    0x1BDF: 'detail',
    0x1BE1: 'detail',
    0x1BE2: 'detail',
    0x1BEA: 'detail',
    0x1BF1: 'detail',
    0x1BFC: 'detail',
    0x1BFD: 'detail',
    0x1CC6: 'detail',
    0x1DB8: 'wood',
    0x1E25: 'detail',
    0x1E2A: 'wood',
    0x1EBC: 'metal',
    0x1F07: 'detail',
    0x1F08: 'detail',
    0x1F0A: 'detail',
    0x1F9B: 'detail',
    0x1FD4: 'detail',
    0x1FD5: 'detail',
    0x1FD6: 'detail',
    0x1FD7: 'detail',
    0x1FD8: 'detail',
    0x22A2: 'wood',
    0x22A3: 'wood',
    0x263E: 'detail',
    0x26B9: 'stone',
    0x27B3: 'wood',
    0x2807: 'detail',
    0x29FE: 'detail',
    0x29FF: 'detail',
    0x2A00: 'detail',
    0x2A01: 'detail',
    0x2A02: 'detail',
    0x2A03: 'detail',
    0x2A3C: 'detail',
    0x2D4F: 'detail',
    0x2FF9: 'stone',
    0x302F: 'detail',
    0x3030: 'detail',
    0x34B5: 'detail',
    0x34B6: 'detail',
    0x34B7: 'detail',
    0x34B8: 'detail',
    0x34FF: 'detail',
    0x3500: 'detail',
    0x3501: 'detail',
    0x3502: 'detail',
    0x3503: 'detail',
    0x3504: 'detail',
    0x3505: 'detail',
    0x3506: 'detail',
    0x3507: 'detail',
    0x3508: 'detail',
    0x3509: 'detail',
    0x350A: 'detail',
    0x351D: 'detail',
    0x351E: 'detail',
    0x351F: 'detail',
    0x3520: 'detail',
    0x3521: 'detail',
    0x3522: 'detail',
    0x3523: 'detail',
    0x3524: 'detail',
    0x3525: 'detail',
    0x3526: 'detail',
    0x3527: 'detail',
    0x3528: 'detail',
    0x352E: 'detail',
    0x352F: 'detail',
    0x3530: 'detail',
    0x3A97: 'wood',
    0x3B47: 'wood',
    0x3D6B: 'detail',
    0x40FF: 'detail',
    0x4B4E: 'detail',
    0x4B4F: 'detail',
    0x4B50: 'detail',
    0x4B51: 'detail',
    0x4B52: 'detail',
    0x4B53: 'detail',
    0x4B54: 'detail',
    0x4B55: 'detail',
    0x4B77: 'detail',
    0x4CCF: 'wood',
    0x4CD0: 'wood',
    0x4CD1: 'wood',
    0x4CD2: 'wood',
    0x4CD3: 'wood',
    0x4CD4: 'wood',
    0x4CD5: 'wood',
    0x4CD6: 'wood',
    0x4CD7: 'wood',
    0x4CD8: 'wood',
    0x4CD9: 'wood',
    0x4FD6: 'detail',
    0x4FD7: 'detail',
    0x4FD8: 'detail',
    0x4FD9: 'detail',
    0x4FDA: 'detail',
    0x50C7: 'wood',
    0x531C: 'wood',
    0x5322: 'detail',
    0x5323: 'detail',
    0x5324: 'detail',
    0x5325: 'detail',
    0x53A1: 'detail',
    0x53A2: 'detail',
    0x53A3: 'detail',
    0x53A4: 'detail',
    0x53A5: 'detail',
    0x540C: 'wood',
    0x5469: 'detail',
    0x546A: 'detail',
    0x546B: 'detail',
    0x546C: 'detail',
    0x546D: 'detail',
    0x546E: 'detail',
    0x546F: 'detail',
    0x5470: 'detail',
    0x5471: 'detail',
    0x5472: 'detail',
    0x56BD: 'detail',
    0x56BE: 'detail',
    0x56BF: 'detail',
    0x56C0: 'detail',
    0x56C1: 'detail',
    0x56C2: 'detail',
    0x56C3: 'detail',
    0x56C4: 'detail',
    0x56D1: 'detail',
    0x56D2: 'detail',
    0x56D3: 'detail',
    0x56D4: 'detail',
    0x56D5: 'detail',
    0x56D6: 'detail',
    0x56D7: 'detail',
    0x5762: 'detail',
    0x5763: 'detail',
    0x5764: 'detail',
    0x576B: 'detail',
    0x576C: 'detail',
    0x576D: 'detail',
    0x576E: 'detail',
    0x5778: 'metal',
    0x5779: 'metal',
    0x577A: 'metal',
    0x638A: 'detail',
    0x638B: 'detail',
    0x638C: 'detail',
    0x638D: 'detail',
    0x63C0: 'detail',
}
authored_static_dir = root / 'tools/skara-sources/statics'

def join_period(image, overlap):
    """Fold a source strip across one axis and place the seam through quiet features."""
    height, width = image.shape[:2]
    end, start = image[:, -overlap:], image[:, :overlap]
    error = np.mean(np.abs(start - end), axis=2)
    # Prefer matching dark mortar or gaps under grass blades over lit faces.
    error += np.maximum(start.mean(axis=2), end.mean(axis=2)) * .12
    error[:, :8] += 10_000
    error[:, -8:] += 10_000
    offsets = np.arange(overlap)
    prev = error[0].copy()
    parents = np.empty((height, overlap), dtype=np.int16)
    for y in range(1, height):
        neighbors = np.stack((np.r_[np.inf, prev[:-1]], prev, np.r_[prev[1:], np.inf]))
        step = neighbors.argmin(axis=0)
        parents[y] = offsets + step - 1
        prev = error[y] + neighbors[step, offsets]

    seam = np.empty(height, dtype=np.int16)
    seam[-1] = prev.argmin()
    for y in range(height - 1, 0, -1):
        seam[y - 1] = parents[y, seam[y]]
    mix = np.clip((offsets[None, :] - seam[:, None] + 2.5) / 5, 0, 1)
    joined = image[:, :width - overlap].copy()
    joined[:, :overlap] = end * (1 - mix[:, :, None]) + start * mix[:, :, None]
    return joined


def reference_ground(kind, size=size):
    """Bake the authored source in map UV, keeping the day/night colour separate."""
    source_path = root / 'tools/skara-sources' / (kind + '.png')
    with Image.open(source_path) as source_image:
        pixels = np.asarray(source_image.convert('RGB'), dtype=np.float32)

    # Remove the discontinuities of a finite swatch before projection. Resize
    # across padded borders so the sampler treats the source as periodic.
    overlap = max(20, min(pixels.shape[:2]) // 15)
    pixels = join_period(pixels, overlap)
    pixels = join_period(pixels.swapaxes(0, 1), overlap).swapaxes(0, 1)
    period_h, period_w = pixels.shape[:2]
    pad = 4
    tiled = np.pad(np.uint8(np.clip(pixels, 0, 255)), ((pad, pad), (pad, pad), (0, 0)), mode='wrap')
    rgb = np.asarray(Image.fromarray(tiled).resize(
        (size, size), Image.Resampling.LANCZOS,
        box=(pad, pad, pad + period_w, pad + period_h)), dtype=np.float32)

    # World U/V are the map axes. Rotate the texture's feature directions into
    # projected screen X/Y, so short setts and thin grass leaves stay readable.
    y, x = np.indices((size, size))
    rgb = rgb[(x + y) % size, (x - y) % size]
    luma = rgb @ np.array([.2126, .7152, .0722], dtype=np.float32)
    if kind == 'road':
        # Keep dark mortar, lift the stone faces and retain quiet mineral colour.
        # The blue in the night reference belongs to the light.
        base = np.maximum(luma * 1.15 - 2, 0)
        face = np.clip((luma - 22) / 50, 0, 1)
        mineral = rgb - luma[:, :, None]
        rgb = base[:, :, None] + face[:, :, None] * [6, 3, 2] + mineral * .28
        height = np.clip((luma - 18) / 86, 0, 1)
        tint_mask = None
    else:
        red, green, blue = np.moveaxis(rgb, 2, 0)
        # Target the pigmented leaves and keep the soil in the deeper gaps.
        tint_mask = np.clip((green - np.maximum(red, blue) - 4) / 16, 0, 1)
        tint_mask *= np.clip((green - 13) / 24, 0, 1)
        local = sum(np.roll(green, shift, axis=axis)
                    for axis in (0, 1) for shift in (-4, 4)) / 4
        leaf_detail = np.clip(green - local, -12, 22) * tint_mask
        rgb = np.stack((red*.90 + green*.28 + 5 + leaf_detail*.36,
                        green*1.22 + 6 + leaf_detail*.46,
                        blue*.84 + green*.10 + 4 + leaf_detail*.13), axis=-1)
        height = np.clip((green + leaf_detail*.30 - 17) / 66, 0, 1)
    return rgb, height, tint_mask


def roof_courses(u, v):
    course = v*art.SHINGLE_ROWS
    row = int(course)
    lane = (u*art.SHINGLE_COLUMNS+(row%2)*.5+.08*art.sin(row*art.pi/2))%art.SHINGLE_COLUMNS
    x,y=lane%1,course%1
    seam=art.smooth(min(x,1-x)*14)*art.smooth(min(y,1-y)*15)
    grain=art.rng.uniform(-5,5)+4*art.sin(u*art.pi*117+art.sin(v*art.pi*63))
    value=27+seam*(65+art.shingles[row][int(lane)]+grain)
    return value,value,value


# The swatches describe material colours; directional lighting is not baked into them.
settings = {
    'road': (None, (1, 1, 1), .76, .75, 'stone'),
    'grass': (None, (1, 1, 1), .92, .21, 'grass'),
    'dirt': (art.plaster, (.61, .51, .39), .92, .77, 'dirt'),
    'wood': (art.thatch, (1.07, .82, .59), .81, .58, 'wood'),
    'slate': (roof_courses, (.92, .97, 1.02), .65, .67, 'stone'),
    'roof': (roof_courses, (1.24, .91, .72), .78, .58, 'wood'),
    'plaster': (art.plaster, (1.17, 1.13, 1.05), .84, .35, 'stone'),
    'stone': (art.masonry, (1.06, 1.04, 1), .82, .64, 'stone'),
    'thatch': (art.thatch, (1.17, .96, .61), .94, .32, 'wood'),
    'water': (art.water, (.19, .65, .85), .16, 0, 'water'),
    'foliage': (art.grass, (.68, 1.19, .55), .86, .21, 'foliage'),
    'metal': (lambda u, v: (96, 96, 96), (1, 1, 1), .45, .38, 'metal'),
    'detail': (lambda u, v: (96, 96, 96), (1, 1, 1), .72, .25, 'detail'),
}

def png(name, values):
    Image.fromarray(np.asarray(values, dtype=np.uint8)).save(out / name, optimize=True)
    return name

def auxiliary(key, height, roughness, sheltered):
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * .95
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * .95
    normal = np.stack((-dx, -dy, np.ones_like(height)), axis=-1)
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    return dict(normal=png(key+'-normal.png', (normal*.5+.5)*255+.5),
                roughness=png(key+'-roughness.png', np.clip((roughness+(height-.5)*.12)*255, 0, 255)),
                occlusion=png(key+'-ao.png', np.clip(255-(1-height)*sheltered*52, 0, 255)))

def static_relief_maps(prefix, grey, coverage, faces, roughness, stone, steel=None):
    # Compare pixels with their own face so dark sides and cutout borders
    # do not turn into mortar. Keep the large-scale lighting in the renderer.
    relief = np.zeros_like(grey)
    for face in np.unique(faces):
        if face == 0:
            continue
        inside = faces == face
        weight = coverage * inside
        fine = blur_sprite(grey, weight, 1.2)
        base = blur_sprite(grey, weight, 5)
        relief[inside] = (fine - base)[inside]

    height = np.clip(relief / (31 if stone else 45), -.65, .55)
    # Clamp finite differences to a face. This also protects slice boundaries.
    def neighbor(axis, shift):
        sample = np.roll(height, shift, axis)
        valid = np.roll(faces, shift, axis) == faces
        edge = [slice(None), slice(None)]
        edge[axis] = 0 if shift > 0 else -1
        valid[tuple(edge)] = False
        return np.where(valid, sample, height)

    dx = (neighbor(1, -1) - neighbor(1, 1)) * .9
    dy = (neighbor(0, -1) - neighbor(0, 1)) * .9
    normal = np.stack((-dx, -dy, np.ones_like(height)), axis=-1)
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    recess = np.clip(-relief / (22 if stone else 32), 0, 1)
    ao = 1 - recess * (.36 if stone else .22)
    rough = np.clip(roughness + recess * .19 + height * .08, .16, .97)
    if steel is not None:
        # The cutting face is polished, while darker steel is less smooth.
        rough[steel] = np.clip(.26 - (grey[steel] - 95) / 340, .16, .39)
        ao[steel] = 1 - recess[steel] * .12

    return dict(normal=png(prefix+'-normal.png', (normal*.5+.5)*255+.5),
                roughness=png(prefix+'-roughness.png', rough*255+.5),
                occlusion=png(prefix+'-ao.png', ao*255+.5))

materials, colours = {}, {}
for key, (paint, tint, rough, wet, surface) in settings.items():
    if key in ('road','grass'):
        # The original recipe consumed one RNG draw per texel. Preserve the
        # shared stream position for the unaffected facade and roof swatches.
        for _ in range(size*size):
            art.rng.random()
        rgb, height, tint_mask = reference_ground(key)
        rgb = np.uint8(np.clip(rgb,0,255))
    else:
        raw = np.array([paint((x+.5)/size, (y+.5)/size)
                        for y in range(size) for x in range(size)], dtype=np.float32).reshape((size,size,3))
        height = np.clip(raw.mean(axis=2)/150, 0, 1)
        value = raw[:,:,1]*1.4 if key=='foliage' else raw.mean(axis=2)
        if key=='water':
            value=88+(value-65)*.72
        rgb=np.uint8(np.clip(value[:,:,None]*np.array(tint),0,255))
    colours[key] = rgb
    materials[key] = dict(albedo=png(key+'.png',rgb), surface=surface, wetResponse=wet,
                          **auxiliary(key, height, rough, 0 if key == 'water' else .65))
    if key == 'grass':
        materials[key]['tintMask'] = png('grass-tint-mask.png', tint_mask * 255 + .5)
        # Linear reflectance multipliers. These affect vegetation, not incident light.
        materials[key]['variants'] = dict(spring=[1.02, 1.05, .96],
                                          summer=[.91, 1.09, .82],
                                          autumn=[1.40, .77, .70])

# In map UV order: east (+X) at U=1, south (+Y) at V=1. IDs with the
# same name can be opposing edges. Confirmed against atlas pigments and map neighbours.
rock_edges = {
    0x067D: 'south', 0x067E: 'east', 0x067F: 'west', 0x0680: 'north',
    0x0685: 'southeast', 0x0686: 'northwest', 0x0687: 'southwest', 0x0688: 'northeast',
}
dirt_edges = {0x0681:'northwest', 0x0682:'southeast', 0x0683:'northeast', 0x0684:'southwest'}

def points(item):
    return [i for i in item['instances'] if 'x' in i and region[0] <= i['x'] <= region[2]
            and region[1] <= i['y'] <= region[3]]

lands = {(i['x'],i['y']):(int(a['graphic_hex'],16),i['z'])
         for a in source if a['kind']=='land' for i in points(a)}
grass_graphics = frozenset(range(0x0003, 0x0007))
# Shore graphics with turf on the original TexMap. Bare bank faces (008D,
# 0091, 0095) keep their existing dirt-only material.
bank_graphics = {0x008E, 0x008F, 0x0092, 0x0093, 0x0097, 0x0098, 0x0099,
                 0x009A, 0x009B, 0x00A0, 0x00A1, 0x00A2, 0x00A3}


def grass_blend_placements(graphic, family, instances):
    if family != 'forest' and graphic not in bank_graphics and graphic not in dirt_edges:
        return []
    placements = []
    for i in instances:
        x, y = i['x'], i['y']
        corners = 0
        # The four cells sharing a vertex must agree on its grass coverage.
        for bit, (u, v) in enumerate(((0, 0), (1, 0), (0, 1), (1, 1))):
            if any(lands.get((x+u-dx, y+v-dy), (None, None))[0] in grass_graphics
                   for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1))):
                corners |= 1 << bit
        if corners:
            placements.append(dict(x=x, y=y, corners=corners))
    return placements

def uv_grid(n, flat):
    y,x=np.indices((n,n),dtype=np.float32)
    x=(x+.5)/n
    y=(y+.5)/n
    return (x+y-.5,y-x+.5) if flat else (x,y)


def grass_border_mask(corners, bank):
    """Blend to shared turf at map edges, with broken tufts inside the tile."""
    u, v = uv_grid(352, False)
    a, b, c, d = (float(bool(corners & (1 << bit))) for bit in range(4))

    def edge_weight(t, start, end):
        if start == end:
            return start
        fraction = detail_art.unit((t if end else 1-t) * 1.55 - .28)
        return fraction * fraction * (3 - 2 * fraction)

    boundary = np.minimum.reduce([u, 1-u, v, 1-v])
    blades = detail_art.leaves((u-v)*22, (u+v)*22, 2.55, 89)
    width, roughness = (.17, .09) if bank else (.37, .19)
    reach = width + blades * roughness * detail_art.unit(boundary * 18)

    def falloff(distance):
        amount = detail_art.unit((reach - distance) / (reach - .018))
        return amount * amount * (3 - 2 * amount)

    # The maximum keeps corners soft; at a shared edge it depends only
    # on the two values at that edge.
    return np.maximum.reduce([
        falloff(v) * edge_weight(u, a, b), falloff(1-v) * edge_weight(u, c, d),
        falloff(u) * edge_weight(v, a, c), falloff(1-u) * edge_weight(v, b, d),
    ])


def bake_grass_borders(tiles):
    profiles = {(p['corners'], t['material'] == 'dirt')
                for t in tiles for p in t.get('grassBlendAt', [])}
    for corners, bank in sorted(profiles):
        square = grass_border_mask(corners, bank)
        n = len(square)
        y, x = np.indices(square.shape)
        u, v = x+y+1-n//2, y-x+n//2
        # Extend the boundary outside the diamond for filtering.
        diamond = square[v.clip(0, n-1), u.clip(0, n-1)]
        for form, values in (('flat', diamond), ('slope', square)):
            mask = Image.fromarray(np.uint8(values * 255 + .5))
            for pixels in land_levels:
                prefix = 'grass-bank-edge' if bank else 'grass-edge'
                name = f'{prefix}-{corners:X}-{form}.png'
                file = name if pixels == 176 else level_name(name, pixels)
                mask.resize((pixels, pixels), Image.Resampling.BOX).save(out / file, optimize=True)

def edge_mask(graphic, edge, flat, image):
    # Decode the low-resolution material occupancy in map UV. Both sprite
    # shapes use this same footprint so a terrain slope cannot rotate the edge.
    raw=np.asarray(image.convert('RGBA')).astype(np.float32)
    sy,sx=np.indices((176,176),dtype=np.float32)
    uu,vv=(sx+.5)/176,(sy+.5)/176
    h,w=raw.shape[:2]
    sample_x=np.clip(((uu-vv+1)*w/2).astype(int),0,w-1)
    sample_y=np.clip(((uu+vv)*h/2).astype(int),0,h-1)
    # Pull any transparent edge samples one pixel toward the diamond center.
    outside=raw[sample_y,sample_x,3]==0
    sample_x=np.where(outside,sample_x+np.sign(w//2-sample_x),sample_x)
    sample_y=np.where(outside,sample_y+np.sign(h//2-sample_y),sample_y)
    r,g,b,_=np.moveaxis(raw[sample_y,sample_x],2,0)
    occupancy=np.clip((g-r-3)/16,0,1)*np.clip((g-b-6)/22,0,1)
    # Smooth the sampled occupancy on the order of one source pixel.
    occupancy=np.asarray(Image.fromarray(np.uint8(occupancy*255)).filter(
        ImageFilter.GaussianBlur(3))).astype(np.float32)/255
    exposure=1-occupancy

    values={'north':1-vv,'south':vv,'west':1-uu,'east':uu}
    sides=[value for name,value in values.items() if name in edge]
    is_road=graphic in rock_edges
    cutoff=.34 if len(sides)==1 else .17 if is_road else .50
    analytic=np.clip(.5+(sum(sides)-cutoff*len(sides))*10,0,1)
    border=np.minimum.reduce([uu,1-uu,vv,1-vv])
    # Only the narrow shared edge strip is constrained to match its neighbour.
    interior=np.clip((border-.028)/.10,0,1)
    rock=analytic*(1-interior)+exposure*interior
    # Soil and small gravel surface in the mixed strip, not across the entire tile.
    patch=.20+.10*interior*np.sin(36*uu+29*vv)*np.cos(52*vv-13*uu)
    earth=np.clip(4*rock*(1-rock)*patch,0,.30) if is_road else np.zeros_like(rock)
    channels=np.uint8(np.stack((rock,earth,np.zeros_like(rock)),axis=-1)*255+.5)
    if flat:
        y,x=np.indices((176,176))
        u=np.clip(x+y+1-88,0,175)
        v=np.clip(y-x+88,0,175)
        channels=channels[v,u]
    return png(f'{graphic:04X}-'+('land' if flat else 'slope')+'-blend.png',channels)


STONE_WINDOWS = {0x0022, 0x0023, 0x015C, 0x015D, 0x0162, 0x0163}
SMOOTH_CONTOURS = {0x0B24, 0x076C}
MAP_FILLERS = {0x0066, 0x0244}
land_levels = (44, 88, 176, 252)


def level_name(filename, pixels):
    return f'{Path(filename).stem}-{pixels}.png'


def land_surface(a, g):
    name = a['name'].lower()
    if name in ('forest', 'furrows', 'water', 'dirt'):
        return name
    if g in dirt_edges or g == 0x007E:
        return 'grass'
    if name == 'wooden floor':
        return 'wood'
    if name == 'stone':
        return 'stone'
    return None


def projected_land(a, g):
    # Flat art preserves the painted diamond, and slopes keep the exact
    # material placement of the original square TexMap.
    fields = {}
    for form, source_file in (('flat', a['png']), ('slope', a.get('texture', {}).get('png'))):
        if not source_file:
            continue
        native = Image.open(args.catalog / source_file).convert('RGBA')
        n = 252
        rgba = np.asarray(native.resize((n, n), Image.Resampling.BICUBIC), dtype=np.float32)
        coverage = np.asarray(native.getchannel('A').resize((n, n), Image.Resampling.NEAREST))
        rgb = rgba[:, :, :3]
        luma = rgb @ np.array([.2126, .7152, .0722], dtype=np.float32)
        body = blur_sprite(luma, coverage / 255., 3.5)
        micro = np.clip(luma - body, -15, 15)
        near_detail, far_detail = detail_art.ground(rgb, coverage, form, land_surface(a, g), g)
        u, v = uv_grid(n, form == 'flat')
        # The source controls shared tile boundaries. Taper only the newly
        # authored detail where the adjacent tile takes over.
        border = np.minimum.reduce([u, 1-u, v, 1-v])
        interior = np.clip(border * 38, 0, 1)[:, :, None]
        near = rgb + near_detail * interior
        far = rgb - (micro * .47)[:, :, None] + far_detail * interior
        detail_audit[('land', g, form)] = detail_metrics(near_detail * interior, coverage)
        for is_far, surface in ((False, near), (True, far)):
            name = f'land-{g:04X}-{form}' + ('-far.png' if is_far else '.png')
            image = Image.fromarray(np.dstack((np.uint8(np.clip(surface, 0, 255)), coverage)))
            for pixels in land_levels:
                file = name if pixels == 176 else level_name(name, pixels)
                filtered = image.resize((pixels, pixels), Image.Resampling.LANCZOS)
                filtered.putalpha(native.getchannel('A').resize((pixels, pixels), Image.Resampling.NEAREST))
                filtered.save(out / file, optimize=True)
            if form == 'slope':
                role = 'farSlopeAlbedo' if is_far else 'slopeAlbedo'
            else:
                role = 'farAlbedo' if is_far else 'albedo'
            fields[role] = name
    return fields



def static_material(a, g):
    if g in authored_statics: return authored_statics[g]
    name=a['name'].lower()
    if g in STONE_WINDOWS: return 'stone'
    if 'shingle' in name: return 'roof'
    if 'thatch roof' in name: return 'thatch'
    if 'tile roof' in name: return 'slate'
    # These two orientations each have large timber casements and small recessed windows.
    if g in (0x0156, 0x0157, 0x0207, 0x020A) or 'plaster' in name: return 'plaster'
    if any(word in name for word in ('stone','stairs','limestone')): return 'stone'
    if name=='water': return 'water'
    if 'leaves' in name: return 'foliage'
    if name in ('wooden wall','wooden boards'): return 'wood'
    return None

def wall_axis(a, g, instances):
    # Keep the installed pack's explicit orientations for pieces placed in
    # both directions or whose silhouette is ambiguous.
    if g in (0x0158, 0x016B, 0x01FF, 0x049E):
        return 'x'
    if g == 0x0202:
        return 'y'
    # The wall's one-tile run is a map-axis line. Use contiguous placements,
    # supplementing graphics used alone with the silhouette's upper half.
    positions={(i['x'],i['y']) for i in instances}
    x_count=sum((x+1,y) in positions for x,y in positions)
    y_count=sum((x,y+1) in positions for x,y in positions)
    if x_count!=y_count:
        return 'x' if x_count>y_count else 'y'
    alpha=np.asarray(Image.open(args.catalog/a['png']).convert('RGBA'))[:,:,3]
    yy,xx=np.where(alpha[:max(5, alpha.shape[0]//3)]>0)
    return 'x' if len(xx)>4 and np.std(xx)>0 and np.cov(xx,yy)[0,1]>0 else 'y'

def blur_sprite(values, coverage, radius):
    """Blur within the sprite silhouette so transparent pixels cannot darken its edge."""
    def blur(channel):
        image = Image.fromarray(np.uint8(np.clip(channel + .5, 0, 255)))
        return np.asarray(image.filter(ImageFilter.GaussianBlur(radius)), dtype=np.float32)

    weight = np.maximum(blur(coverage * 255), 1) / 255
    return blur(values * coverage) / weight


def pack_authored_static(native, g, key):
    prefix = f'{g:04X}'
    with Image.open(authored_static_dir / f'{prefix}.png') as source:
        if source.mode != 'RGBA' or source.size != (native.width * scale, native.height * scale):
            raise ValueError(f'{prefix}: expected RGBA artwork at {scale}× the logical size')
        rgba = np.array(source)

    rgb, alpha = rgba[:, :, :3].astype(np.float32), rgba[:, :, 3]
    visible = alpha > 0
    baseline = np.asarray(native.resize((alpha.shape[1], alpha.shape[0]), Image.Resampling.BICUBIC))
    detail_audit[('static', g, 'authored')] = detail_metrics(rgb - baseline[:, :, :3], alpha)
    sidecars = {
        'normal': (f'{prefix}-normal.png', 'RGB'),
        'roughness': (f'{prefix}-roughness.png', 'L'),
        'occlusion': (f'{prefix}-ao.png', 'L'),
        'faces': (f'{prefix}-faces.png', 'L'),
    }
    if any((authored_static_dir / filename).exists() for filename, _ in sidecars.values()):
        authored_maps = {}
        for role, (filename, mode) in sidecars.items():
            path = authored_static_dir / filename
            if not path.is_file():
                raise ValueError(f'{prefix}: missing authored material map {filename}')
            with Image.open(path) as image:
                if image.format != 'PNG' or image.size != (rgba.shape[1], rgba.shape[0]) or image.mode != mode:
                    raise ValueError(f'{filename}: expected {mode} PNG matching the albedo dimensions')
                if role == 'faces' and not np.array_equal(np.asarray(image), visible.astype(np.uint8) * 85):
                    raise ValueError(f'{filename}: expected face ID 85 on the albedo coverage and zero elsewhere')
            authored_maps[role] = path.read_bytes()

        albedo_name = f'{prefix}-albedo.png'
        (out / albedo_name).write_bytes((authored_static_dir / f'{prefix}.png').read_bytes())
        for role, (filename, _) in sidecars.items():
            (out / filename).write_bytes(authored_maps[role])
        return dict(albedo=albedo_name, faceNormals=[[0, 0, 1]],
                    **{role: filename for role, (filename, _) in sidecars.items()})

    y, x = np.indices(alpha.shape)
    faces = visible.astype(np.uint8)
    face_normals = [[0, 0, 1]]
    if g == 0x076C:
        # Use the same projected cap and side boundaries as the registered art.
        side = y + .5 > 180 - abs(x + .5 - 88)
        faces[visible & side & (x < 88)] = 2
        faces[visible & side & (x >= 88)] = 3
        face_normals.extend([[0, 1, 0], [1, 0, 0]])

    grey = rgb @ detail_art.LUMA
    coverage = alpha.astype(np.float32) / 255
    # Estimate subtle relief within the painted surface and exclude the outer cutout.
    local = blur_sprite(grey, coverage, 3)
    height = np.where(alpha >= 225, np.clip(.5 + (grey - local) / 140, .25, .75), .5)
    rough = settings[key][2]
    if g == 0x076C:
        maps = static_relief_maps(prefix, grey, coverage, faces, .71, stone=True)
    elif g in (0x1278, 0x127B):
        # Depth slicing put the blade on both graphics. Assign the same
        # cutting-face normal and roughness on both sides of the slice.
        steel = visible & (np.ptp(rgb, axis=2) < 32) & (grey > 42)
        faces[steel] = 2
        face_normals.append([.42, .18, .89])
        maps = static_relief_maps(prefix, grey, coverage, faces, settings['wood'][2], stone=False, steel=steel)
    elif g == 0x0B24:
        glass = (rgb[:, :, 0] > 100) & (rgb[:, :, 0] > rgb[:, :, 2] * 1.7)
        metal = visible & ~glass
        # The registered sprite is split by the ridge down the shaft and cap.
        faces[metal & (x < 54)] = 2
        faces[metal & (x >= 54)] = 3
        face_normals.extend([[.24, .73, .64], [.73, .24, .64]])
        rough = np.where(glass, .8, .38)
        maps = static_relief_maps(prefix, grey, coverage, faces, rough, stone=False, steel=metal)
    else:
        maps = None

    return dict(albedo=png(prefix + '-albedo.png', rgba), faces=png(prefix + '-faces.png', faces * 85),
                faceNormals=face_normals, **(maps or auxiliary(prefix, height, rough, .55)))


def bake_static(a, g, key, instances, name, seed, preserve_pigment=False):
    native = Image.open(args.catalog / a['png']).convert('RGBA')
    if g in authored_statics:
        return pack_authored_static(native, g, key)
    w, h = native.size
    dimensions = (w*4, h*4)
    matte = native.getchannel('A')
    native_coverage = np.asarray(matte, dtype=np.float32) / 255

    def enlarge(channel):
        return np.asarray(Image.fromarray(channel.astype(np.float32)).resize(
            dimensions, Image.Resampling.BICUBIC), dtype=np.float32)

    weight = enlarge(native_coverage)
    alpha = np.array(matte.resize(dimensions, Image.Resampling.NEAREST))
    if g in SMOOTH_CONTOURS or preserve_pigment:
        # Reconstruct fractional coverage around the projected silhouette.
        # Centre the transition on the original contour and suppress ringing.
        alpha = np.uint8(np.clip((weight - .11) / .78, 0, 1) * 255 + .5)
    elif g in STONE_WINDOWS:
        # Antialias the enclosed apertures. Keep the outer edges of modular
        # walls opaque at the joins with the adjoining stone components.
        enclosed = Image.fromarray(np.pad(255 - np.asarray(matte), 1, constant_values=255))
        ImageDraw.floodfill(enclosed, (0, 0), 127)
        holes = (np.asarray(enclosed)[1:-1, 1:-1] == 255).astype(np.float32)
        soft_holes = np.clip(enlarge(holes), 0, 1)
        hole_area = np.asarray(Image.fromarray(np.uint8(holes * 255)).filter(
            ImageFilter.MaxFilter(3)).resize(dimensions, Image.Resampling.NEAREST)) > 0
        alpha[hole_area] = np.uint8((1 - soft_holes[hole_area]) * 255 + .5)

    coverage = alpha.astype(np.float32) / 255
    if key == 'wood' and not preserve_pigment:
        base = np.asarray(native.convert('RGB').resize(dimensions, Image.Resampling.BICUBIC), dtype=np.float32)
        grey = base.mean(axis=2)
    else:
        pixels = np.asarray(native.convert('RGB'), dtype=np.float32)
        point_colour = np.asarray(native.convert('RGB').resize(dimensions, Image.Resampling.NEAREST), dtype=np.float32)
        filtered = np.stack([enlarge(channel * native_coverage) for channel in np.moveaxis(pixels, 2, 0)], axis=-1)
        threshold = .09 if preserve_pigment or g in SMOOTH_CONTOURS or g in STONE_WINDOWS else .70
        base = np.where(weight[:, :, None] > threshold, filtered / np.maximum(weight[:, :, None], .09), point_colour)
        base = np.clip(base, 0, 255)
        grey = base @ np.array([.2126, .7152, .0722], dtype=np.float32)
    surface = blur_sprite(grey, coverage, 2)
    form = blur_sprite(grey, coverage, 8)
    fine = np.clip(grey - surface, -15, 15)
    relief = np.clip(surface - form, -25, 25)
    red, green, blue = np.moveaxis(base, 2, 0)

    y, x = np.indices(alpha.shape, dtype=np.float32)
    x = (x + .5)/4 - w/2
    y = (y + .5)/4 - (h - 44)
    axis = wall_axis(a, g, instances)
    u, v = (y + x)/44, (y - x)/44
    if key in ('plaster', 'wood'):
        u, v = x/39, (y-x if axis=='x' else y+x)/39
    sx = np.int32(np.floor((u/4 % 1)*size))
    sy = np.int32(np.floor((v/4 % 1)*size))
    texture = colours[key][sy, sx].astype(np.float32)
    rng = np.random.default_rng(g)
    grain = rng.normal(0, 1.8, grey.shape)
    rgb = base.copy()
    if not preserve_pigment and key == 'stone':
        # Keep broad faces quiet. Mortar, chisel marks and tread edges derive
        # from the projected structure, with small independent mineral grain.
        texture_luma = texture.mean(axis=2)
        pitting = np.clip(texture_luma - blur_sprite(texture_luma, coverage, 2), -7, 7)
        delta = (surface - grey)*.25 + relief*.17 + pitting*.24 + grain
        if g in STONE_WINDOWS:
            # Keep the deep recess and aperture free of stone grain.
            delta *= np.clip((grey - 34) / 42, 0, 1)
        rgb += delta[:, :, None]
    elif not preserve_pigment and key == 'plaster':
        # A conservative pigment mask keeps recesses, glazing and exposed
        # wood legible. Paint subtle mineral flecks inside the pale plaster.
        pale = np.clip((grey - 75)/37, 0, 1) * (1 - np.clip((red-blue-23)/29, 0, 1))
        pale *= 1 - np.clip((blue-red-3)/15, 0, 1)
        plaster = texture.mean(axis=2)
        pores = np.clip(plaster - blur_sprite(plaster, coverage, 2.1), -12, 12)
        rgb += (fine*.18 + relief*.18 + pale*(pores*.42 + grain))[:, :, None]
        rgb += pale[:, :, None] * [2, 1, -1]
    elif not preserve_pigment and key in ('roof', 'slate'):
        # Use the tile's projected courses and lip shadows as a guide to the
        # bevel. Build detail inside the courses without a second tile grid.
        lip = np.clip(relief / 22, -1, 1)
        ridge = np.clip((grey - form)/36, -1, 1)
        grain_axis = np.sin(x*3.9 + y*2.1 + np.sin(y*2.7)*.75)
        rgb += (lip*9 + fine*.21 + ridge*grain_axis*3 + grain*.6)[:, :, None]
        warmth = np.clip(lip, 0, 1)
        rgb += warmth[:, :, None] * ([5, 2, -1] if key == 'roof' else [0, 1, 3])
    elif not preserve_pigment and key == 'foliage':
        # Separate leaf lobes before adding leaf-scale edges. Classify foliage
        # by pigment and preserve the authored bark and gaps.
        foliage = np.clip((green - red - 2)/15, 0, 1) * np.clip((green - blue + 1)/12, 0, 1)
        canopy = blur_sprite(grey, coverage, 17)
        lobes = np.clip(form - canopy, -20, 20)
        leaf_edges = np.clip(surface - form, -21, 22)
        glints = np.maximum(leaf_edges, 0) * np.clip((green - 38)/34, 0, 1)
        rgb += (foliage*(lobes*.43 + leaf_edges*.34 + fine*.22) + grain*.5)[:, :, None]
        rgb += (glints*foliage)[:, :, None] * [.42, .44, -.17]
    elif not preserve_pigment and key == 'metal':
        glass = np.clip((red - blue - 28) / 85, 0, 1) * np.clip((green - 54) / 90, 0, 1)
        metal = 1 - glass
        bevel = np.clip((surface - form) / 16, -.7, 1)
        ridge = np.maximum(fine, 0) * .29 + np.maximum(bevel, 0) * 6
        rgb += (metal * ridge)[:, :, None] * [.72, .87, 1.16]
        rgb += (glass * fine * .23)[:, :, None] * [1, .83, .25]
    elif not preserve_pigment and key == 'water':
        # The runtime moves this wave-bearing sprite through the legacy water
        # draw path. Keep the projected crests and add fine detail only to them.
        wave = np.clip(grey - form, -26, 26)
        crest = np.maximum(wave, 0)
        lace = np.sin((x+y)*2.1 + np.sin((x-y)*1.1)*1.4)
        rgb += (wave*.48 + crest*lace*.15)[:, :, None] * [.63, 1.08, 1.26]
    elif not preserve_pigment and key == 'wood':
        rgb += (relief*.21)[:, :, None]
    elif not preserve_pigment and key == 'thatch':
        # Keep the roof's two original values and straw-gold pigment. Add only
        # short fibres at the subpixel scale, following each roof orientation.
        across = x + (y if g <= 0x05A6 else -y) * .76
        along = y - (x if g <= 0x05A6 else -x) * .42
        fibre = np.sin(across * 7.8 + .65 * np.sin(along * 2.7 + across * 2.1))
        interruptions = .53 + .47 * np.sin(along * 3.1 + np.sin(across * 2.8))
        delta = (surface - grey) * .18 + fibre * interruptions * 3.7 + grain * .65
        rgb += delta[:, :, None] * [1, .90, .65]

    family = detail_art.static_family(name, key)
    new_detail = detail_art.static(base, coverage, family, axis, a['alpha_bbox'], seed)
    if key == 'plaster':
        # Separate the pale render from darker trim and coloured glass.
        plaster = np.clip((grey - 69) / 42, 0, 1) * (
            1 - np.clip((np.maximum(red, blue) - np.minimum(red, blue) - 12) / 28, 0, 1))
        mineral = detail_art.static(base, coverage, 'mineral', axis, a['alpha_bbox'], seed)
        new_detail = new_detail * (1 - plaster[:, :, None]) + mineral * plaster[:, :, None]
    if g in STONE_WINDOWS:
        new_detail *= np.clip((grey - 30) / 42, 0, 1)[:, :, None]
    rgb += new_detail
    detail_audit[('static', g, family)] = detail_metrics(new_detail, alpha)
    height = np.clip((grey + (new_detail @ detail_art.LUMA) * .32) / 150, 0, 1)
    upper=np.ones(alpha.shape,dtype=bool)
    name=a['name'].lower()
    pitched=key in ('roof','slate','thatch')
    compound='stairs' in name or 'roof' in name or pitched or ('sandstone' in name and 'wall' not in name)
    if compound:
        # A separate face ID distinguishes the tread/top from the projecting front.
        upper = grey >= np.asarray(Image.fromarray(np.uint8(grey)).filter(ImageFilter.GaussianBlur(9)))*.92
        if pitched:
            upper = (y-x) < np.median((y-x)[alpha>0])
    indexes=np.where(alpha>0,np.where(upper,1,2),0)
    normals = ([[0,0,1],[1,0,0] if axis=='y' else [0,1,0]] if compound else
        [[0,1,0] if axis=='x' else [1,0,0]] if key in ('plaster','wood') or 'wall' in name or g in STONE_WINDOWS else [[0,0,1]])
    if pitched:
        # The two pitched graphics run in opposite map directions; only
        # the ridge sprite contains both planes.
        direction = 0 if g in (0x05CE,0x05BF,0x05A5,0x05A8) else -1 if g in (0x05D0,0x05C1,0x05A6,0x05A9) else 1
        normals = [[0,-.479,.878],[0,.479,.878]] if not direction else [[0,direction*.479,.878]]
        if key=='thatch':
            normals=[[n[1],0,n[2]] for n in normals]
        if direction:
            indexes = np.where(alpha>0,1,0)
    if key=='foliage':
        normals=[[0,0,1]]
    prefix=f'{g:04X}'
    maps = (static_relief_maps(prefix, rgb @ detail_art.LUMA, alpha / 255., indexes, .74, stone=True)
            if key == 'stone' and ('wall' in name or g in STONE_WINDOWS)
            else auxiliary(prefix,height,settings[key][2],.55))
    return dict(albedo=png(prefix+'-albedo.png',np.dstack((np.uint8(np.clip(rgb,0,255)),alpha))),
                faces=png(prefix+'-faces.png',indexes*85), faceNormals=normals,
                **maps)

# The client resolves animation offsets before looking up HD art.
frame_owners = {}
for base in source:
    if base['kind'] != 'static' or not points(base):
        continue
    offsets = base.get('art_animation', {}).get('frame_offsets', [])
    if offsets:
        for offset in sorted(set([0, *offsets])):
            frame_owners.setdefault(base['graphic_decimal'] + offset, base)

def detail_metrics(delta, alpha):
    # Measure the painted signal in opaque interiors, independent of filtering
    # or an alpha edge. The audit measures production coverage, not art quality.
    visible = alpha >= 225
    values = abs(delta @ detail_art.LUMA)
    sampled = values[visible] if np.any(visible) else values[alpha > 0]
    return {'mean_delta': round(float(sampled.mean()), 2),
            'max_delta': round(float(sampled.max()), 2)}


detail_audit = {}
tiles, inventory = [], []
for a in source:
    instances = points(a)
    g = int(a['graphic_hex'], 16)
    is_land = a['kind'] == 'land'
    owner = None if is_land else frame_owners.get(g)
    if (not instances and owner is None) or not a.get('png') or not a.get('alpha_bbox'):
        continue
    name = (owner or a)['name'].lower()
    authored_land = land_surface(a, g) if is_land else None
    preserve_pigment = False
    if is_land:
        if g in MAP_FILLERS:
            continue
        if authored_land:
            key, other, edge = authored_land, None, None
        elif g in rock_edges:
            key, other, edge = 'grass', 'road', rock_edges[g]
        else:
            key = {'grass':'grass', 'cobblestones':'road', 'stone':'stone', 'wooden floor':'wood'}.get(name)
            other = edge = None
    else:
        key = static_material(a, g)
        preserve_pigment = key is None or owner is not None
        if key is None:
            if name in ('stump', 'fallen log', 'wood', 'tree', 'sapling') or name.startswith('wooden ') or name.endswith(' tree'):
                key = 'wood'
            elif name == 'metal chest':
                key = 'metal'
            elif any(word in name for word in ('needles', 'hedge', 'flower', 'grasses', 'plant')):
                key = 'foliage'
            else:
                key = 'detail'
    if key is None: continue
    w,h=a['width'],a['height']
    tile=dict(kind=a['kind'],graphic=g,material=key,width=w,height=h,scale=4,
              anchor=[22-w//2,44-h] if not is_land else [0,0])
    if is_land:
        tile['texId']=a['texture_id']
        if authored_land:
            tile.update(projected_land(a, g))
            placements = grass_blend_placements(g, authored_land, instances)
            if placements:
                tile['grassBlendAt'] = placements
        elif other:
            tile.update(secondary=other,transitionSoil='dirt' if g in rock_edges else None,edge=edge,
                        transition=edge_mask(g,edge,True,Image.open(args.catalog/a['png'])))
            if a.get('texture'):
                tile['slopeTransition']=edge_mask(g,edge,False,Image.open(args.catalog/a['png']))
    else:
        seed = owner['graphic_decimal'] if owner else g
        tile.update(bake_static(a, g, key, instances or points(owner), name, seed, preserve_pigment))
        if owner is not None:
            tile['animationBase'] = owner['graphic_decimal']
        tile['occluder']=dict(alpha='albedo',minZ=0,maxZ=max(a.get('height_z',0),1), canopy=key=='foliage')
        tile['visualHeight']=max(a.get('height_z',0),1)
        face_top=tile['visualHeight']
        if key in ('roof','slate','thatch'): face_top=max(face_top,12)
        tile['faceHeightRanges']=[[0,face_top] for _ in tile['faceNormals']]
        if 'wall' in name or key=='plaster' or g in STONE_WINDOWS:
            overrides=[]
            for i in instances:
                x,y=i['x'],i['y']
                # Known rectangular facade: X=6922 is the outward face at the brazier.
                normal = [1,0,0] if x==6922 and 224<y<234 else [0,-1,0] if y==224 and 6907<x<6922 else None
                if normal is not None:
                    overrides.append(dict(x=x,y=y,z=i['z'],faceNormals=[normal]))
            if overrides:
                tile['instanceFaceOverrides']=overrides
    tiles.append(tile)
    inventory.append(dict(kind=a['kind'],graphic=g,name=a['name'],instances=instances,
                          material=key,metadata=tile,flags=a['flags']))
emitters=[]
for a in source:
    if a['kind']=='static' and int(a['graphic_hex'],16) in (0x0B24,0x0E31) and points(a):
        is_brazier=int(a['graphic_hex'],16)==0x0E31
        if is_brazier:
            image=Image.open(args.catalog/a['png']).convert('RGBA')
            image_scale=1
        else:
            image=Image.open(out/'0B24-albedo.png').convert('RGBA')
            image_scale=scale
        rgba=np.asarray(image).astype(np.int16)
        yy,xx=np.indices(rgba.shape[:2])
        mask=(rgba[:,:,3]>0) & (rgba[:,:,0]>85) & (rgba[:,:,0]>rgba[:,:,2]*1.6)
        mask &= yy < (19 if is_brazier else image.height*.59)
        scaled=Image.fromarray(np.uint8(mask*255)).resize(
            (image.width*scale//image_scale,image.height*scale//image_scale), Image.Resampling.NEAREST)
        filename=a['graphic_hex'][2:]+'-emission.png'
        scaled.save(out/filename,optimize=True)
        emitters.append(dict(graphic=int(a['graphic_hex'],16),mask=filename,
                             anchor=[(float(np.mean(xx[mask])) if mask.any() else image.width/2)/image_scale,
                                     (float(np.mean(yy[mask])) if mask.any() else image.height*.2)/image_scale],
                             instances=points(a)))

def resize_periodic(rgb, width):
    pad = 16
    wrapped = np.pad(rgb, ((pad, pad), (pad, pad), (0, 0)), mode='wrap')
    return np.asarray(Image.fromarray(wrapped).resize(
        (width, width), Image.Resampling.LANCZOS, box=(pad, pad, pad + size, pad + size)))

def blur_periodic(channel, radius):
    pad = int(radius * 4 + 2)
    wrapped = np.pad(np.uint8(np.clip(channel + .5, 0, 255)), pad, mode='wrap')
    blurred = Image.fromarray(wrapped).filter(ImageFilter.GaussianBlur(radius))
    return np.asarray(blurred, dtype=np.float32)[pad:-pad, pad:-pad]


def road_far(rgb):
    """Soften mineral grain inside each stone, keeping the original joint layout."""
    luma = rgb @ np.array([.2126, .7152, .0722], dtype=np.float32)
    structure = blur_periodic(luma, 1.3)
    local = blur_periodic(luma, 5)
    joints = np.clip((local - structure - 3) / 15, 0, 1) * np.clip((61 - structure) / 25, 0, 1)
    face_weight = 1 - joints
    weight = np.maximum(blur_periodic(face_weight * 255, 2.5), 1)
    face = blur_periodic(luma * face_weight, 2.5) * 255 / weight
    delta = (face - luma) * face_weight * .88 - joints * 17
    return np.uint8(np.clip(rgb + delta[:, :, None] + 2, 0, 255))


def grass_clusters(rgb):
    """Make four tiles per side of leaf clusters with shared near/far roots."""
    fine = rgb.astype(np.float32)
    width = rgb.shape[0]
    density = width / size
    softened = np.stack([blur_periodic(channel, 2.9 * density)
                         for channel in np.moveaxis(fine, 2, 0)], axis=-1)
    far = fine * .30 + softened * .70
    rng = np.random.default_rng(6971)
    grid = 14
    radius = int(np.ceil(25 * density))
    offsets = np.arange(-radius, radius + 1)
    y, x = np.meshgrid(offsets / density, offsets / density, indexing='ij')
    dy, dx = np.meshgrid(offsets, offsets, indexing='ij')
    for row in range(grid):
        for column in range(grid):
            jitter_x, jitter_y, turn, extent = rng.random(4)
            u = int((column + .2 + .6 * jitter_x) * width / grid)
            v = int((row + .2 + .6 * jitter_y) * width / grid)
            index = ((dy + v) % width, (dx + u) % width)
            turn = (turn - .5) * 2.8
            extent = .76 + .5 * extent
            root = np.exp(-((x / 10)**2 + (y / 7)**2) / extent**2)
            far[index] -= root[:, :, None] * [7, 15, 5]
            fine[index] -= root[:, :, None] * [4, 9, 3]
            for angle, length, blade_width in ((-.9, 16, 3.8), (-.13, 22, 4), (.8, 17, 3.5),
                                         (-1.45, 13, 1.5), (.41, 19, 1.6), (1.2, 12, 1.3)):
                angle += turn
                along = (x * np.sin(angle) - y * np.cos(angle)) / (length * extent)
                across = x * np.cos(angle) + y * np.sin(angle) - 4 * np.clip(along, 0, 1)**2
                taper = np.clip(1.12 - along, .22, 1)
                blade = np.clip(1 - abs(across) / (blade_width * taper), 0, 1)
                blade *= np.clip(along * 5, 0, 1) * np.clip((1 - along) * 7, 0, 1)
                fine[index] += blade[:, :, None] * [21, 32, 8]
                if blade_width >= 3:
                    far[index] += blade[:, :, None] * [33, 47, 13]
    return np.uint8(np.clip(fine, 0, 255)), np.uint8(np.clip(far, 0, 255))


def foliage_far(filename):
    # Normalized blur preserves alpha cutouts. The green mask preserves any
    # visible bark while quieting grain inside the same canopy lobes.
    image = np.asarray(Image.open(out / filename).convert('RGBA'))
    rgb = image[:, :, :3].astype(np.float32)
    alpha = image[:, :, 3]
    coverage = alpha.astype(np.float32) / 255
    low = np.stack([blur_sprite(channel, coverage, 3) for channel in np.moveaxis(rgb, 2, 0)], axis=-1)
    green = rgb[:, :, 1]
    leaves = np.clip((green - rgb[:, :, 0] - 2) / 16, 0, 1)
    group = np.clip(blur_sprite(green, coverage, 7) - blur_sprite(green, coverage, 22), -19, 24)
    far = rgb + (low - rgb) * leaves[:, :, None] * .33
    far += (group * leaves)[:, :, None] * [.46, .65, .25]
    return np.dstack((np.uint8(np.clip(far, 0, 255)), alpha))


def road_surface_normals(rgb, pixels):
    # Compute distance into stone from sustained dark joints. Using periodic
    # neighbours keeps split stones continuous at the swatch boundaries.
    luma = rgb @ np.array([.2126, .7152, .0722], dtype=np.float32)
    smooth = blur_periodic(luma, 1.1)
    joints = (smooth < 48) & (smooth < blur_periodic(luma, 6) - 3)
    distance = np.where(joints, 0., 14.).astype(np.float32)
    for _ in range(14):
        distance = np.minimum.reduce([distance] + [
            np.roll(distance, (dy, dx), (0, 1)) + np.hypot(dx, dy)
            for dy, dx in ((0,1), (0,-1), (1,0), (-1,0), (1,1), (-1,1), (1,-1), (-1,-1))
        ])
    height = 1 - np.exp(-distance / 4.5)
    encoded = np.uint8(height * 255 + .5)
    sampled = resize_periodic(np.repeat(encoded[:, :, None], 3, axis=2), pixels * 4)[:, :, 0].astype(np.float32) / 255
    gradients = [(np.roll(sampled, 1, axis) - np.roll(sampled, -1, axis)) * (3 * pixels / 176)
                 for axis in (1, 0)]
    normal = np.stack([*gradients, np.ones_like(sampled)], axis=-1)
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    return np.uint8((normal * .5 + .5) * 255 + .5)


for pixels in land_levels:
    file = materials['road']['normal']
    png(file if pixels == 176 else level_name(file, pixels), road_surface_normals(colours['road'], pixels))

far_ground = {'road': road_far(colours['road'])}
colours['grass'], far_ground['grass'] = grass_clusters(colours['grass'])
for key, far in far_ground.items():
    file = materials[key]['albedo']
    materials[key]['farAlbedo'] = png(f'{key}-far.png', far)
    png(file, colours[key])
    for pixels in (44, 88, 252):
        png(level_name(materials[key]['farAlbedo'], pixels), resize_periodic(far, pixels * 4))

# Authored land reads individual tiles rather than the periodic swatch.
materials['forest'] = {**materials['grass'], 'surface': 'forest litter'}
materials['furrows'] = {**materials['dirt'], 'surface': 'tilled soil'}
land_materials = {tile[role] for tile in tiles if tile['kind'] == 'land' and not tile.get('albedo')
                  for role in ('material', 'secondary', 'transitionSoil') if tile.get(role)}
for key in sorted(land_materials):
    source_mask = materials[key].get('tintMask')
    for pixels in (44, 88, 252):
        width = pixels * 4
        if pixels == 252 and key in far_ground:
            colour, _, tint_mask = reference_ground(key, width)
            colour = np.uint8(np.clip(colour, 0, 255))
            if key == 'grass':
                colour, _ = grass_clusters(colour)
                png(level_name(source_mask, pixels), tint_mask * 255 + .5)
        else:
            colour = resize_periodic(colours[key], width)
            if source_mask:
                mask = np.asarray(Image.open(out / source_mask))
                mask = resize_periodic(np.repeat(mask[:, :, None], 3, axis=2), width)[:, :, 0]
                png(level_name(source_mask, pixels), mask)
        png(level_name(materials[key]['albedo'], pixels), colour)

for tile in tiles:
    if tile['kind'] == 'static' and tile['material'] == 'foliage' and 'animationBase' not in tile:
        name = tile['albedo']
        tile['farAlbedo'] = png(name.replace('-albedo.png', '-far.png'), foliage_far(name))

for tile in tiles:
    for role in ('transition', 'slopeTransition'):
        if role in tile:
            with Image.open(out / tile[role]) as source_mask:
                for pixels in (44, 88, 252):
                    # Coverage is linear. BOX integrates coverage when reducing.
                    sampler = Image.Resampling.BOX if pixels < 176 else Image.Resampling.BILINEAR
                    mask = np.array(source_mask.resize((pixels, pixels), sampler))
                    if tile.get('transitionSoil'):
                        mask[:, :, 1][(mask[:, :, 0] == 0) | (mask[:, :, 0] == 255)] = 0
                    png(level_name(tile[role], pixels), mask)

bake_grass_borders(tiles)
manifest=dict(version=1,map=0,bounds=region,period=4,groundVariant='neutral',landLevels=land_levels,
              coordinates=dict(world='+X east, +Y south, +Z up; UV +U east and +V south on land',
                               normal='linear RGB, signed tangent XYZ; V follows texture V',
                               faces='R values 0,85,170; 0 outside, 85 first normal, 170 second normal',
                               transition='linear R: secondary coverage; G: exposed soil after the R blend',
                               grassBlendAt='map instance; corner bits 1,2,4,8 in UV order 00,10,01,11; mask R is turf coverage; dirt uses grass-bank-edge masks'),
              materials=materials,tiles=tiles,emitters=emitters)
(out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
for item in inventory:
    if item['kind']!='land': continue
    for i in item['instances']:
        x,y=i['x'],i['y']
        corners=[lands.get((x+dx,y+dy)) for dx,dy in ((0,0),(1,0),(0,1),(1,1))]
        if all(corners):
            i['cornerZ']=[c[1] for c in corners]
        i['neighbors']={k:lands.get((x+dx,y+dy)) for k,dx,dy in
                        (('east',1,0),('south',0,1),('west',-1,0),('north',0,-1))}
(args.evidence/'map-inventory.json').write_text(json.dumps(inventory,indent=2)+'\n')

transitions=[t for t in tiles if 'transition' in t]
sheet=Image.new('RGB',(6*192,((len(transitions)+5)//6)*211),'#202630')
draw=ImageDraw.Draw(sheet)
for idx,t in enumerate(transitions):
    x,y=(idx%6)*192,(idx//6)*211
    draw.text((x+9,y+4),f"{t['graphic']:04X} {t['edge']}",fill='white')
    im=Image.open(out/t['transition']).convert('RGB')
    u,v=uv_grid(176,True)
    b=np.asarray(im)[:,:,0:1]/255
    soil=np.asarray(im)[:,:,1:2]/255
    a=colours[t['material']][np.int32(np.rint(v*176))%size,np.int32(np.rint(u*176))%size]
    c=colours[t['secondary']][np.int32(np.rint(v*176))%size,np.int32(np.rint(u*176))%size]
    mix=(a*(1-b)+c*b)
    if t.get('transitionSoil'):
        mix=mix*(1-soil)+colours[t['transitionSoil']][np.int32(np.rint(v*176))%size,np.int32(np.rint(u*176))%size]*soil
    tile=Image.fromarray(np.uint8(mix)).convert('RGBA')
    tile.putalpha(Image.fromarray(np.uint8((abs(u-.5)<=.5)*(abs(v-.5)<=.5)*255)))
    sheet.paste(tile,(x+8,y+23),tile)
sheet.save(args.evidence/'transition-sheet.png')
print(f'{len(tiles)} tile entries, {len(transitions)} transitions, {len(emitters)} emitters')

# Reconstruct a real map neighbourhood using the same projected phase and
# masks as the runtime. The smaller low-res panel uses original catalog art.
index={t['graphic']:t for t in tiles if t['kind']=='land'}
entries={int(a['graphic_hex'],16):a for a in source if a['kind']=='land' and a.get('png')}
preview=Image.new('RGB',(1200,592),'#202630')
labels=ImageDraw.Draw(preview)
for side,label in enumerate(('Original map tiles', 'Skara HD map tiles')):
    labels.text((16+600*side,12),label,fill='white')
    for total in range(13):
        for x in range(7):
            y=total-x
            if not 0<=y<7: continue
            tx,ty=6922+x,221+y
            g,z=lands[(tx,ty)]
            item=entries[g]
            tile=index.get(g)
            raw=Image.open(args.catalog/item['png']).convert('RGBA')
            if side and tile and tile.get('albedo'):
                image = Image.open(out / tile['albedo']).resize((76,76), Image.Resampling.LANCZOS)
            elif side and tile is not None:
                u,v=uv_grid(176,True)
                s=np.int32(np.rint(u*176)+tx%4*176)%size
                t=np.int32(np.rint(v*176)+ty%4*176)%size
                base=colours[tile['material']][t,s]
                if 'secondary' in tile:
                    blend=np.asarray(Image.open(out/tile['transition']))/255
                    rock,soil=blend[:,:,0:1],blend[:,:,1:2]
                    base=base*(1-rock)+colours[tile['secondary']][t,s]*rock
                    if tile.get('transitionSoil'):
                        base=base*(1-soil)+colours[tile['transitionSoil']][t,s]*soil
                    base=np.uint8(base)
                image=Image.fromarray(base).convert('RGBA')
                image.putalpha(Image.fromarray(np.uint8((u>=0)*(u<1)*(v>=0)*(v<1)*255)))
                image=image.resize((76,76),Image.Resampling.LANCZOS)
            else:
                image=raw.resize((76,76),Image.Resampling.LANCZOS)
            pos=(side*600+258+(x-y)*38,36+total*38-z*7)
            preview.paste(image,pos,image)
preview.save(args.evidence/'map-neighbours.png')

def validate_file(filename, dimensions, mode=None):
    with Image.open(out/filename) as image:
        assert image.size == dimensions, filename
        if mode: assert image.mode == mode, filename
        return np.asarray(image).copy()

for material in materials.values():
    for role in ('albedo','normal','roughness','occlusion'):
        validate_file(material[role],(size,size),'RGB' if role in ('albedo','normal') else 'L')
    if 'tintMask' in material:
        mask = validate_file(material['tintMask'], (size, size), 'L')
        assert mask.min() == 0 and mask.max() == 255
for tile in tiles:
    if tile['kind'] == 'land' and tile.get('albedo'):
        for form, far in (('albedo', 'farAlbedo'), ('slopeAlbedo', 'farSlopeAlbedo')):
            if form not in tile:
                continue
            for pixels in land_levels:
                files = [tile[role] if pixels == 176 else level_name(tile[role], pixels) for role in (form, far)]
                near_rgba, far_rgba = [validate_file(f, (pixels, pixels), 'RGBA') for f in files]
                assert np.array_equal(near_rgba[:, :, 3], far_rgba[:, :, 3]), tile
    if 'transition' in tile:
        for role in ('transition','slopeTransition'):
            if role in tile:
                channels=validate_file(tile[role],(176,176),'RGB')
                mask,soil=channels[:,:,0],channels[:,:,1]
                assert mask.min()<32 and mask.max()>223, tile
                assert not np.any(soil[(mask==0)|(mask==255)]>1), tile
                assert (soil.max()>0)==bool(tile.get('transitionSoil')), tile
    if tile['kind']=='static':
        dimensions=(tile['width']*4,tile['height']*4)
        for role in ('albedo','faces','normal','roughness','occlusion'):
            validate_file(tile[role],dimensions,'RGBA' if role=='albedo' else 'RGB' if role=='normal' else 'L')
        if 'farAlbedo' in tile:
            near = validate_file(tile['albedo'], dimensions, 'RGBA')
            far = validate_file(tile['farAlbedo'], dimensions, 'RGBA')
            assert np.array_equal(near[:, :, 3], far[:, :, 3]), tile
        unique=np.unique(validate_file(tile['faces'],dimensions))
        assert all(value%85==0 and value//85<=len(tile['faceNormals']) for value in unique), tile
        for normal in tile['faceNormals']:
            assert abs(sum(n*n for n in normal)-1)<.02, tile
with (args.evidence/'detail-audit.json').open('w') as output:
    json.dump([{'kind': kind, 'graphic': graphic, 'recipe': recipe, **stats}
               for (kind, graphic, recipe), stats in sorted(detail_audit.items())], output, indent=2)
print('PNG dimensions, channel modes, transition ranges and face keys validated')
