"""Translate the original concept board into dimensioned object-space studies."""
from pathlib import Path
import hashlib,json

P=Path(__file__).resolve().parents[3]/'art/item/1f1c-1f4d-orthographic-v5'
drawings={
'卷轴':{
 'front':'M-43 9v-15h86v15h-86 M-49 3h98 M-43 -12h86',
 'side':'M-30 7Q-44 7 -44 -8Q-44 -23 -29 -23Q-14 -23 -14 -8Q-14 7 -29 7H29Q44 7 44 -8Q44 -23 29 -23Q14 -23 14 -8Q14 7 29 7 M-34 -8h10 M24 -8h10',
 'top':'M-43 -29H43V29H-43Z M-43 -15H43 M-43 15H43 M-52 -22h104 M-52 22h104 M-6 -30v59 M6 -30v59',
 'bottom':'M-43 -29H43V29H-43Z M-43 -18H43 M-43 18H43 M-52 -22h104 M-52 22h104',
 'notes':'纸张贯通双卷。每卷一根内穿木轴，木端肩高于纸端，轴颈收细。'},
'长骨与散骨':{
 'front':'M-44 -10Q-50 1 -43 9L-28 8Q-6 3 14 7L34 12Q49 14 49 4Q46 -6 39 -12L26 -7Q11 -6 0 -9L-30 -11Q-43 -16 -44 -10Z M-32 -5Q-6 -1 24 0',
 'side':'M-22 -8Q-22 -16 -10 -16Q0 -14 4 -10Q15 -15 22 -8L24 4Q20 16 9 13L3 8Q-9 17 -18 10Z',
 'top':'M-45 -8L-31 -10Q-6 -2 24 -7L42 -12Q51 0 40 11L24 8Q-4 4 -33 12L-43 8Z',
 'bottom':'M-43 -8Q-37 -15 -28 -10L27 -8L42 -10L49 0L42 9L27 8L-28 10L-43 7Z',
 'notes':'近端骨头、细颈、弯曲骨干和远端双髁。碎片断面见松质骨。'},
'悬挂骨架':{
 'front':'M0 -41v13 M-8 -20q8 -22 17 -3l-3 13h-12z M0 -10v28 M-16 -8l-7 -17 7 -11 M16 -8l6 26 M-14 -5q16 23 29 0 M-14 1q16 21 28 0 M-12 7q13 19 24 0 M-10 16l-6 18 -5 8 M10 16l13 11 -14 15',
 'side':'M1 -42V-27 M-10 -22Q-8 -36 6 -27L14 -18L3 -10Z M0 -10L-4 19 M-4 -9Q21 -9 14 7Q9 19 -4 12 M-4 17L10 25 -2 43 M-4 17L-8 42',
 'top':'M-7 -23q9 -9 17 0v12l-7 13 -11 -9z M-19 2Q0 -14 18 2L17 18Q0 31 -17 18Z M3 3v20',
 'bottom':'M-14 -15Q0 -28 13 -15L17 10Q0 23 -17 10Z M-9 6L-17 25 M9 6l14 18',
 'notes':'链钩和绳套承托抬高的手臂，胸腔、骨盆、双小腿和脚骨分件。'},
'铺盖':{
 'front':'M-47 6V0q16 -5 33 -2q15 -5 30 0q17 -3 31 2v6Z M-45 2h90',
 'side':'M-44 7V2Q-34 -8 -27 0T-8 0T14 0T36 0L44 1V7Z',
 'top':'M-48 -32H48V32H-48Z M-43 -27H43V27H-43Z M0 -27V27 M-44 -11H44 M-44 11H44',
 'bottom':'M-48 -32H48V32H-48Z M-44 -27H44V27H-44Z M0 -27V27',
 'notes':'有厚度的填充布、压线、包边、皱褶和织纹。地图拼接面仍共用尺寸。'},
'手写招牌':{
 'front':'M-48 -24H48V24H-48Z M-48 -7H48 M-48 10H48 M-28 2V-12H-18L-15 -9 -18 -5 -15 -1 -18 2Z M-8 -12H2V2H-8Z M8 -12l3 14 4 -7 4 7 3 -14 M29 -12l4 8 4 -8 M33 -4v6',
 'side':'M-6 -24H6V24H-6Z M-6 -15h-8v29h8 M6 -14V14',
 'top':'M-48 -6H48V6H-48Z M-28 -6v-6h7v6 M22 -6v-6h7v6',
 'bottom':'M-48 -6H48V6H-48Z',
 'notes':'字直接涂在三块并列木板正面。背面两根木撑。按照概念样件题写 BOWYER。'},
'石座 0x1F2A':{
 'front':'M-29 35H29V26H24V20H19V13H13V7H12V-15H18V-21H20V-29H15V-37H-15V-29H-20V-21H-18V-15H-12V7H-13V13H-19V20H-24V26H-29Z',
 'side':'M-27 35H27V26H23V20H17V13H12V7H10V-15H15V-21H17V-29H13V-37H-13V-29H-17V-21H-15V-15H-10V7H-12V13H-17V20H-23V26H-27Z',
 'top':'M-28 -22H28V22H-28Z M-20 -15H20V15H-20Z M-15 -12H15V12H-15Z',
 'bottom':'M-28 -22H28V22H-28Z M-25 -19H25V19H-25Z',
 'notes':'底座最宽且三层台阶，顶帽窄。中段是有棱面的粗柱，线脚分层。'},
'炭火盆 0x1F2B':{
 'front':'M-43 -11h86l-10 17 -19 11h-28L-33 6Z M-29 10l-6 17 M29 10l6 17 M-30 -11L-22 -20 -14 -13 -9 -23 -3 -12 7 -21 16 -14 24 -18 31 -11',
 'side':'M-38 -11h76L28 6 12 16h-24L-28 6Z M-20 11l-5 18 M20 11l5 18 M-23 -11l8 -10 6 7 8 -7 8 7 6 -6 10 9',
 'top':'M-42 0a42 26 0 1 1 84 0a42 26 0 1 1 -84 0Z M-30 0l8 -8 10 4 8 -9 15 3 2 8 14 -3 4 12 -14 7 -10 -6 -9 7 -12 -7 -12 4z',
 'bottom':'M-41 0a41 25 0 1 1 82 0a41 25 0 1 1 -82 0Z M-34 -16l-3 -8 M34 -16l3 -8 M0 20v8',
 'notes':'黑铁盆内是碎炭、灰白炭壳和缝隙里的红热底层。低焰只在间隙露出。'},
'箭袋 0x1F2C':{
 'front':'M-25 -9Q-28 -3 -25 28L-15 38H17L24 29V-9Z M-25 -7h50 M-16 -6v39 M16 -6v39 M-17 -9v-30 M-10 -9v-37 M-2 -9v-39 M7 -9v-32 M15 -9v-34 M20 -9v-26',
 'side':'M-17 -9H13L17 29 10 38H-12L-18 29Z M-15 -5Q-34 0 -34 20Q-34 36 -15 32 M-10 -9v-33 M0 -9v-41 M8 -9v-34',
 'top':'M-25 0a25 13 0 1 1 50 0a25 13 0 1 1 -50 0Z M-18 -5L-10 4 -3 -5 4 5 11 -5 18 2 M-20 10v9 M20 10v9',
 'bottom':'M-25 0a25 13 0 1 1 50 0a25 13 0 1 1 -50 0Z M-20 10v9 M20 10v9',
 'notes':'椭圆袋口、皮革卷边、闭合底、背带与箭杆。箭羽露在袋口，箭头收在里面。'},
}
p=P/'concept-board.png'
assert p.is_file()
doc=json.loads((P/'design-input.json').read_text())
name={'scroll':'卷轴','bedroll':'铺盖','sign':'手写招牌','pedestal':'石座 0x1F2A','brazier':'炭火盆 0x1F2B','tools':'箭袋 0x1F2C'}
for g,item in doc['items'].items():
 label=('悬挂骨架' if item['spriteHeightPx']>50 and 'skeleton' in item['profile'] else '长骨与散骨') if item['form']=='bonework' else name[item['form']]
 item['v4Plan']={'family':label,'construction':drawings[label]['notes'],'concept':'concept-board.png','study':'form-studies.svg'}
