"""株主報告資料 2026年11月 — Domuz デザインシステム「発表スライド」型で .pptx を生成する。

    python3 build_deck.py out/shareholder_2026_11.pptx
    bash <skill>/scripts/render.sh out/shareholder_2026_11.pptx "株主報告資料 2026年11月" "2026.12.15 株式会社Domuz"

10月資料（Google スライド）と同じページ構成で、数字は試算表・管理画面から更新。
座組図（ギフト倉庫×消化仕入れ）を2ページ追加。
"""
import glob
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = sorted(glob.glob(os.path.expanduser("~/.claude/skills/synced/*/domuz-deck/scripts"))
               + glob.glob(os.path.expanduser("~/.claude/plugins/synced/*/domuz-deck/skills/domuz-deck/scripts")))
sys.path.insert(0, os.environ.get("DECK_LIB", SKILL[-1] if SKILL else HERE))
sys.path.insert(0, HERE)
from deck_lib import *  # noqa: E402,F401
from deck_lib import _set_font, _drop_style  # noqa: E402
from pptx.enum.dml import MSO_PATTERN  # noqa: E402
from data_nov import *  # noqa: E402,F401

use_theme("domuz")
out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "out", "shareholder_2026_11.pptx")


# ---------------------------------------------------------------- 補助部品
def confidential(s):
    """右上の Confidential 印（10月資料と同じ）。"""
    rect(s, 962, 16, 130, 34, None, line=STRONG, weight=1.5)
    text(s, 962, 16, 130, 34, "Confidential", size=15, color=STRONG, bold=True, en=True,
         align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, spacing=1.0)


def page(title, sub=None, accent=None):
    s = content_slide(title, sub, accent=accent)
    confidential(s)
    return s


def arrow(s, x1, y1, x2, y2, color=MOSS, weight=1.25, dash=False):
    """矢印つきの直線（終点に三角）。"""
    ln = s.shapes.add_connector(1, px(x1), px(y1), px(x2), px(y2))
    ln.line.color.rgb = color
    ln.line.width = Emu(int(weight * 12700))
    if dash:
        ln.line.dash_style = 4
    _drop_style(ln)
    a_ln = ln.line._get_or_add_ln()
    tail = a_ln.makeelement(qn("a:tailEnd"), {"type": "triangle", "w": "med", "len": "med"})
    a_ln.append(tail)
    return ln


def bullets(s, x, y, w, items, size=15, gap=10, color=None, line_h=None, spacing=1.45):
    """■ 付きの箇条書き。長い行は自動で折り返す（行数は文字数から見積もる）。
    ■ は1行目の字面の中心に置く（200dpi の描画で実測して合わせた）。"""
    color = color or T.accent
    cw = (w - 16) / size  # 1行に入る全角文字数（和文は1em、英数は0.62em。描画実測で係数1.0が合う）
    lh = line_h or size * spacing
    for it in items:
        vis = sum(1.0 if ord(ch) > 0x7F else 0.62 for ch in it)  # Montserrat の数字は幅広め
        n = max(1, math.ceil(vis / cw))
        cy = y + lh - size * 0.25
        rect(s, x, cy - 3.5, 7, 7, color)
        text(s, x + 16, y, w - 16, lh * n + 4, it, size=size, spacing=spacing)
        y += lh * n + gap
    return y


