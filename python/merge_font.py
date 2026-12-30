from fontTools.fontBuilder import FontBuilder
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.subset import Options, Subsetter
from fontTools.ttLib import TTCollection, TTFont
from fontTools.ttLib.tables._g_a_s_p import table__g_a_s_p
from fontTools.varLib import instancer

# ==========================================
# 사용자 설정 상수 (이 부분만 수정해서 사용)
# ==========================================
FONT_FAMILY_NAME = "!UCPN_CJK"

WEIGHT_CONFIGS = [
    {
        "style": "Regular",
        "weight_class": 400,
        "is_bold": False,
        "ubuntu": r"C:\Users\bluedahlia\OneDrive\Fonts\UbuntuSans-1.006\static\UbuntuSans-Regular.ttf",
        "cm": r"C:\Users\bluedahlia\OneDrive\Fonts\circle-mplus-1c-20200415\circle-mplus-1c-regular.ttf",
        "ibm": r"C:\Users\bluedahlia\OneDrive\Fonts\ibm-plex-sans-kr\IBMPlexSansKR-Regular.ttf",
        "noto_ttc": r"C:\Users\bluedahlia\OneDrive\Fonts\NotoCJK-TTC\NotoSansCJK-Regular.ttc",
        "noto_ps": "NotoSansCJKjp-Regular",
    },
    {
        "style": "Medium",
        "weight_class": 500,
        "is_bold": False,
        "ubuntu": r"C:\Users\bluedahlia\OneDrive\Fonts\UbuntuSans-1.006\static\UbuntuSans-Medium.ttf",
        "cm": r"C:\Users\bluedahlia\OneDrive\Fonts\circle-mplus-1c-20200415\circle-mplus-1c-Medium.ttf",
        "ibm": r"C:\Users\bluedahlia\OneDrive\Fonts\ibm-plex-sans-kr\IBMPlexSansKR-Medium.ttf",
        "noto_ttc": r"C:\Users\bluedahlia\OneDrive\Fonts\NotoCJK-TTC\NotoSansCJK-Medium.ttc",
        "noto_ps": "NotoSansCJKjp-Medium",
    },
    {
        "style": "Bold",
        "weight_class": 700,
        "is_bold": True,
        "ubuntu": r"C:\Users\bluedahlia\OneDrive\Fonts\UbuntuSans-1.006\static\UbuntuSans-Bold.ttf",
        "cm": r"C:\Users\bluedahlia\OneDrive\Fonts\circle-mplus-1c-20200415\circle-mplus-1c-bold.ttf",
        "ibm": r"C:\Users\bluedahlia\OneDrive\Fonts\ibm-plex-sans-kr\IBMPlexSansKR-Bold.ttf",
        "noto_ttc": r"C:\Users\bluedahlia\OneDrive\Fonts\NotoCJK-TTC\NotoSansCJK-Bold.ttc",
        "noto_ps": "NotoSansCJKjp-Bold",
    },
]

SPACE_CHARS = {
    0x0009, 0x000A, 0x000D, 0x0020, 0x00A0, 0x1680,
    *range(0x2000, 0x200F), 0x2028, 0x2029, 0x202F, 0x205F, 0x3000, 0xFEFF
}

ASCII_DIGITS_AND_SYMBOLS = (
    set(range(0x0021, 0x0041)) |
    set(range(0x005B, 0x0061)) |
    set(range(0x007B, 0x007F)) |
    {0x2010, 0x2011, 0x2013, 0x2014, 0x2212}
)

def clean_unused_glyphs(font, target_unicodes=None):
    if target_unicodes is None:
        target_unicodes = list(font.getBestCmap().keys())
    opts = Options()
    opts.layout_features = []
    opts.notdef_outline = True
    sub = Subsetter(options=opts)
    sub.populate(unicodes=target_unicodes)
    sub.subset(font)
    return font

def extract_glyph_data(font, target_upm=1000, is_otf=False, y_offset=0):
    current_upm = font["head"].unitsPerEm
    scale = target_upm / current_upm
    glyph_set = font.getGlyphSet()
    hmtx_metrics = font["hmtx"].metrics
    cmap = font.getBestCmap()

    glyphs = {}
    metrics = {}

    for gname in font.getGlyphOrder():
        rec_pen = DecomposingRecordingPen(glyph_set)
        glyph_set[gname].draw(rec_pen)

        pen = TTGlyphPen(None)
        draw_pen = Cu2QuPen(pen, max_err=1.0, reverse_direction=True) if is_otf else pen

        if scale != 1.0 or y_offset != 0:
            t_pen = TransformPen(draw_pen, (scale, 0, 0, scale, 0, y_offset))
            rec_pen.replay(t_pen)
        else:
            rec_pen.replay(draw_pen)

        glyphs[gname] = pen.glyph()
        w, lsb = hmtx_metrics[gname]
        metrics[gname] = (round(w * scale), round(lsb * scale))

    return glyphs, metrics, cmap

