"""Bind item-by-item visual notes to the exact reviewed ImageGen cell."""
from argparse import ArgumentParser
from collections import Counter
from batch_prepare import OUT, read, write

# Notes were made with the source, native mother, 4× candidate and game-size views.
# Asterisk marks a physical component mismatch. Number fields are supplied from the actual cell.
FIRST = {
"036B":"竖直木杆与捆绳清楚，较原图粗。",
"036C":"斜张布面、右杆与落角俱在，布宽偏大。",
"036D":"斜张布面和左杆俱在，布宽偏大。",
"036E":"灰帆和右杆可辨，布帘较原图宽，垂落有效高度不足。",
"036F":"左杆和镜像帘都在，挂边变宽且新增针隙。",
"0370":"单片向右升帘和挂边俱在，原图无杆，宽度偏大。",
"0371":"单片向右落帘方向正确，边缘新增毛裂且宽度偏大。",
"0372":"*原图实心灰织补丁，母图误变成中间贯通的环。",
"0373":"*斜长补丁的中间灰布面积被过量挖空，缝线占比过大。",
"0374":"*原图灰补片填满中心，母图中间明显贯通。",
"0375":"*偏转的补片外缝脚可辨，中央布面被误挖空。",
"0376":"*短椭圆灰补片被画成大空环，丢失主体灰布。",
"0377":"*针脚方向有变化，中央实心织物缺失。",
"0378":"斜金属梁与三片下垂三角都在，三角间真空保留；表面细刻纹属原创。",
"0379":"镜像斜梁和三片下垂三角都在，无填死空隙；铆钉为绘制细节。",
"037A":"向右下单根扁金属条，完整且无假孔。",
"037B":"向右上单根短金属条，清楚的斜边和窄厚度，无开口。",
"037C":"向右下较长单条金属顶边，主轮廓吻合。",
"037D":"向右上较长单条金属梁，保留相反斜向和实心面。",
"037E":"*原图上下两道接缝和纯金属实心平板，母图新增纵向凹门饰。",
"037F":"V形双实心灰泥墙、顶帽、脚线和两根斜撑齐全；墙上附轻微植被。",
"0380":"*木撑朝向和原件相反；墙面与金属无误，实心无孔。",
"0381":"*镜向单墙虽保留斜盖，承力木撑斜向错误。",
"0382":"单根竖直方木柱，方帽与底端榫保留，无洞。",
"0383":"*V角被画成多余挂环和金属扣，木撑结构未忠实复核。",
"0384":"*右下降单墙的原始斜撑近直立，母图木撑偏向另一斜线。",
"0385":"右升的木骨单墙保留实心灰泥与斜撑，母图木撑略直。",
"0386":"木撑、实心灰泥和两道端梁都在；表面加藤但未改承力。",
"0387":"镜向木撑和两端木封俱在；小铆点是绘制细节。",
"0388":"右落的单面墙保留斜撑和实心浅灰泥。",
"0389":"*单面墙方向对，但母图以植被代替可见木撑。",
"038A":"V形实心灰泥及转角立柱完整，母图没有开窗；拼装另审。",
"038B":"平面实心浅灰泥、木帽和木边俱全，比例横向偏宽。",
"038C":"镜向平面实心灰泥、木帽和木边俱全，母图宽超门槛。",
"038D":"V形素面转角完整，木帽/木底与实心灰泥连贯。",
"038E":"右下降单面实体灰泥保留横向木帽和底边。",
"038F":"上升朝向及素面灰泥正确，母图较宽且缩小后可见高度不足。",
"0390":"向右降的实心灰泥、木框、木檐齐全。",
"0391":"上升斜向与无洞墙材正确，母图显著偏宽。",
"0392":"双面V角、陈旧浅灰泥与上下木边未改，无门窗。",
"0393":"单面下降墙、木帽与实心浅灰泥，表面保留可见磨痕。",
"0394":"单面上升墙的木封、灰泥和开口均正确，无门窗。",
"0395":"保留右降墙、木边实心灰泥；绿意属表面，略强于原图。",
"0396":"保留右升墙与实心色块，藤点是表面差异，无假孔。",
"0397":"V形双木帽合拢到窄柱，柱子下部完整，无附加墙。",
"0398":"向右升木帽背接窄柱，外部负空间保留；绘制花纹可见。",
"0399":"短向右降撑拱的下方留空，无长柱填入；保留曲形边。",
"039A":"向右降木帽后接窄柱，另一侧空间仍开放。",
"039B":"短向右升撑拱，下方仍真实留空，花纹比原图显著。",
"039C":"V形木檐短接头，双面坡向及整体木质正确，表面新浮雕明显。",
"039D":"单根右降短木帽具木纹和端面，雕刻母版需与素版对比。",
"039E":"镜向短木檐端头与实心截面，新增木纹刻饰。",
"039F":"单独小木端帽，菱形顶面、棕木侧面和实心都保留。",
"03A0":"双木檐下的长中央立柱保持，原图周边负空间保留。",
"03A1":"向一对角的玻璃终端和金属机箱齐全，无开口；微小亮点可辨。",
"03A2":"镜向玻璃终端与金属机箱完整，黑面绿信号符合功能。",
"03A3":"实心铁质菱形地板，没有贯通孔；新增表面罗盘刻纹。",
"03A4":"金属方格和贯通空格可辨，不透明边框完整；实际孔数一致。",
"03A5":"裸柱、顶端木年轮与实心圆柱完整，无绳无水。",
"03A6":"*主体斜麻绳方向正确，新增红挂饰属于额外部件。",
"03A7":"*斜升麻绳带额外绿叶，原图没有挂物。",
"03A8":"*右落麻绳带额外坠子，不符合素绳原图。",
"03A9":"*右升麻绳末端新增布穗，影响暗部和轮廓。",
"03AA":"环绕橡木桩的整圈双绳和端面清楚，无松尾和开孔。",
"03AB":"橡木圆桩、斜向绕绳及下方绳尾位置保留。",
"03AC":"逆斜向绕绳、木桩和顶面完整；原图细小透隙候选合并。",
"03AD":"两侧绳尾与抱箍、木桩分明；原图单像素透隙未逐点重画。",
"03AE":"裸柱无绳，端面明显、底部淡蓝水花可辨，细泡重绘。",
"03AF":"直立橡木桩和更宽微蓝水花都在，实际高度候选偏低。",
"03B0":"最宽水花和无绳圆桩俱在，但母图过宽。",
"03B1":"向右升实心金属门、圆形面饰和纵向分板俱在；无新洞。",
"03B2":"向右降实心金属门保留圆面饰与纵纹，无新洞。",
"03B3":"*V形木板栅栏加高竖柱、标记和绕绳，比例也过宽。",
"03B4":"*直段木栏新增绳框和显著白螺纹，且过宽缩短。",
"03B5":"*镜向木栏新增围绳和彩色标记，宽偏差大。",
"03B6":"孤立细木竖柱方向正确；母图帽头和木色变化显著。",
"03B7":"原图斜堆石与松散小块仍在；表面有轻微雕线。",
"03B8":"V形低石块堆，两端石和中心块清楚，未改变材料。",
"03B9":"原图右上的大石及下方斜堆保留；部分饰面画纹新增。",
"03BA":"镜向斜堆有正确大石和中心小块，细雕线保留为造型表面差异。",
"03BB":"低块石碎片与右侧小石仍在，颜色为浅赭石。",
"03BC":"独立厚角石保留单块和主要斜面，无孔。",
"03BD":"狭窄碎石短段，上肩凸块和前方小块俱在；宽偏差稍超。",
"03BE":"*保留V角低石墙，但增加铁环和成片藤蔓。",
"03BF":"*部分倒塌墙被改为高立中柱和矩整墙，原地形断面不同。",
"03C0":"*下降低石墙增加异材木条，横宽超标。",
"03C1":"*向右升的实心低墙新增假拱窗。",
"03C2":"单根窄矮端柱，斜厚度保留，石块材料正确，无洞。",
"03C3":"不规则断墙和实心石块可辨，但中设徽纹且母图过宽。",
"03C4":"*断口墙增加连续拱形横饰和额外装饰物。",
"03C5":"向下断墙保留真实凹边和块石，无穿窗；母图比原形过宽。",
"03C6":"向上断墙保留斜向，但承力墙体和宽度相较原图偏厚。",
"03C7":"*实心V角被增加铁环藤蔓与两道凹拱饰。",
"03C8":"*实心 tall 石墙新增拱窗及实心内孔不符。",
"03C9":"*实心镜向石墙增加旗帜和铁环，石墙轮廓偏宽。",
"03CA":"窄高端柱无开口，金棕砌石和石柱侧厚可辨。",
"03CB":"*素V形灰浆墙增加金属环和覆盖藤。",
"03CC":"*实心灰浆镶石墙被增加拱窗和真实孔隙。",
"03CD":"*素面上升石墙增加藤叶和提灯部件。",
"03CE":"*素灰浆细柱增加冠帽、凸雕与三层砖饰。",
}