(P/'design.json').write_text(json.dumps(doc,ensure_ascii=False,indent=2)+'\n')
(P/'concept-provenance.json').write_text(json.dumps({'concept':'concept-board.png','sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'families':list(drawings),'order':['concept','orthographic study','Three.js geometry']},ensure_ascii=False,indent=2)+'\n')
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="1190" viewBox="0 0 1000 1190">','<rect width="100%" height="100%" fill="#23302b"/><g font-family="sans-serif" fill="#f0e7d7">','<text x="27" y="34" font-size="24">V4 概念板转译 · 四视图结构稿</text>']
for i,direction in enumerate(('正视','侧视','顶视','底视')):
    svg.append(f'<text x="{275+i*162}" y="70" font-size="18">{direction}</text>')
for r,(label,marks) in enumerate(drawings.items()):
    y=103+r*136
    svg.append(f'<rect x="24" y="{y-14}" width="940" height="119" rx="3" fill="#1b2830"/>')
    svg.append(f'<text x="40" y="{y+12}" font-size="18">{label}</text>')
    svg.append(f'<text x="40" y="{y+90}" font-size="15">{marks["notes"]}</text>')
    for i,key in enumerate(('front','side','top','bottom')):
        x=294+i*162
        svg.append(f'<g transform="translate({x},{y+28})"><path d="M-54 38h108 M0 -50v88" fill="none" stroke="#455b58"/><path d="{marks[key]}" fill="none" stroke="#e5bf94" stroke-width="1.8" stroke-linejoin="round"/></g>')
svg+=['</g></svg>']
(P/'form-studies.svg').write_text('\n'.join(svg)+'\n')