def photo(s, path, x, y, w, h, crop=None, line=BORDER_LIGHT):
    """写真を w×h の枠に合わせて中央トリミングして置く。crop は元画像の (l, t, r, b)。"""
    from PIL import Image
    im = Image.open(path).convert("RGB")
    if crop:
        im = im.crop(crop)
    tw, th = im.size
    if tw / th > w / h:
        nw = int(th * w / h)
        im = im.crop(((tw - nw) // 2, 0, (tw - nw) // 2 + nw, th))
    else:
        nh = int(tw * h / w)
        im = im.crop((0, (th - nh) // 2, tw, (th - nh) // 2 + nh))
    im.thumbnail((int(w * 3), int(h * 3)))
    d = os.path.join(HERE, "out", "img")
    os.makedirs(d, exist_ok=True)
    tmp = os.path.join(d, f"{os.path.splitext(os.path.basename(path))[0]}_{int(x)}_{int(y)}.jpg")
    im.save(tmp, quality=88)
    pic = s.shapes.add_picture(tmp, px(x), px(y), px(w), px(h))
    if line:
        rect(s, x, y, w, h, None, line=line, weight=0.75)
    return pic


ASSETS = os.path.join(HERE, "assets")


def img(s, path, x, y, w, h, crop=None):
    """ロゴなどの画像を枠なし・透過のまま置く（縦横比は呼び出し側で合わせる）。"""
    from PIL import Image
    im = Image.open(path).convert("RGBA")
    if crop:
        im = im.crop(crop)
    d = os.path.join(HERE, "out", "img")
    os.makedirs(d, exist_ok=True)
    tmp = os.path.join(d, f"{os.path.splitext(os.path.basename(path))[0]}_{int(x)}_{int(y)}.png")
    im.save(tmp)
    return s.shapes.add_picture(tmp, px(x), px(y), px(w), px(h))
PH = 170  # トピック列の写真の高さ


def hatched(s, x, y, w, h, color, line=None):
    """斜線の網掛け（観測中・見込みの棒に使う）。"""
    sh = rect(s, x, y, w, h, WHITE, line=line, dash=True, weight=1.0)
    sh.fill.patterned()
    sh.fill.pattern = MSO_PATTERN.WIDE_UPWARD_DIAGONAL
    sh.fill.fore_color.rgb = color
    sh.fill.back_color.rgb = WHITE
    return sh


def topic_columns(s, cols, y0=160, gap=28, head_size=19, body_size=13.5):
    """3列のトピック。cols: [(見出し, 色, [本文...], 補足 or None, 写真 or None)]。
    写真は [(ファイル名, crop, 幅)] で、見出しと本文の間に高さ PH で並べる。"""
    n = len(cols)
    cw_ = (1016 - gap * (n - 1)) / n
    for i, (head, col, items, note, photos) in enumerate(cols):
        x = 56 + i * (cw_ + gap)
        rect(s, x, y0, cw_, 5, col)
        rect(s, x, y0 + 20, 26, 26, col, shape=MSO_SHAPE.OVAL)
        text(s, x, y0 + 20, 26, 26, str(i + 1), size=13, bold=True, color=WHITE, align=PP_ALIGN.CENTER,
             anchor=MSO_ANCHOR.MIDDLE, en=True, spacing=1.0)
        text(s, x + 36, y0 + 14, cw_ - 36, 60, head, size=head_size, bold=True, spacing=1.25)
        by = y0 + 86
        if photos:
            xx = x + (cw_ - (sum(pw for _, _, pw in photos) + 8 * (len(photos) - 1))) / 2   # 写真は列の中央に
            for fn, crop, pw in photos:
                photo(s, os.path.join(ASSETS, fn), xx, y0 + 64, pw, PH, crop=crop)
                xx += pw + 8
            by = y0 + 64 + PH + 16
        yy = bullets(s, x, by, cw_, items, size=body_size, gap=10, color=col)
        if note:
            text(s, x, yy + 4, cw_, 60, note, size=11.5, color=MUTED, spacing=1.4)


def pct(a, b):
    v = (b / a - 1) * 100
    return f"▲{-v:.1f}%" if v < 0 else f"+{v:.1f}%"


def pt_(a, b):
    v = b - a
    return f"▲{-v:.1f}pt" if v < 0 else f"+{v:.1f}pt"


def times(a, b):
    return f"{b / a:.1f}倍"


# ---------------------------------------------------------------- 1. 表紙
s = new_slide()
for i, yy in enumerate((-60, 160, 380, 600)):
    text(s, -8, yy, 1160, 290, "Domuz", size=300, color=RGBColor(0xEE, 0xEE, 0xEE), bold=True, en=True, spacing=1.0)
text(s, 64, 210, 1000, 170, "2026年11月", size=124, bold=True, color=RGBColor(0x11, 0x11, 0x11), align=PP_ALIGN.CENTER, spacing=1.0)
text(s, 64, 420, 1000, 100, "株主報告資料", size=64, bold=True, color=RGBColor(0x11, 0x11, 0x11), align=PP_ALIGN.CENTER, spacing=1.0, letter=8)
text(s, 64, 740, 1000, 50, MEETING_DATE, size=30, bold=True, color=RGBColor(0x11, 0x11, 0x11), align=PP_ALIGN.CENTER, en=True, spacing=1.0)
confidential(s)

# ---------------------------------------------------------------- 2. 11月の事業進捗
S_NOW, S_LY = sales_m("2026-11"), sales_m("2025-11")
M_NOW, M_LY = mp_m("2026-11"), mp_m("2025-11")
af_o, af_n = AF["2026-10"], AF["2026-11"]
af_net_o = (af_o["mp"] - AF_AD["2026-10"]) / 1e6
af_net_n = (af_n["mp"] - AF_AD["2026-11"]) / 1e6
h_ly, h_now = HANA_MONTHLY[0], HANA_MONTHLY[-1]
rc_ly, rc_now = HANA_REPEAT_CUST["2025-11"], HANA_REPEAT_CUST["2026-11"]   # 2回目以降購入者
rc_ly_rate = rc_ly / (h_ly[1] + rc_ly) * 100
rc_now_rate = rc_now / (h_now[1] + rc_now) * 100

s = page("11月の事業進捗", "試算表ベース　※税抜・暫定数字")


def kpi_block(x, label, val, ly, now):
    text(s, x, 152, 400, 28, label, size=20, color=SECONDARY)
    tb = text(s, x, 184, 420, 80, f"{val:.1f}", size=68, bold=True, en=True, spacing=1.0, anchor=MSO_ANCHOR.BOTTOM)
    r = tb.text_frame.paragraphs[0].add_run()
    r.text = "　百万円"
    _set_font(r, 24, MOSS, True)


kpi_block(56, "売上高", S_NOW, S_LY, S_NOW)
vline(s, 548, 152, 112)
kpi_block(576, "限界利益", M_NOW, M_LY, M_NOW)
hline(s, 56, 292, 1016)

TOPICS = [
    (f"ハナイチは注文{h_now[1] + h_now[2]}件・2回目以降購入者{rc_now}人（{times(rc_ly, rc_now)}）。粗利率の改善が課題",
     [f"注文は昨年11月{h_ly[1] + h_ly[2]}件 → 今年{h_now[1] + h_now[2]}件（{times(h_ly[1] + h_ly[2], h_now[1] + h_now[2])}）、"
      f"2回目以降購入者は{rc_ly}人 → {rc_now}人（{times(rc_ly, rc_now)}）、生花を含む注文の売上は"
      f"{HANA_FLOWER_SALES['2025-11'] / 1e6:.1f} → {HANA_FLOWER_SALES['2026-11'] / 1e6:.1f}百万円。",
      f"一方で粗利率は{HANA_GP_RATE_NOV:.0f}%台と低く、売上構成に占める比率が上がったことと、賞味期限のある商材の棚卸在庫の一括償却が、"
      "11月のボトムラインを押し下げました。仕入・ロス・OPの見直しで粗利率を上げにいきます。"]),
    (f"アンドフラワーは売上{af_n['sales'] / 1e6:.1f}百万円（前月比{pct(af_o['sales'], af_n['sales'])[:-3]}%）・注文{af_n['orders']:,}件（{pct(af_o['orders'], af_n['orders'])[:-3]}%）",
     [f"10月の値下げを継続し、注文数は{af_o['orders']:,} → {af_n['orders']:,}件（{pct(af_o['orders'], af_n['orders'])}）。"
      f"広告費も積んだため広告費込み限界利益は{af_net_o:.1f} → {af_net_n:.1f}百万円（{pct(af_net_o, af_net_n)}）で、12月はクリスマス・年末需要で回収します。"]),
    ("イネイブラーは生花3件が12月に順次ローンチ。ギフティ様経由のTENTIAL様も進行中",
     ["シャンプー（SILK THE RICH、12/10）・クラフトビール（HAKUBA CRAFT、12/11）・チョコレート（Color Your Life、12/15）と、"
      "多様なカテゴリで生花イネイブラーの提携セット販売が始まりました。コスメはコーセー様と来年母の日に向けて商談中。",
      "ギフティ様案件として、TENTIAL様のBAKUNEセット販売、およびギフトカード販売のお花セットが進行中です。"]),
]
y = 316
for head, body in TOPICS:
    text(s, 56, y, 1016, 38, head, size=25, bold=True, color=T.accent)
    y += 46
    n = sum(max(1, math.ceil(sum(1.0 if ord(ch) > 0x7F else 0.6 for ch in ln_) / 66)) for ln_ in body)
    text(s, 56, y, 1016, 26 * n, body, size=16, spacing=1.45)  # 段落を1つの枠に入れ、行間の余白をなくす
    y += 25 * n + 20

# ---------------------------------------------------------------- 3. AF
af_s = AF["2026-09"]
s = page(f"AF：売上は前月比{pct(af_o['sales'], af_n['sales'])[:-3]}%、件数{pct(af_o['orders'], af_n['orders'])[:-3]}%",
         accent=FLOWER)
rate_s, rate_o, rate_n = (AF[k]["mp"] / AF[k]["sales"] * 100 for k in ("2026-09", "2026-10", "2026-11"))
# 左上：売上と注文数（9〜11月）
text(s, 56, 130, 500, 20, "AF 自社EC　売上（百万円）と注文数　2026年9月〜11月", size=12, bold=True, color=SECONDARY)
legend(s, 56, 150, [("売上（百万円）", FLOWER_LIGHT)])
legend(s, 196, 150, [("注文数（右軸）", FLOWER)], line=True)
m3 = [r for r in AF_MONTHLY if r[0] >= "2026-09"]
m_labels = [f"{int(ym.split('-')[1])}月" for ym, *_ in m3]
m_sales = [v / 1e6 for _, v, _ in m3]
m_orders = [o for _, _, o in m3]
ax = bar_chart(s, 40, 164, 516, 192, m_labels, [("売上", m_sales)], colors=[FLOWER_LIGHT], vmax=30, ticks=(0, 10, 20))
for i, v in enumerate(m_sales):
    text(s, ax.x(i) - 30, ax.yv(v) - 20, 60, 16, f"{v:.1f}", size=11, bold=True, color=MOSS, align=PP_ALIGN.CENTER, en=True)
oy = ax.yv2(2800)
polyline(s, [(ax.x(i), oy(v)) for i, v in enumerate(m_orders)], FLOWER, 2.25)
for i, v in enumerate(m_orders):
    rect(s, ax.x(i) - 4, oy(v) - 4, 8, 8, FLOWER, shape=MSO_SHAPE.OVAL)
    text(s, ax.x(i) - 30, oy(v) - 24, 60, 16, f"{v:,}件", size=11, bold=True, color=FLOWER, align=PP_ALIGN.CENTER, en=True)
rs_s, rs_o, rs_n = (EC_REPEAT_SHARE[k] for k in ("2026-09", "2026-10", "2026-11"))
kpi_table(s, 56, 376, 500, ["AF 自社EC", "9月", "10月", "11月", "前月比"], [
    ["売上（百万円）", f"{af_s['sales'] / 1e6:.1f}", f"{af_o['sales'] / 1e6:.1f}", f"{af_n['sales'] / 1e6:.1f}", pct(af_o["sales"], af_n["sales"])],
    ["注文数", f"{af_s['orders']:,}", f"{af_o['orders']:,}", f"{af_n['orders']:,}", pct(af_o["orders"], af_n["orders"])],
    ["　リピート注文の割合", f"{rs_s:.0f}%", f"{rs_o:.0f}%", f"{rs_n:.0f}%", pt_(rs_o, rs_n)],
    ["客単価", f"{af_s['aov']:,}円", f"{af_o['aov']:,}円", f"{af_n['aov']:,}円", pct(af_o["aov"], af_n["aov"])],
    ["限界利益（百万円）", f"{af_s['mp'] / 1e6:.1f}", f"{af_o['mp'] / 1e6:.1f}", f"{af_n['mp'] / 1e6:.1f}", pct(af_o["mp"], af_n["mp"])],
    ["　限界利益率", f"{rate_s:.0f}%", f"{rate_o:.0f}%", f"{rate_n:.0f}%", pt_(rate_o, rate_n)],
], col_w=[176, 76, 76, 76, 96], bold_rows=(0,), row_h=34)
vline(s, 572, 130, 540)
rect(s, 596, 130, 476, 5, FLOWER)
text(s, 596, 150, 476, 30, "11月に行ったこと①　商品改善・マーケ", size=17, bold=True, color=FLOWER)
y = bullets(s, 596, 186, 476, [
    "10/16の値下げ（8商品群を10〜20%）を継続し、効果を検証。件数は2か月連続で2桁成長",
    "商品写真の差し替えと商品ページ改善のテストを継続",
    f"広告費は{AF_AD['2026-10'] / 1e6:.1f} → {AF_AD['2026-11'] / 1e6:.1f}百万円に増額し、件数を取りにいった",
    "ステップメール（購入後CRM）を植物・花それぞれで再設計し、配信を進めた",
], size=14.5, gap=8, color=FLOWER)
text(s, 596, y + 10, 476, 30, "11月に行ったこと②　オペレーション改善", size=17, bold=True, color=FLOWER)
bullets(s, 596, y + 46, 476, [
    "商品オプションの設定方法を変更。花束・スタンド花・胡蝶蘭はボタンを押した時点でカートに入れ、オプションはシートで後から足す形に",
    "Amazonで生花の販売を開始、生花の即日発送数を現場のQRから調整できる運用に",
    "川崎の花拠点の使い方の整理とオペレーションの適正化で、効率性を重視して発送数を増やせる体制を整える",
], size=14.5, gap=8, color=FLOWER)
text(s, 56, 700, 1016, 60, [
    "件数および売上は11月に成長している。",
    "12月はクリスマスや年末、1月は成人式、価格・写真の適正化やCRM等で、さらに売上と広告費込み限界利益率を上げていく。",
], size=15, bold=True, spacing=1.45)
footnote(s, "※ AF自社EC（モールは含まない）、注文日ベース・税抜・送料込み。客単価は税抜。限界利益＝売上総利益−荷造運賃−支払手数料（広告費は引かない）。前月比は10月→11月。"
            "リピート注文の割合は自社EC全体（植物を含む）の注文に占める2回目以降の注文の比率（管理画面。AF単体の集計は未整備）")

# ---------------------------------------------------------------- 3b. AF トピック
s = page("AF：花の購入導線の変更と、クリスマス・成人式商品", accent=FLOWER)
message(s, "花全体の購入導線を迷わず買える形に見直し、12月・1月の季節需要は専用商品と特集で取りにいく")
topic_columns(s, [
    ("花全体の購入導線変更", FLOWER, [
        "発送希望日が未選択のままカートに進んだときのポップアップ警告をやめ、赤字の案内と入力欄への自動移動に変更",
        "花束・スタンド花・胡蝶蘭のオプション（立札・札名など）をシート形式に。ボタンを押した時点でカートに入り、オプションは後から足せる",
        "開店祝いページを「種類」と「予算（〜1万〜3万円）」から探せる構成に。法人向けに「スタンド花おまとめ」の受付も開始",
    ], "※ スタンド花の制作はハナイチの小売店ネットワークへの外注を12月から開始",
     [("af_option_sheet.png", (0, 0, 770, 840), 156)]),
    ("クリスマス向け商品の発売", FLOWER, [
        "「真っ赤にときめく、クリスマスな花束」「森のキャンドルアレンジメント」などクリスマス限定の花束・アレンジを発売",
        "クリスマス特集ページとコレクションを11月上旬に公開し、商品ページにも季節演出を追加",
        "バラ特集への導線バナー、クリスマス向けメルマガで既存顧客に訴求。ギフティ様×スターバックス企画もクリスマスに合わせて準備",
    ], "※ 12月のAF売上は前年を上回るペース（12/13時点）",
     [("xmas_red_bouquet.jpg", None, 156), ("xmas_candle.jpg", None, 156)]),
    ("成人式向け商品の発売", FLOWER, [
        f"振袖の色に合わせて選べる5色×2サイズの「フラワーバルーンブーケ」を{SEIJIN_BOUQUET['start']}に発売。"
        f"「20」の数字バルーンも追加できる",
        f"発売2週間（{SEIJIN_BOUQUET['asof']}時点）で{SEIJIN_BOUQUET['orders']}件・{SEIJIN_BOUQUET['sales'] / 1e3:.0f}千円を受注",
        "成人の日特集ページを検索対応で作り直し（検索は成人の日前週がピーク）。バルーンは約200個分の資材を確保",
    ], "※ 2027年の成人の日は1月11日（月・祝）",
     [("seijin_yellow.jpg", None, 156), ("seijin_blue.png", None, 156)]),
], body_size=14)
footnote(s, "※ 購入導線の変更は11〜12月に順次リリース。成人式ブーケの受注は注文通知ベース（税込・送料等を含む、キャンセル未反映）")

# ---------------------------------------------------------------- 4. ハナイチ
s = page(f"ハナイチ：2回目以降購入者は{rc_ly}人→{rc_now}人（{times(rc_ly, rc_now)}）", accent=HANA)
message(s, f"11月は購入者{h_now[3]}人（新規{h_now[1]}・2回目以降{rc_now}）。"
           f"生花を含む注文の売上は{times(HANA_FLOWER_SALES['2025-11'], HANA_FLOWER_SALES['2026-11'])}の{HANA_FLOWER_SALES['2026-11'] / 1e6:.1f}百万円")
text(s, 56, 160, 480, 24, "注文数（新規・リピート）とリピート注文の割合　2026年1月〜11月", size=13, bold=True, color=SECONDARY)
legend(s, 56, 186, [("リピート注文（2回目以降）", HANA), ("新規の注文", HANA_LIGHT)])
legend(s, 56, 204, [("リピート注文の割合（右軸）", HANA_DARK)], line=True)
HM = [r for r in HANA_MONTHLY if r[0] >= "2026-01"]
labels = [f"{int(ym.split('-')[1])}月" for ym, *_ in HM]
first_o = [r[1] for r in HM]   # 新規の注文数
rep_o = [r[2] for r in HM]     # リピート注文数（2回目以降）
tot = [a + b for a, b in zip(first_o, rep_o)]
rate = [b / t * 100 for b, t in zip(rep_o, tot)]
ax = bar_chart(s, 40, 222, 500, 320, labels, [("リピート", rep_o), ("新規", first_o)], stacked=True,
               colors=[HANA, HANA_LIGHT], vmax=1100, ticks=(0, 200, 400, 600))
for i in (0, len(tot) - 1):
    text(s, ax.x(i) - 36, ax.yv(tot[i]) - 18, 72, 16, f"{tot[i]}件", size=10, bold=True, color=MOSS, align=PP_ALIGN.CENTER, en=True)
ry = ax.yv2(60)
polyline(s, [(ax.x(i), ry(rate[i])) for i in range(len(rate))], HANA_DARK, 2.0)
for i in (0, 5, len(rate) - 1):
    last = i == len(rate) - 1
    text(s, ax.x(i) - (6 if last else 30), ry(rate[i]) - (8 if last else 22), 60, 16, f"{rate[i]:.0f}%", size=10, bold=True,
         color=HANA_DARK, align=PP_ALIGN.LEFT if last else PP_ALIGN.CENTER, en=True)
vline(s, 560, 160, 390)
kpi_table(s, 584, 160, 488, ["", "昨年11月", "今年11月", "昨年対比"], [
    ["売上（生花を含む注文）", f"{HANA_FLOWER_SALES['2025-11'] / 1e6:.1f}", f"{HANA_FLOWER_SALES['2026-11'] / 1e6:.1f}",
     times(HANA_FLOWER_SALES["2025-11"], HANA_FLOWER_SALES["2026-11"])],
    ["売上（全体）", f"{h_ly[4] / 1e6:.1f}", f"{h_now[4] / 1e6:.1f}", times(h_ly[4], h_now[4])],
    ["注文数", f"{h_ly[1] + h_ly[2]}", f"{h_now[1] + h_now[2]}", times(h_ly[1] + h_ly[2], h_now[1] + h_now[2])],
    ["購入者数", f"{h_ly[3]}", f"{h_now[3]}", times(h_ly[3], h_now[3])],
    ["　新規購入者", f"{h_ly[1]}", f"{h_now[1]}", times(h_ly[1], h_now[1])],
    ["　2回目以降購入者", f"{rc_ly}", f"{rc_now}", times(rc_ly, rc_now)],
    ["2回目以降の割合", f"{rc_ly_rate:.1f}%", f"{rc_now_rate:.1f}%", pt_(rc_ly_rate, rc_now_rate)],
    ["粗利率（11月）", "—", f"{HANA_GP_RATE_NOV:.1f}%", "—"],
], col_w=[218, 90, 90, 90], bold_rows=(5,), row_h=38)
text(s, 56, 586, 1016, 120, [
    f"2回目以降購入者は昨年11月{rc_ly}人 → {rc_now}人（{times(rc_ly, rc_now)}）。購入者に占める割合も{rc_ly_rate:.0f}%→{rc_now_rate:.0f}%で、新規に頼らず積み上がる構造が続いている。",
    f"新規購入者も{h_ly[1]}人 → {h_now[1]}人（{times(h_ly[1], h_now[1])}）で、11/9の体制組み替え後は発送上限に当たらずに受けられている。",
    f"一方で粗利率は{HANA_GP_RATE_NOV:.0f}%台にとどまり、仕入（海外産比率）・ロス・OP効率の見直しで利益率の改善に取り組む。",
], size=15, bold=True, spacing=1.5)
footnote(s, "※ 購入者数は全カテゴリ（管理画面、注文日ベース）。2回目以降購入者＝その月に2回目以降の注文をした人。同じ月に初回と2回目を買った人は両方に数える。"
            "売上は税抜。「生花を含む注文」はMarketing Master。10月資料は生花のみの集計のため数値は一致しない")

# ---------------------------------------------------------------- 4b. ハナイチ コホート
c_ly = HANA_COHORT[0]       # 2025-11 コホート
c_oct = HANA_COHORT[-2]     # 2026-10 コホート（翌月まで観測済みの直近）
c_nov = HANA_COHORT[-1]     # 2026-11 コホート（翌月は観測途中）
s = page(f"ハナイチ：新規購入者の当月内リピートは{c_ly[2]:.0f}%→{c_oct[2]:.0f}%", accent=HANA)
message(s, f"翌月リピートも{c_ly[3]:.0f}%→{c_oct[3]:.0f}%。昨年11月と今年10月の新規購入者で当月内{times(c_ly[2], c_oct[2])}・翌月{times(c_ly[3], c_oct[3])}")
text(s, 56, 160, 640, 24, "新規購入者（初回購入月コホート）のリピート率と人数　2026年4月〜11月", size=13, bold=True, color=SECONDARY)
legend(s, 56, 186, [("当月内リピート率（初回月に2回以上買った人）", HANA_LIGHT), ("翌月リピート率（翌月に1回以上買った人）", HANA)])
legend(s, 56, 204, [("新規購入者数（右軸）", HANA_DARK)], line=True)
C = [r for r in HANA_COHORT if r[0] >= "2026-04"]
c_labels = []
for ym, *_ in C:
    yy, mm = ym.split("-")
    c_labels.append(f"{yy[2:]}年\n{int(mm)}月" if ym == C[0][0] else f"{int(mm)}月")
same = [r[2] for r in C]
NOV_NEXT_H = 25.0  # 11月コホートの翌月（12月）は観測途中。数値は出さず、網掛けの棒を25%の高さで描く
nxt = [r[3] for r in C[:-1]] + [0.0]  # 11月コホートの翌月は実線の棒を描かず、下で網掛けを描く
new_n = [r[1] for r in C]
# 棒は vmax を広げて上を空け、新規購入者数の線はその帯に収める
ax = bar_chart(s, 40, 226, 640, 316, c_labels, [("当月内", same), ("翌月", nxt)], colors=[HANA_LIGHT, HANA],
               vmax=30, ticks=(0, 5, 10, 15))
bw_ = ax.slot * 0.7 / 2
for i in range(len(same)):
    for j, v in enumerate((same[i], nxt[i])):
        if v <= 0:
            continue
        text(s, ax.x(i) - ax.slot * 0.35 + j * bw_ - 12, ax.yv(v) - 15, bw_ + 24, 14, f"{v:.1f}%", size=8.5, bold=True,
             color=MOSS if j == 0 else HANA_DARK, align=PP_ALIGN.CENTER, en=True)
i = len(same) - 1
hx = ax.x(i) - ax.slot * 0.35 + bw_
hatched(s, hx, ax.yv(NOV_NEXT_H), bw_ - 3, ax.base - ax.yv(NOV_NEXT_H), HANA, line=HANA_DARK)
text(s, hx - 14, ax.yv(NOV_NEXT_H) - 16, bw_ + 28, 14, "観測中", size=8.5, bold=True, color=HANA_DARK,
     align=PP_ALIGN.CENTER, spacing=1.1)
NMAX = 400
ny = lambda v: ax.base - (ax.base - ax.top) * (0.60 + 0.36 * v / NMAX)
polyline(s, [(ax.x(i), ny(new_n[i])) for i in range(len(new_n))], HANA_DARK, 2.0)
for i, v in enumerate(new_n):
    rect(s, ax.x(i) - 3, ny(v) - 3, 6, 6, HANA_DARK, shape=MSO_SHAPE.OVAL)
    text(s, ax.x(i) - 30, ny(v) - 20, 60, 14, f"{v}人", size=9, bold=True, color=HANA_DARK, align=PP_ALIGN.CENTER, en=True)
vline(s, 700, 160, 390)
kpi_table(s, 724, 160, 348, ["新規購入者", "昨年11月", "今年10月", "今年11月"], [
    ["人数", f"{c_ly[1]}", f"{c_oct[1]}", f"{c_nov[1]}"],
    ["当月内リピート率", f"{c_ly[2]:.1f}%", f"{c_oct[2]:.1f}%", f"{c_nov[2]:.1f}%"],
    ["翌月リピート率", f"{c_ly[3]:.1f}%", f"{c_oct[3]:.1f}%", "観測中"],
    ["30日以内F2率", f"{c_ly[4]:.1f}%", f"{c_oct[4]:.1f}%", "観測中"],
    ["F2到達率（累計）", f"{c_ly[5]:.1f}%", f"{c_oct[5]:.1f}%", "観測中"],
], col_w=[138, 70, 70, 70], bold_rows=(1, 2), row_h=38)
text(s, 724, 392, 348, 150, [
    "昨年11月に初めて買った新規購入者は、当月内に2回目を買った人が4%、翌月に買った人が6%だった。",
    "今年8月以降の新規購入者は当月内10〜14%、翌月13〜17%で、初回から定着するまでの速さが2〜3倍になっている。",
], size=12.5, color=SECONDARY, spacing=1.45)
text(s, 56, 586, 1016, 100, [
    f"新規購入者の当月内リピート率は昨年11月{c_ly[2]:.1f}% → 今年10月{c_oct[2]:.1f}%（{times(c_ly[2], c_oct[2])}）、翌月リピート率は{c_ly[3]:.1f}% → {c_oct[3]:.1f}%（{times(c_ly[3], c_oct[3])}）。",
    f"最終的に2回目まで到達する割合（F2到達率）も{c_ly[5]:.0f}% → {c_oct[5]:.0f}%に上がり、新規を増やすほどリピートが積み上がる構造になっている。",
    f"11月の新規購入者（{c_nov[1]}人）の翌月リピートは観測途中（網掛け）。来月の資料で確定値を報告する。",
], size=15, bold=True, spacing=1.5)
footnote(s, "※ 生花の初回購入月コホート。注文日ベース・12/6時点。当月内＝初回月に2回以上購入した人の割合、翌月＝翌月に1回以上購入した人の割合。"
            "分割注文（-A/-B）は1注文に名寄せ。出典：コホート分析_生花_20261206")

# ---------------------------------------------------------------- 4c. ハナイチ トピック
s = page("ハナイチ：アプリ・スタンド花の制作委託・教室支援", accent=HANA)
message(s, "毎週仕入れる顧客との接点を広げ、仕入れサイトから花き業界のプラットフォームへ")
topic_columns(s, [
    ("ハナイチのアプリをリリース", HANA_DARK, [
        "iOS・Androidのアプリが審査を通過し、12月中にリリース。スマホから毎週の仕入れを完結でき、タイムセールや入荷をプッシュ通知で届けられる",
        f"リリース記念キャンペーンとして、生花を1回以上購入した{HANA_APP_CAMPAIGN['targets']:,}人を対象に、"
        f"アプリ初注文クーポン（{HANA_APP_CAMPAIGN['coupon']}）をリリース日〜{HANA_APP_CAMPAIGN['until']}で配布",
        "アプリ経由の注文を区別して計測し、Web→アプリの移行と注文頻度の変化を追う",
    ], None, [("app_01.png", (0, 0, 1206, 1320), 156), ("app_03.png", (0, 0, 1206, 1320), 156)]),
    ("スタンド花の制作を小売店へ委託", HANA_DARK, [
        "アンドフラワーで受けるスタンド花・お祝い花の制作を、ハナイチの顧客である全国の花屋（小売店）に本格的に委託し始める",
        "自社拠点の制作負荷を下げ、お届け地域と即日対応の幅を広げる。小売店には花材の仕入れに加えて制作の仕事が入る",
        "仕入れ（ハナイチ）と制作委託（スタンド花）の両方で小売店とつながり、取引の頻度と単価を上げる",
    ], "※ 12月から花拠点の体制見直しと合わせて外注を開始", [("stand_flower2.jpg", (0, 1700, 4284, 4913), 320)]),
    ("教室が生徒を募集できる機能", HANA_DARK, [
        "ハナイチの顧客には華道・フラワーアレンジ教室の先生が多く、レッスンの花材として毎週仕入れている",
        "教室自体が生徒を募集できるサイト（レッスン紹介・申込ページ）を、ハナイチ上で作れる機能を開発する",
        "教室の集客を支援することで仕入れ量と定着率を上げ、将来は生徒側の花材購入にもつなげる",
    ], "※ 仕様・時期は検討中", [("florist.png", None, 320)]),
], body_size=14)
footnote(s, "※ アプリのリリース日は公開手続きの完了後に確定。キャンペーンの対象者数は12/9時点")

# ---------------------------------------------------------------- 5. イネイブラー 案件
s = page(f"イネイブラー：生花3件が開始、進行中{ENABLER_ACTIVE}件")
text(s, 56, 104, 1016, 36,
     f"進行中{ENABLER_ACTIVE}件（商談・交渉{ENABLER_NEGO}、受注・制作中{ENABLER_WON}）。"
     "LINEギフトを事業の柱と定義し、母の日ランキング上位ブランドに注力（次ページ）",
     size=16, color=SECONDARY)
DEALS = [
    ("TENTIAL", "生花", "ギフトカード＋ブーケS/M、500セット軸", "訪問で花は好評。12月後半のGC発売後に数量予測", True),
    ("野菜をMOTTO", "生花", "母の日スープ×花、12.1百万円規模", "条件交渉中。母の日企画は1月始動", True),
    ("SILK THE RICH", "生花＋プリ", "シャンプー×生花セット", "12/10 販売開始（LINEギフトにも掲載）", False),
    ("HAKUBA CRAFT", "プリ卸＋生花", "プリ200個納品済み。クラフトビール×ミニブーケ", "12/11 販売開始。年内お届け分は12/20受付まで", False),
    ("Color Your Life", "生花", "チョコ×ミニブーケM", "12/15 販売開始・12/18から順次発送", False),
    ("Mr. CHEESECAKE", "プリ卸", "ボックス1,000個 1.75百万円", "制作中（ベース200個済み）。1月下旬〜3月上旬に分納", False),
    ("エール・エル", "プリ卸", "ドーム1,500個 1.76百万円／プラ筒800本〜", "ドームは11/27に最終納品。プラ筒は3月末納品で稟議中", False),
    ("BAKE", "プリ卸", "ドームボックス300セット", "受注確定。3月中旬に狭山・交野へ分納", False),
    ("UCC", "プリ卸", "ガラスボックス", "資材仕様を12月中に確定し、デザインと数量を決める", False),
    ("JTB", "その他", "全国261店舗での花の紹介販売", "先方提示のフローでトライアルできるか社内確認中", False),
    ("コーセー", "生花", "来年母の日向けの生花イネイブラー", "12/4打ち合わせ。NDA締結と確認事項の回答を進行中", False),
]
x0, y0, w0 = 56, 158, 1016
cols = [150, 110, 330, 426]
xs = [x0]
for cw in cols[:-1]:
    xs.append(xs[-1] + cw)
for j, hd in enumerate(["案件", "種別", "内容・規模", "状況"]):
    text(s, xs[j], y0, cols[j], 24, hd, size=13, color=SECONDARY, bold=True)
hline(s, x0, y0 + 28, w0, MOSS, 1.5)
yy = y0 + 34
RH = 36
for name, kind, scope, status, gift in DEALS:
    if gift:
        rect(s, x0, yy, w0, RH - 2, RGBColor(0xEE, 0xF6, 0xF4))
    text(s, xs[0] + 6, yy, cols[0] - 8, RH, name, size=13, bold=True, en=True, anchor=MSO_ANCHOR.MIDDLE, spacing=1.0)
    text(s, xs[1], yy, cols[1], RH, kind, size=12.5, anchor=MSO_ANCHOR.MIDDLE, spacing=1.0)
    text(s, xs[2], yy, cols[2] - 8, RH, scope, size=12.5, anchor=MSO_ANCHOR.MIDDLE, spacing=1.0)
    text(s, xs[3], yy, cols[3], RH, status, size=12.5, anchor=MSO_ANCHOR.MIDDLE, spacing=1.0)
    yy += RH
    hline(s, x0, yy - 1, w0)
text(s, x0, yy + 6, 500, 20, "網掛け＝ギフティ様からご紹介いただいた案件", size=11, color=MUTED)
text(s, x0 + 616, yy + 6, 400, 20, f"その他 進行中 {ENABLER_ACTIVE - len(DEALS)}件", size=13, bold=True,
     align=PP_ALIGN.RIGHT)
footnote(s, f"※ 営業進捗リスト（12/14時点）。進行中{ENABLER_ACTIVE}件＝商談前・日程未定{ENABLER_STATUS['商談前・日程未定']}、"
            f"一次商談済み{ENABLER_STATUS['一次商談済み']}、条件交渉中{ENABLER_STATUS['条件交渉中']}、受注確定{ENABLER_STATUS['受注確定']}、"
            f"制作中{ENABLER_STATUS['制作中']}。継続取引{ENABLER_STATUS['継続中']}件・納品済み{ENABLER_STATUS['納品済み']}件は含まない。金額は税抜")

# ---------------------------------------------------------------- 5a. LINEギフト 母の日ランキング × 進捗
n_won, n_nego, n_appr = len(LINE_RANK_WON), len(LINE_RANK_NEGO), len(LINE_RANK_APPR)
s = page("LINEギフト：母の日上位ブランドの取引・商談状況")
message(s, f"取引あり{n_won}社・商談中{n_nego}社・{n_appr}社にアプローチ済み。母の日に売れている順に生花・プリの提携を進める")
MK = {"won": ("取引あり", T.accent, RGBColor(0xEE, 0xF6, 0xF4)), "nego": ("商談・交渉中", HANA, RGBColor(0xFF, 0xF6, 0xD9)),
      "appr": ("アプローチ済み", None, None), "own": ("自社商品", FLOWER, None), "rival": ("花の同業", None, None)}
lx, LY_, LH_ = 56, 144, 20
for key, label in (("won", "取引あり（受注・納品・継続）"), ("nego", "商談・交渉中"), ("appr", "アプローチ済み（返信待ち）"),
                   ("own", "自社商品"), ("rival", "花の同業")):
    col_ = MK[key][1]
    my = LY_ + LH_ / 2 - 4.5
    if key == "appr":
        rect(s, lx, my, 9, 9, None, line=SECONDARY, weight=1.0, shape=MSO_SHAPE.OVAL)
    elif key == "rival":
        rect(s, lx, my, 9, 9, MUTED, shape=MSO_SHAPE.OVAL)
    else:
        rect(s, lx, my, 9, 9, col_, shape=MSO_SHAPE.OVAL)
    w_ = len(label) * 10.5 + 18
    text(s, lx + 14, LY_, w_, LH_, label, size=10.5, color=SECONDARY, spacing=1.0, anchor=MSO_ANCHOR.MIDDLE)
    lx += w_ + 14
RG_, RH0, RHR = 16, 24, 21
RW_ = (1016 - 2 * RG_) / 3
for ci, (cat, rows) in enumerate(LINE_RANK):
    cx = 56 + (ci % 3) * (RW_ + RG_)
    cy = 172 + (ci // 3) * (RH0 + 10 * RHR + 18)
    rect(s, cx, cy, RW_, RH0, T.light)
    text(s, cx + 8, cy, RW_ - 16, RH0, cat, size=12, bold=True, anchor=MSO_ANCHOR.MIDDLE, spacing=1.0)
    for ri, (shop, prod, mk) in enumerate(rows):
        ry = cy + RH0 + ri * RHR
        if mk in ("won", "nego"):
            rect(s, cx, ry, RW_, RHR, MK[mk][2])
        hline(s, cx, ry + RHR - 1, RW_)
        text(s, cx + 6, ry, 18, RHR, f"{ri + 1}", size=9.5, color=SECONDARY, anchor=MSO_ANCHOR.MIDDLE, spacing=1.0, en=True,
             align=PP_ALIGN.RIGHT)
        my = ry + RHR / 2 - 4.5
        if mk == "appr":
            rect(s, cx + 30, my, 9, 9, None, line=SECONDARY, weight=1.0, shape=MSO_SHAPE.OVAL)
        elif mk == "rival":
            rect(s, cx + 30, my, 9, 9, MUTED, shape=MSO_SHAPE.OVAL)
        elif mk:
            rect(s, cx + 30, my, 9, 9, MK[mk][1], shape=MSO_SHAPE.OVAL)
        tb = text(s, cx + 45, ry, RW_ - 50, RHR, "", size=10, anchor=MSO_ANCHOR.MIDDLE, spacing=1.0)
        p_ = tb.text_frame.paragraphs[0]
        r1 = p_.add_run()
        r1.text = shop
        _set_font(r1, 10.5, MUTED if mk == "rival" else (FLOWER if mk == "own" else MOSS), mk in ("won", "nego", "own"))
        r2 = p_.add_run()
        r2.text = "　" + prod
        _set_font(r2, 8.5, MUTED, False)
text(s, 56, 668, 1016, 64, [
    f"ランキングに入った{n_won + n_nego + n_appr}社（同業・自社を除く）のうち、取引あり{n_won}社（{'・'.join(LINE_RANK_WON)}）、"
    f"商談・交渉中{n_nego}社（{'・'.join(LINE_RANK_NEGO)}）。",
    "グルメ・スイーツは上位に入り込めており、ビューティー・雑貨は返信待ち。上位ブランドが揃うほど、LINEギフト本体との連携も進めやすくなる。",
], size=13.5, bold=True, spacing=1.4)
footnote(s, "※ 順位はLINEギフトの母の日特集資料（LY Corporation）より、2025年母の日当日のカテゴリ別人気商品。印は営業進捗リスト（12/15時点）と"
            "人気ショップのアタック履歴（10/28）の突き合わせ。eギフト（チケット類）とフラワー（同業のみ）のカテゴリは除く")

# ---------------------------------------------------------------- 5b. 中長期の事業モデル①：総合ギフトEC
# giftee_2026-11 資料「今後の大きな方針：イネイブラー商品を自社ECでも販売」の図を再利用
A_ACC, A_LIGHT = FLOWER, RGBColor(0xFC, 0xE6, 0xEA)  # 拠点・お客様の背景は薄いピンク


def node(s, x, y, w, h, title, lines, fill=None, line=None, title_color=None, size=13):
    rect(s, x, y, w, h, fill if fill is not None else WHITE, line=line or BORDER_LIGHT, weight=1.5)
    text(s, x + 16, y + 14, w - 32, 28, title, size=17, bold=True, color=title_color or MOSS)
    text(s, x + 16, y + 46, w - 32, h - 54, lines, size=size, color=MOSS, spacing=1.4)


def chip(s, x, y, w, label, fill=None, line=None, color=None, size=13, h=30, align=PP_ALIGN.CENTER, pad=0):
    rect(s, x, y, w, h, fill if fill is not None else WHITE, line=line or BORDER_LIGHT, shape=MSO_SHAPE.ROUNDED_RECTANGLE, weight=1.25)
    text(s, x + pad, y, w - pad, h, label, size=size, bold=True, color=color or MOSS, align=align, anchor=MSO_ANCHOR.MIDDLE, spacing=1.0)


def flower_icon(s, cx, cy, r=7, petal=None, core=None):
    """小さな花のイラスト（5枚の花びら＋中心）。"""
    petal = petal or FLOWER
    core = core or HANA
    pw, ph, d = r * 0.9, r * 1.4, r * 0.95
    for k in range(5):
        th = math.radians(k * 72)
        px_, py_ = cx + d * math.sin(th), cy - d * math.cos(th)
        sh = rect(s, px_ - pw / 2, py_ - ph / 2, pw, ph, petal, shape=MSO_SHAPE.OVAL)
        sh.rotation = k * 72
    rect(s, cx - r * 0.5, cy - r * 0.5, r, r, core, shape=MSO_SHAPE.OVAL)


def box_icon(s, x, y, w=18, h=14, color=None):
    """ギフトボックスのアイコン（箱＋リボン）。"""
    color = color or WHITE
    rect(s, x, y + 3, w, h - 3, None, line=color, weight=1.25)
    rect(s, x - 1, y, w + 2, 4, None, line=color, weight=1.25)
    vline(s, x + w / 2, y, h, color, 1.25)


s = page("中長期の事業モデル①：総合ギフトECへの転換", accent=FLOWER)
message(s, "取引先の商品を当社が在庫として預かり、取引先ECとアンドフラワーの両方で同じギフトセットを売る")
DY, DH = 176, 272
LX, LW = 56, 176
node(s, LX, DY - 12, LW, DH + 24, "取引先", ["商品を当社拠点へ", "まとめて納品"], size=13)
for i, p_ in enumerate(["キャンディ", "スープ", "コスメ", "スイーツ"]):
    chip(s, LX + 16, DY + 96 + i * 38, LW - 32, p_, size=13, h=28)
text(s, LX + 16, DY + 244, LW - 32, 20, "など", size=12, color=SECONDARY, align=PP_ALIGN.RIGHT)
CX, CW = 276, 400
rect(s, CX, DY - 12, CW, DH + 24, A_LIGHT, line=A_ACC, weight=2.5)
text(s, CX + 20, DY + 2, CW - 40, 30, "Domuz 川崎拠点", size=20, bold=True, color=A_ACC, align=PP_ALIGN.CENTER)
text(s, CX + 20, DY + 36, CW - 40, 22, "取引先の商品を委託在庫として保管、生花とセットで発送", size=13, color=MOSS, align=PP_ALIGN.CENTER)
text(s, CX + 20, DY + 76, 200, 20, "取引先の商品", size=12, color=SECONDARY, bold=True)
for i, p_ in enumerate(["キャンディ", "スープ", "コスメ", "スイーツ"]):
    chip(s, CX + 20 + i * 92, DY + 104, 84, p_, size=13, h=30)
text(s, CX + 20, DY + 150, 24, 44, "＋", size=18, bold=True, color=A_ACC, anchor=MSO_ANCHOR.MIDDLE, spacing=1.0)
chip(s, CX + 46, DY + 150, 334, ["AND FLOWERの花", "（ミニブーケ、フラワーボックス等）"], fill=WHITE, line=A_ACC, color=A_ACC, size=12, h=44, pad=36, align=PP_ALIGN.LEFT)
flower_icon(s, CX + 66, DY + 172, r=8)
text(s, CX + 20, DY + 206, 24, 36, "＝", size=18, bold=True, color=A_ACC, anchor=MSO_ANCHOR.MIDDLE, spacing=1.0)
chip(s, CX + 46, DY + 206, 334, "ギフトボックスにセットで同梱して出荷", fill=A_ACC, line=A_ACC, color=WHITE, size=13, h=36, pad=30)
box_icon(s, CX + 58, DY + 217)
text(s, CX + 20, DY + DH - 28, CW - 40, 20, "※ 受注・顧客データも当社に蓄積", size=11, color=SECONDARY, align=PP_ALIGN.RIGHT)
RX, RW = 748, 192
GAP = 40
RH = (DH + 24 - GAP) / 2
R1Y, R2Y = DY - 12, DY - 12 + RH + GAP
node(s, RX, R1Y, RW, RH, "取引先のEC", ["イネイブラー", "取引先が販売し", "注文情報を当社へ連携"], size=12)
node(s, RX, R2Y, RW, RH, "AND FLOWER EC", ["自社EC", "全く同じセット商品を", "当社が販売・出荷"], line=A_ACC, title_color=A_ACC, size=12)
KX = 1000
kcy = DY + DH / 2
rect(s, KX, DY - 12, 72, DH + 24, A_LIGHT, line=A_ACC, shape=MSO_SHAPE.ROUNDED_RECTANGLE, weight=1.5)
rect(s, KX + 27, kcy - 30, 18, 18, A_ACC, shape=MSO_SHAPE.OVAL)
rect(s, KX + 19, kcy - 8, 34, 18, A_ACC, shape=MSO_SHAPE.ROUND_2_SAME_RECTANGLE)
text(s, KX, kcy + 16, 72, 22, "お客様", size=13, bold=True, align=PP_ALIGN.CENTER)
arrow(s, LX + LW, DY + DH / 2, CX, DY + DH / 2, color=A_ACC, weight=2.0)
text(s, LX + LW - 10, DY + DH / 2 - 26, CX - LX - LW + 20, 20, "納品", size=11, color=SECONDARY, align=PP_ALIGN.CENTER)
y1 = R1Y + RH / 2 + 8
arrow(s, KX, y1, RX + RW, y1, color=A_ACC, weight=2.0)
text(s, RX + RW - 4, y1 - 26, KX - RX - RW + 8, 20, "購入", size=11, color=SECONDARY, align=PP_ALIGN.CENTER)
arrow(s, RX, y1, CX + CW, y1, color=A_ACC, weight=2.0)
text(s, CX + CW - 10, y1 - 26, RX - CX - CW + 20, 20, "注文情報", size=11, color=SECONDARY, align=PP_ALIGN.CENTER)
ys = R1Y + RH + GAP / 2
arrow(s, CX + CW, ys, KX, ys, color=A_ACC, weight=2.0)
text(s, RX, ys - 24, RW, 20, "発送（どちらも当社拠点から）", size=11, color=SECONDARY, align=PP_ALIGN.CENTER)
y2 = R2Y + RH / 2
arrow(s, CX + CW, y2, RX, y2, color=A_ACC, weight=2.0)
text(s, CX + CW - 6, y2 - 26, RX - CX - CW + 12, 20, "販売", size=11, color=SECONDARY, align=PP_ALIGN.CENTER)
arrow(s, KX, y2, RX + RW, y2, color=A_ACC, weight=2.0)
text(s, RX + RW - 4, y2 - 26, KX - RX - RW + 8, 20, "購入", size=11, color=SECONDARY, align=PP_ALIGN.CENTER)
hline(s, 56, DY + DH + 52, 1016)
cols4 = [("①", "仕組みの追加は不要", ["在庫・出荷は既に当社側の", "運用。AND FLOWERの商品", "として登録すれば販売できる"]),
         ("②", "取引先の販路が増える", [f"当社のLINE・メルマガ {AF_REACH['line_mail']}万人", f"・SNS {AF_REACH['sns']}万人に商品が届く。", "取引先の出荷作業は発生しない"]),
         ("③", "品揃えと粗利が増える", ["セット商品がAND FLOWERの", "ラインナップになり、", "顧客データも当社に残る"]),
         ("④", "取引先ECで認知を獲得", ["プラグイン導入で取引先の", "ECサイト上にAND FLOWERの", "名前が出て、被リンクと", "サイテーションを獲得"])]
PW4 = (1016 - 3 * 24) / 4
IND = 28
for i, (num, t_, ls) in enumerate(cols4):
    x = 56 + i * (PW4 + 24)
    py = DY + DH + 68
    rect(s, x, py, PW4, 5, A_ACC)
    text(s, x, py + 18, IND, 32, num, size=17, bold=True)
    text(s, x + IND, py + 18, PW4 - IND, 32, t_, size=17, bold=True)
    text(s, x + IND, py + 56, PW4 - IND, 84, ls, size=13, spacing=1.45)
text(s, 56, 676, 1016, 64, ["イネイブラー事業を卸・代理出荷で終わらせず、花のECに限らずギフト商品がラインナップされた",
                             "[[ギフトECへの転換]]を図り、これを含め中長期の売上成長を志向する。"],
     size=19, bold=True, spacing=1.45)
footnote(s, "※ 在庫の持ち方は、イネイブラーは取引先からの委託在庫、自社ECでは消化在庫（売れた分を精算）を想定。"
            "生花以外の商品を単品で販売する形（取引先の商品を花なしで売る FLOWARD モデル）も可能。次ページは取引先から見た座組")

# ---------------------------------------------------------------- 6. 座組図
s = page("ギフトフルフィルメント×消化仕入れの座組", accent=FLOWER)
text(s, 56, 104, 1016, 30, "ブランド商品を当社で預かり、所有権はブランドのまま（消化仕入れ）アンドフラワー・LINEギフト・Amazon・楽天でも売る",
     size=15, color=SECONDARY)
Z_PALE = RGBColor(0xFC, 0xE6, 0xEA)
SOFT = RGBColor(0xF3, 0xF6, 0xF6)


def box(x, y, w, h, fill=WHITE, line=MOSS, weight=1.0, rounded=True):
    sh = rect(s, x, y, w, h, fill, line=line, weight=weight,
              shape=MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE)
    if rounded:
        sh.adjustments[0] = 0.06
    return sh


def t(x, y, w, body, size=12, color=MOSS, bold=False, align=PP_ALIGN.CENTER, en=False, underline=False):
    """y を字面の中心にして1行置く。中央揃えのときは x が中心、左揃えのときは x が左端。"""
    x0 = x - w / 2 if align == PP_ALIGN.CENTER else x
    tb = text(s, x0, y - size * 0.75, w, size * 1.5, body, size=size, color=color, bold=bold, align=align,
              anchor=MSO_ANCHOR.MIDDLE, spacing=1.0, en=en)
    if underline:
        for p_ in tb.text_frame.paragraphs:
            for r_ in p_.runs:
                r_.font.underline = True
    return tb


def ar(x1, y1, x2, y2, color=FLOWER, dash=False):
    arrow(s, x1, y1, x2, y2, color=color, dash=dash)


def ln(x1, y1, x2, y2, color=FLOWER):
    if y1 == y2:
        hline(s, x1, y1, x2 - x1, color, 1.25)
    else:
        vline(s, x1, min(y1, y2), abs(y2 - y1), color, 1.25)


# ブランド
BW_ = 174
box(56, 150, BW_, 326)
t(56 + BW_ / 2, 170, BW_, "ブランド", 14, bold=True)
t(56 + BW_ / 2, 188, BW_, "イネイブラーの接点ブランド", 10, SECONDARY)
box(70, 254, BW_ - 28, 72, SOFT, BORDER_LIGHT)
t(56 + BW_ / 2, 282, BW_ - 28, "自社ECで受注", 12.5, bold=True)
t(56 + BW_ / 2, 302, BW_ - 28, "ブランドのお客様から", 9.5, SECONDARY)
box(70, 362, BW_ - 28, 72, SOFT, BORDER_LIGHT)
t(56 + BW_ / 2, 390, BW_ - 28, "商品を預託", 12.5, bold=True)
t(56 + BW_ / 2, 410, BW_ - 28, "当社へ在庫を移管", 9.5, SECONDARY)
t(56 + BW_ / 2, 456, BW_, "所有権はブランドのまま", 10, SECONDARY)
# Domuz ギフトフルフィルメント
box(300, 140, 290, 338, Z_PALE, FLOWER, 1.5)
t(445, 158, 290, "Domuz", 14, FLOWER, bold=True, en=True)
t(445, 178, 290, "ギフトフルフィルメント", 13, bold=True)
t(445, 196, 290, "在庫管理・出荷", 11, SECONDARY)
box(314, 214, 262, 250, WHITE, FLOWER, 1.5)
t(445, 232, 262, "預かり在庫", 14, bold=True)
t(445, 250, 262, "所有権：ブランド／管理：当社", 10, SECONDARY)
box(328, 266, 234, 52, SOFT, BORDER_LIGHT)
t(445, 283, 234, "出荷代行", 12.5, bold=True)
t(445, 302, 234, "ピッキング・梱包・発送", 10, SECONDARY)
ar(445, 340, 445, 320, color=SECONDARY)
t(445, 352, 234, "同じ在庫から引き当て", 10.5, bold=True, underline=True)
ar(445, 364, 445, 384, color=SECONDARY)
box(328, 386, 234, 66, SOFT, BORDER_LIGHT)
t(445, 403, 234, "ギフト商品化", 12.5, bold=True)
t(445, 422, 234, "当社の花とのセット・ラッピング", 10, SECONDARY)
t(445, 438, 234, "メッセージカード・のし", 10, SECONDARY)
# ブランドのお客様（右端を1つに、人のマーク入り）
KX_, KW_ = 976, 96
box(KX_, 150, KW_, 328, SOFT, BORDER_LIGHT, 1.25)
kcx = KX_ + KW_ / 2
rect(s, kcx - 9, 262, 18, 18, FLOWER, shape=MSO_SHAPE.OVAL)
rect(s, kcx - 17, 284, 34, 18, FLOWER, shape=MSO_SHAPE.ROUND_2_SAME_RECTANGLE)
t(kcx, 322, KW_, "ブランドの", 13, bold=True)
t(kcx, 342, KW_, "お客様", 13, bold=True)
t(kcx, 236, KW_, "ブランドEC", 9.5, SECONDARY)
t(kcx, 248, KW_, "で購入", 9.5, SECONDARY)
t(kcx, 372, KW_, "当社チャネル", 9.5, SECONDARY)
t(kcx, 384, KW_, "で購入", 9.5, SECONDARY)
t(kcx, 400, KW_, "（贈る人→", 9, SECONDARY)
t(kcx, 411, KW_, "受け取る人）", 9, SECONDARY)
# レーン①（出荷代行 → 右へ出て上に折れ、お客様へ）
t(616, 162, 320, "① フルフィルメントとして使ってもらう", 12, SECONDARY, bold=True, align=PP_ALIGN.LEFT)
t(616, 180, 320, "（在庫管理・出荷代行）", 12, SECONDARY, bold=True, align=PP_ALIGN.LEFT)
ar(56 + BW_, 290, 326, 290)
t((56 + BW_ + 300) / 2, 276, 70, "出荷指示", 9, SECONDARY)
ln(562, 290, 606, 290)
ln(606, 290, 606, 214)
ar(606, 214, KX_ - 2, 214)
t(790, 202, 240, "ブランド名義で出荷", 10, SECONDARY)
# レーン②
CX_ = 590 + (KX_ - 590 - 220) / 2
t(CX_, 300, 300, "② 消化仕入れ", 12, SECONDARY, bold=True, align=PP_ALIGN.LEFT)
t(CX_, 316, 300, "（当社チャネルを含めた複数チャネルで販売する）", 10.5, SECONDARY, bold=True, align=PP_ALIGN.LEFT)
ar(56 + BW_, 398, 312, 398)
t((56 + BW_ + 300) / 2, 386, 70, "預託", 9.5, SECONDARY)
ar(298, 440, 56 + BW_ + 2, 440, SECONDARY, dash=True)
t((56 + BW_ + 300) / 2, 452, 70, "売れた分の", 9, SECONDARY)
t((56 + BW_ + 300) / 2, 463, 70, "仕入代金", 9, SECONDARY)
CH = [("アンドフラワー", "当社EC・ギフトセットの主販路", True),
      ("LINEギフト", "カジュアルギフト・住所不要", False),
      ("Amazon", "当社出品・当社から出荷", False),
      ("楽天", "当社出店・ギフト需要（母の日など）", False)]
CY0, CS, CHH, CW_ = 332, 37, 33, 220
# Domuz の右端(590)とお客様の左端(KX_)の間で、チャネル群の左右の余白を同じにする
LX_, RX_ = CX_ - 18, CX_ + CW_ + 12
ln(562, 419, LX_, 419)
ln(LX_, CY0 + CHH / 2, LX_, CY0 + 3 * CS + CHH / 2)
t((562 + LX_) / 2, 408, 60, "出品", 9.5, SECONDARY)
for i, (name, desc, af) in enumerate(CH):
    cy_ = CY0 + i * CS
    ar(LX_, cy_ + CHH / 2, CX_ - 2, cy_ + CHH / 2)
    box(CX_, cy_, CW_, CHH, Z_PALE if af else WHITE, FLOWER if af else BORDER_LIGHT, 1.25 if af else 1.0)
    t(CX_ + 10, cy_ + 11, CW_ - 20, name, 11, FLOWER if af else MOSS, bold=True, align=PP_ALIGN.LEFT, en=(name == "Amazon"))
    t(CX_ + 10, cy_ + 24, CW_ - 20, desc, 8.5, SECONDARY, align=PP_ALIGN.LEFT)
    ln(CX_ + CW_, cy_ + CHH / 2, RX_, cy_ + CHH / 2)
ln(RX_, CY0 + CHH / 2, RX_, CY0 + 3 * CS + CHH / 2)
ar(RX_, 406, KX_ - 2, 406)
t((RX_ + KX_) / 2, 394, 60, "購入", 9.5, SECONDARY)
# 下段：1件あたりの粗利の比較（ドロップシッピング・消化仕入れは販売モデル、発送代行は倉庫としてのメニュー別の粗利率）
hline(s, 56, 492, 1016)


def mini_table(x, y, col_w, header, rows, bold_rows=(), size=12.5, row_h=27, right_cols=None):
    xs = [x]
    for cw_ in col_w[:-1]:
        xs.append(xs[-1] + cw_)
    w_ = sum(col_w)
    rc = set(range(1, len(col_w))) if right_cols is None else set(right_cols)
    for j, hd in enumerate(header):
        text(s, xs[j], y, col_w[j], 20, hd, size=11.5, color=SECONDARY, bold=True, spacing=1.0,
             align=PP_ALIGN.RIGHT if j in rc else PP_ALIGN.LEFT)
    hline(s, x, y + 24, w_, MOSS, 1.25)
    y += 30
    for i, row in enumerate(rows):
        b = i in bold_rows
        for j, v in enumerate(row):
            text(s, xs[j], y, col_w[j], row_h - 4, v, size=size - 0.5 if j == 0 else size, bold=b, spacing=1.0,
                 anchor=MSO_ANCHOR.MIDDLE, align=PP_ALIGN.RIGHT if j in rc else PP_ALIGN.LEFT,
                 color=SECONDARY if (j not in rc and j > 0) else (MOSS if j == 0 or v != "—" else MUTED), en=(j in rc))
        y += row_h
        hline(s, x, y - 2, w_)
    return y


P_ = MODEL_EX["price"]
b_cost = P_ * MODEL_EX["rate_shoka"]
b_gp = P_ - b_cost - MODEL_EX["pack"]
k_cost = [P_ * r for r in MODEL_EX["rate_buy"]]            # 買取仕入れ（掛率の下限・上限）
k_gp = [P_ - c - MODEL_EX["pack"] for c in k_cost]
text(s, 56, 504, 1016, 24, "1件あたりの当社の粗利：3つのモデルの比較（試算）", size=15, bold=True)
text(s, 56, 528, 1016, 44, [
    f"消化仕入れ：預かり在庫から売れた分だけ仕入れ、当社が出荷（掛率{MODEL_EX['rate_shoka'] * 100:.0f}%）　／　"
    f"買取仕入れ：当社が買い取って在庫を持ち、販売・出荷（掛率{MODEL_EX['rate_buy'][0] * 100:.0f}〜{MODEL_EX['rate_buy'][1] * 100:.0f}%、在庫リスクは当社）",
    "発送代行：ブランドが販売し、当社は倉庫として保管・発送・入庫・バンドル加工などの料金をいただく",
], size=10.5, color=SECONDARY, spacing=1.3)
TY_ = 568
RH_ = 27
mini_table(56, TY_, [110, 140, 180], ["", "消化仕入れ", "買取仕入れ"], [
    ["売上（上代）", f"{P_:,}円", f"{P_:,}円"],
    ["掛率", f"{MODEL_EX['rate_shoka'] * 100:.0f}%", f"{MODEL_EX['rate_buy'][0] * 100:.0f}〜{MODEL_EX['rate_buy'][1] * 100:.0f}%"],
    ["仕入", f"{b_cost:,.0f}円", f"{k_cost[0]:,.0f}〜{k_cost[1]:,.0f}円"],
    ["梱包・出荷", f"{MODEL_EX['pack']}円", f"{MODEL_EX['pack']}円"],
    ["粗利", f"{b_gp:,.0f}円", f"{k_gp[1]:,.0f}〜{k_gp[0]:,.0f}円"],
    ["粗利率", f"{b_gp / P_ * 100:.0f}%", f"{k_gp[1] / P_ * 100:.0f}〜{k_gp[0] / P_ * 100:.0f}%"],
], bold_rows=(4, 5), row_h=RH_)
vline(s, 516, TY_, 30 + 6 * RH_, BORDER_LIGHT, 1.25)
G_ = FF_GP_RATE
mini_table(540, TY_, [176, 276, 80], ["発送代行（倉庫として）", "内容", "粗利率"], [
    ["保管", "預かり在庫の月額保管（パレット単位）", f"{G_['storage'] * 100:.0f}%"],
    ["発送代行", "ピッキング・梱包・発送（1件ごと）", f"{G_['ship'] * 100:.0f}%"],
    ["入庫", "検品・棚入れ（入庫1回ごと）", f"{G_['inbound'] * 100:.0f}%"],
    ["花のバンドル", "当社の花とのセット化（ブランド商品＋花）", f"{G_['bundle'][0] * 100:.0f}〜{G_['bundle'][1] * 100:.0f}%"],
    ["その他高付加価値オプション", "ラッピング・メッセージカード・のし等", f"{G_['option'] * 100:.0f}%"],
], bold_rows=(3, 4), row_h=RH_, right_cols=(2,))
text(s, 56, TY_ + 30 + 6 * RH_ + 8, 1016, 30, [
    f"消化仕入れ・買取仕入れは上代{P_:,}円の商品を1件売ったときの試算。梱包・出荷{MODEL_EX['pack']}円は当社の作業・資材。広告費・決済手数料は含まず、送料はお客様負担",
    f"発送代行は料金表が未定のため粗利率のみ。発送代行・入庫は事業計画の原価率{FF_FEE['cost_rate'] * 100:.0f}%、保管・花のバンドル・オプションは当社の見立て",
], size=9.5, color=SECONDARY, spacing=1.3)

# ---------------------------------------------------------------- 5c. 中長期の事業モデル②：ハナイチ経済圏構想
s = page("中長期の事業モデル②：ハナイチ経済圏構想", accent=HANA)
message(s, "仕入れEC・アプリの接点が増えるほど各事業が強くなる。このシナジーの輪がハナイチ経済圏")
TAG_COL = {"現在": (HANA, MOSS), "2027年": (HANA_LIGHT, MOSS), "中長期": (PALE, SECONDARY)}


def hub_node(x, y, w, h, title, lines, tag, fill=WHITE, line=BORDER_LIGHT, weight=1.5, title_size=15, body_size=12):
    rect(s, x, y, w, h, fill, line=line, weight=weight)
    tfill, fg = TAG_COL[tag]
    rect(s, x + w - 64, y + 12, 54, 20, tfill, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    text(s, x + w - 64, y + 12, 54, 20, tag, size=10, bold=True, color=fg, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, spacing=1.0)
    text(s, x + 16, y + 10, w - 82, 28, title, size=title_size, bold=True, spacing=1.1)
    text(s, x + 16, y + 42 + (title_size - 15), w - 32, h - 46, lines, size=body_size, color=MOSS, spacing=1.35)


def hana_logo():
    """アプリ画像の白いロゴ部分を切り出し、角に残る黄色を白に塗る。"""
    from PIL import Image
    im = Image.open(os.path.join(ASSETS, "app_01.png")).convert("RGB").crop((98, 125, 419, 236))
    w_, h_ = im.size
    pxl = im.load()
    for yy_ in range(h_):
        for xx_ in range(w_):
            if min(xx_, w_ - 1 - xx_) < 40 and min(yy_, h_ - 1 - yy_) < 40:
                r, g, b = pxl[xx_, yy_]
                if r > 200 and g > 140 and b < 140:
                    pxl[xx_, yy_] = (255, 255, 255)
    d = os.path.join(HERE, "out", "img")
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, "hana_logo.png")
    im.save(p)
    return p


# 全体を囲む枠＝ハナイチ経済圏
FX, FY, FW, FH = 44, 178, 1040, 502
fr = rect(s, FX, FY, FW, FH, None, line=HANA, weight=2.5, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
fr.adjustments[0] = 0.04
LW_, LH_ = 200, 200 * 111 / 321
rect(s, 56, 178 - LH_ / 2 - 4, 410, LH_ + 8, WHITE)
img(s, hana_logo(), 60, 178 - LH_ / 2, LW_, LH_)
text(s, 270, 164, 200, 28, "ハナイチ経済圏", size=18, bold=True, color=HANA_DARK, spacing=1.0)
NW, NH = 250, 108
LXN, RXN, HXN = 64, 814, 439
TYN, BYN = 190, 560          # 上下のノード（人材・メディア）。ハブとの間隔が上下で等しくなるように
LY1, LY2 = 296, 496
HY_ = 375
# ハブ（仕入れEC・アプリ）は中心を同じにして、ほかのノードより一回り大きく
HW_, HH_ = 290, 124
HXN, HY_ = HXN - (HW_ - NW) / 2, HY_ - (HH_ - NH) / 2
hub_node(HXN, HY_, HW_, HH_, "仕入れEC・アプリ", ["毎週の花材を5本から最短翌日で届ける", "12月にアプリを出し、注文頻度を上げる"], "現在",
         fill=HANA_LIGHT, line=HANA, weight=2.0, title_size=17, body_size=13)
HXN = 439
NODES = [
    (HXN, TYN, "人材紹介・人材派遣", ["母の日や繁忙期のフローリストの派遣、", "花屋の経営人材の紹介"], "中長期"),
    (LXN, LY1, "生産・輸入事業者", ["産地・海外からの直接仕入れで、", "鮮度と原価の両方を改善する"], "中長期"),
    (LXN, LY2, "卸事業者", ["市場・卸の仕入れをハナイチに集約し、", "品揃えと価格の交渉力を高める"], "中長期"),
    (RXN, LY1, "小売店・教室（顧客）", ["花屋・華道/アレンジ教室が仕入れる", "教室が生徒を募集できるサイトを提供"], "2027年"),
    (RXN, LY2, "AFからの制作委託", ["スタンド花・お祝い花の制作と配送を", "ハナイチの小売店に委託し、仕事を流す"], "2027年"),
    (HXN, BYN, "特化型メディア", ["花き業界向けの情報・相場・教室の紹介", "仕入れ以外の接点で業界の入口になる"], "中長期"),
]
for x, y, t_, ls, tag in NODES:
    hub_node(x, y, NW, NH, t_, ls, tag)
img(s, os.path.join(ASSETS, "af_logo.png"), RXN + NW - 16 - 104, LY2 + NH - 10 - 104 * 338 / 2578, 104, 104 * 338 / 2578,
    crop=(0, 1341, 2578, 1679))
# 矢印はすべて仕入れEC・アプリから各事業へ
AC = HANA_DARK
HR, HL, HB = HXN - (HW_ - NW) / 2 + HW_, HXN - (HW_ - NW) / 2, HY_ + HH_
arrow(s, HL, HY_ + 12, LXN + NW, HY_ + 12, color=AC, weight=2.0)
text(s, LXN + NW + 4, HY_ - 24, HL - LXN - NW - 8, 34, ["仕入れ量の増加で", "交渉力が上がる"], size=11, color=SECONDARY,
     align=PP_ALIGN.CENTER, spacing=1.3)
arrow(s, HL, HB - 10, LXN + NW, LY2 + 20, color=AC, weight=2.0)
text(s, LXN + NW + 4, LY2 + 26, HL - LXN - NW - 8, 34, ["仕入れの増加で", "仕入れを集約"], size=11, color=SECONDARY,
     align=PP_ALIGN.CENTER, spacing=1.3)
arrow(s, HR, HY_ + 12, RXN, HY_ + 12, color=AC, weight=2.0)
text(s, HR + 4, HY_ - 44, RXN - HR - 8, 52, ["ハナイチ", "ユーザーに", "教室の集客"], size=11, color=SECONDARY,
     align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.BOTTOM, spacing=1.3)
arrow(s, HR, HB - 10, RXN, LY2 + 20, color=AC, weight=2.0)
text(s, HR + 4, LY2 + 26, RXN - HR - 8, 52, ["ハナイチ", "ユーザーに", "制作・配送を委託"], size=11, color=SECONDARY,
     align=PP_ALIGN.CENTER, spacing=1.3)
MX = HXN + NW / 2
arrow(s, MX - 14, HB, MX - 14, BYN, color=AC, weight=2.0)
text(s, MX - 14 - 164, HB + 10, 156, 34, ["情報発信・", "業界の入口"], size=11, color=SECONDARY, align=PP_ALIGN.RIGHT, spacing=1.3)
arrow(s, MX + 14, BYN, MX + 14, HB, color=AC, weight=2.0)
arrow(s, MX, HY_, MX, TYN + NH, color=AC, weight=2.0)
text(s, MX + 8, TYN + NH + 4, 200, 30, ["ハナイチユーザーに", "人材を紹介・派遣"], size=11, color=SECONDARY, spacing=1.3)
text(s, MX + 14 + 8, HB + 10, 160, 34, ["日々の閲覧から", "仕入れECへ送客"], size=11, color=SECONDARY, spacing=1.3)
text(s, 56, 692, 1016, 56, [
    "仕入れEC・アプリの接点が増えるほど、制作委託・教室の集客・人材の派遣・メディアの送客・仕入れの集約と交渉力が強まる。",
    "事業同士がシナジーを生むこの全体をハナイチ経済圏と捉え、現在の仕入れECから2027年・中長期へ広げる。",
], size=15, bold=True, spacing=1.45)
footnote(s, "※ 構想段階で、時期・順序は検討中")

# ---------------------------------------------------------------- 7. 座組のポイント
s = page("ギフト倉庫×消化仕入れ：双方のメリットと決めること",
         "イネイブラーを卸・代理出荷で終わらせず、ブランド商品を含むギフトECへ広げるための座組")
COLS = [
    ("ブランドにとって", LIGHT, [
        "倉庫・出荷代行を任せられる（在庫管理の手間が減る）",
        "預けた在庫がそのままアンドフラワー・LINEギフト・Amazon・楽天の販路になる",
        "買取ではないので、売れ残りリスクを当社に移さずに始められる"]),
    ("当社にとって", MOSS, [
        "仕入資金を寝かせずにギフトの品揃えを広げられる",
        "花×ブランド商品のセットで客単価と選択肢を増やせる",
        "倉庫フィーと販売マージンの2本で収益化できる"]),
    ("決めること", FLOWER, [
        "仕入率（掛け率）と精算サイクル、返品条件",
        "倉庫・ギフト加工費の料金表（保管・ピッキング・ラッピング）",
        "各モールでの出品名義・価格統制（ブランドの希望小売価格との整合）"]),
]
cx, cw_ = 56, 320
for i, (head, col, items) in enumerate(COLS):
    x = cx + i * (cw_ + 28)
    rect(s, x, 170, cw_, 6, col)
    text(s, x, 192, cw_, 34, head, size=22, bold=True, color=col if col != MOSS else MOSS)
    bullets(s, x, 240, cw_, items, size=15, gap=14, color=col)
hline(s, 56, 520, 1016)
text(s, 56, 546, 1016, 120, [
    "ブランドの商品は当社ギフト倉庫で預かり、同じ在庫から①ブランド自社ECの出荷代行と、",
    "②消化仕入れでの当社チャネル販売（アンドフラワーのギフトセット、LINEギフト、Amazon、楽天）の2つの流れが出ていく。",
    "ブランドは倉庫と販路を同時に得て、当社はギフトの品揃えが増える。10月資料の「イネイブラー商品を自社ECでも販売」を、座組として具体化したもの。",
], size=16, bold=True, spacing=1.55)
footnote(s, "※ 在庫の持ち方は、イネイブラーは取引先からの委託在庫、自社EC・モールでは消化仕入れ（売れた分を仕入計上し月次精算）とする運用を想定")

os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
save(out)