# Reviewed alternate notes live next to the candidate so an exact selected cell can be audited.
ALT = OUT / "review" / "alternate-visual-notes.json"


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--show",action="store_true")
    args=parser.parse_args()
    entries=read(OUT/"manifest.json")["items"]
    alternates=read(ALT) if ALT.exists() else {}
    result={}
    for g,e in entries.items():
        if "measurements" not in e:
            continue
        key=e["masterSheet"].split("/")[-1]
        initial=f"{e['board']}-master.png"
        if key==initial:
            comment=FIRST[g]
        else:
            comment=alternates.get(key,{}).get(g)
            if comment is None:
                continue
        meter=e["measurements"]
        structural=comment.startswith("*")
        ratio=meter["aspectDeviation"]
        border = meter["paintedRgbCount"]
        dimensions=2 if ratio<=.18 else 1 if ratio<=.35 else 0
        blocked=structural or ratio>.18
        scores={
           "identity":1 if structural else 2,
           "viewAndProportion":dimensions,
           "componentsAndOpenings":0 if structural else 2,
           "paintedMaterial":2 if border>=2000 else 1,
           "board":2,
        }
        result[g]={"masterSha256":e["masterSha256"],"cellRect":meter["cellRect"],"scores":scores,
                   "componentOpeningMaterialObservation":comment.lstrip("*"),
                   "blocking":blocked,"geometryEligible":not blocked,
                   "blockingReasons":(["component-or-opening-mismatch"] if structural else [])+
                                    (["master-aspect-disagreement-over-18-percent"] if ratio>.18 else []),
                   "comparison":f"review/{e['board']}-compare.png"}
    write(OUT/"review"/"scores.json",result)
    print("Manually reviewed exact active cells",len(result))
    print(Counter("needs rework" if x["blocking"] else "visual pass" for x in result.values()))
    if args.show:
        print("Pending corrections:"," ".join(g for g,e in result.items() if e["blocking"]))

if __name__=="__main__":
    main()