def build_single_weight(cfg):
    style_name = cfg["style"]
    weight_class = cfg["weight_class"]
    is_bold = cfg["is_bold"]
    print("\n==========================================")
    print(f"[{FONT_FAMILY_NAME} - {style_name} (Weight {weight_class})] 빌드 시작...")
    print("==========================================")

    # 1. 원본 폰트 로드
    f1_raw = TTFont(cfg["ubuntu"])
    if "fvar" in f1_raw:
        f1_raw = instancer.instantiateVariableFont(f1_raw, {"wght": weight_class, "wdth": 100}, inplace=True)

    f2_raw = TTFont(cfg["cm"])
    f3_raw = TTFont(cfg["ibm"])

    ttc_noto = TTCollection(cfg["noto_ttc"])
    f4_raw = next(
        (f for f in ttc_noto.fonts if cfg["noto_ps"] in (f["name"].getDebugName(6) or "")),
        None,
    )
    if f4_raw is None:
        raise ValueError(f"{cfg['noto_ttc']}에서 {cfg['noto_ps']}를 찾지 못했습니다.")

    # 2. 비사용 슬롯 정리
    u1 = set(f1_raw.getBestCmap().keys()) - ASCII_DIGITS_AND_SYMBOLS
    u2 = set(f2_raw.getBestCmap().keys()) - u1
    u3 = set(f3_raw.getBestCmap().keys()) - u1 - u2
    u4 = set(f4_raw.getBestCmap().keys())

    f1_clean = clean_unused_glyphs(f1_raw, list(u1))
    f2_clean = clean_unused_glyphs(f2_raw, list(u2))
    f3_clean = clean_unused_glyphs(f3_raw, list(u3))
    f4_clean = clean_unused_glyphs(f4_raw, list(u4))

    # 3. 데이터 추출
    base_glyphs, base_metrics, base_cmap = extract_glyph_data(f4_clean, 1000, is_otf=True)
    g3, m3, c3 = extract_glyph_data(f3_clean, 1060, is_otf=False, y_offset=25)
    g2, m2, c2 = extract_glyph_data(f2_clean, 1000, is_otf=False)
    g1, m1, c1 = extract_glyph_data(f1_clean, 1000, is_otf=False)

    glyph_order = list(f4_clean.getGlyphOrder())
    final_cmap = dict(base_cmap)

    def merge_layer(src_glyphs, src_metrics, src_cmap, prefix):
        copied_map = {}
        replaced = 0
        added = 0

        for code, src_gname in src_cmap.items():
            glyph_obj = src_glyphs[src_gname]
            if glyph_obj.numberOfContours == 0 and code not in SPACE_CHARS:
                continue

            if src_gname not in copied_map:
                if code in final_cmap and final_cmap[code] != ".notdef":
                    target_gname = final_cmap[code]
                    base_glyphs[target_gname] = glyph_obj
                    base_metrics[target_gname] = src_metrics[src_gname]
                    copied_map[src_gname] = target_gname
                    replaced += 1
                else:
                    new_gname = f"{prefix}_{src_gname}"
                    base_glyphs[new_gname] = glyph_obj
                    base_metrics[new_gname] = src_metrics[src_gname]
                    glyph_order.append(new_gname)
                    copied_map[src_gname] = new_gname
                    added += 1

            final_cmap[code] = copied_map[src_gname]
        print(f" -> {prefix}: 덮어쓰기 {replaced}개 / 신규 {added}개")

    merge_layer(g3, m3, c3, "ibm")
    merge_layer(g2, m2, c2, "cm")
    merge_layer(g1, m1, c1, "ubuntu")

    # 4. FontBuilder로 TTF 빌드
    fb = FontBuilder(1000, isTTF=True)
    fb.setupGlyphOrder(glyph_order)
    fb.setupCharacterMap(final_cmap)
    fb.setupGlyf(base_glyphs)
    fb.setupHorizontalMetrics(base_metrics)

    hhea_src = f4_clean["hhea"]
    os2_src = f4_clean["OS/2"]
    fb.setupHorizontalHeader(ascent=hhea_src.ascent, descent=hhea_src.descent)

    ps_name = f"{FONT_FAMILY_NAME}-{style_name}".replace(" ", "")
    full_name = f"{FONT_FAMILY_NAME} {style_name}"

    fb.setupNameTable(
        {
            "familyName": FONT_FAMILY_NAME,
            "styleName": style_name,
            "uniqueFontIdentifier": f"1.000;CUST;{ps_name}",
            "fullName": full_name,
            "psName": ps_name,
        }
    )

    fs_selection = 0x20 if is_bold else 0x40
    mac_style = 0x01 if is_bold else 0x00

    fb.setupOS2(
        sTypoAscender=os2_src.sTypoAscender,
        sTypoDescender=os2_src.sTypoDescender,
        sTypoLineGap=os2_src.sTypoLineGap,
        usWinAscent=os2_src.usWinAscent,
        usWinDescent=os2_src.usWinDescent,
        usWeightClass=weight_class,
        fsSelection=fs_selection,
        ulCodePageRange1=os2_src.ulCodePageRange1 | (1 << 17) | (1 << 18) | (1 << 19) | (1 << 20),
        ulUnicodeRange1=os2_src.ulUnicodeRange1 | (1 << 28),
        ulUnicodeRange2=os2_src.ulUnicodeRange2 | (1 << 20) | (1 << 24) | (1 << 27),
    )

    fb.font["head"].macStyle = mac_style
    fb.setupPost(formatType=3.0)

    gasp = table__g_a_s_p()
    gasp.version = 1
    gasp.gaspRange = {0xFFFF: 0x000A}
    fb.font["gasp"] = gasp

    output_filename = f"{FONT_FAMILY_NAME}-{style_name}.ttf"
    fb.save(output_filename)
    print(f"완료! '{output_filename}' (총 {len(glyph_order)}개 글리프)")

if __name__ == "__main__":
    for config in WEIGHT_CONFIGS:
        build_single_weight(config)
    print(f"\n모든 굵기({FONT_FAMILY_NAME}: Regular, Medium, Bold) 생성이 완료되었습니다!")
