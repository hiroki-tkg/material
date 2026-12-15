"""株主報告資料 2026年11月 — Domuz デザインシステム「発表スライド」型で .pptx を生成する。

    python3 build_deck.py out/shareholder_2026_11.pptx
    bash <skill>/scripts/render.sh out/shareholder_2026_11.pptx "株主報告資料 2026年11月" "2026.12.15 株式会社Domuz"

10月資料（Google スライド）と同じページ構成で、数字は試算表・管理画面から更新。
座組図（ギフト倉庫×消化仕入れ）を2ページ追加。
"""
import glob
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


def bullets(s, x, y, w, items, size=15, gap=10, color=None, line_h=None):
    """■ 付きの箇条書き。長い行は自動で折り返す（高さは文字数から見積もる）。"""
    color = color or T.accent
    cw = max(1, int((w - 16) / (size * 1.12)))  # 1行に入る全角文字数の目安（字間ぶん控えめに）
    for it in items:
        vis = sum(1.0 if ord(ch) > 0x7F else 0.55 for ch in it)
        n = max(1, int(vis / cw) + 1)
        h = line_h or int(size * 1.6)
        rect(s, x, y + size * 0.45, 7, 7, color)
        text(s, x + 16, y, w - 16, h * n, it, size=size, spacing=1.45)
        y += h * n + gap
    return y


def hatched(s, x, y, w, h, color, line=None):
    """斜線の網掛け（観測中・見込みの棒に使う）。"""
    sh = rect(s, x, y, w, h, WHITE, line=line, dash=True, weight=1.0)
    sh.fill.patterned()
    sh.fill.pattern = MSO_PATTERN.WIDE_UPWARD_DIAGONAL
    sh.fill.fore_color.rgb = color
    sh.fill.back_color.rgb = WHITE
    return sh


def topic_columns(s, cols, y0=160, gap=28, head_size=19, body_size=13.5):
    """3列のトピック。cols: [(見出し, 色, [本文...], 補足 or None)]。"""
    n = len(cols)
    cw_ = (1016 - gap * (n - 1)) / n
    for i, (head, col, items, note) in enumerate(cols):
        x = 56 + i * (cw_ + gap)
        rect(s, x, y0, cw_, 5, col)
        rect(s, x, y0 + 20, 26, 26, col, shape=MSO_SHAPE.OVAL)
        text(s, x, y0 + 20, 26, 26, str(i + 1), size=13, bold=True, color=WHITE, align=PP_ALIGN.CENTER,
             anchor=MSO_ANCHOR.MIDDLE, en=True, spacing=1.0)
        text(s, x + 36, y0 + 14, cw_ - 36, 60, head, size=head_size, bold=True, spacing=1.25)
        yy = bullets(s, x, y0 + 86, cw_, items, size=body_size, gap=10, color=col)
        if note:
            text(s, x, yy + 6, cw_, 60, note, size=11.5, color=MUTED, spacing=1.4)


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
for i, yy in enumerate((40, 220, 400, 580)):
    text(s, 20, yy, 1100, 220, "Domuz", size=230, color=RGBColor(0xEE, 0xEE, 0xEE), bold=True, en=True, spacing=1.0)
text(s, 64, 240, 1000, 130, "2026年11月", size=96, bold=True, color=RGBColor(0x11, 0x11, 0x11), align=PP_ALIGN.CENTER, spacing=1.0)
text(s, 64, 410, 1000, 90, "株主報告資料", size=56, bold=True, color=RGBColor(0x11, 0x11, 0x11), align=PP_ALIGN.CENTER, spacing=1.0, letter=8)
text(s, 64, 760, 1000, 40, MEETING_DATE, size=22, color=RGBColor(0x11, 0x11, 0x11), align=PP_ALIGN.CENTER, en=True, spacing=1.0)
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
    ch = pct(ly, now)
    text(s, x, 274, 300, 20, "昨年対比", size=12, color=SECONDARY)
    text(s, x, 292, 300, 36, ch, size=28, bold=True, en=True, color=STRONG if ch.startswith("▲") else T.accent, spacing=1.0)
    text(s, x, 334, 400, 22, f"昨年11月　{ly:.1f} → {now:.1f}", size=12, color=SECONDARY)


kpi_block(56, "売上高", S_NOW, S_LY, S_NOW)
vline(s, 548, 152, 206)
kpi_block(576, "限界利益", M_NOW, M_LY, M_NOW)
hline(s, 56, 372, 1016)

TOPICS = [
    (f"ハナイチは注文{h_now[1] + h_now[2]}件・2回目以降購入者{rc_now}人（{times(rc_ly, rc_now)}）。粗利率の改善が課題",
     [f"注文は昨年11月{h_ly[1] + h_ly[2]}件 → 今年{h_now[1] + h_now[2]}件（{times(h_ly[1] + h_ly[2], h_now[1] + h_now[2])}）、"
      f"2回目以降購入者は{rc_ly}人 → {rc_now}人（{times(rc_ly, rc_now)}）、生花を含む注文の売上は"
      f"{HANA_FLOWER_SALES['2025-11'] / 1e6:.1f} → {HANA_FLOWER_SALES['2026-11'] / 1e6:.1f}百万円。",
      f"一方で粗利率は{HANA_GP_RATE_NOV:.0f}%台と低く、売上構成に占める比率が上がったことと、賞味期限のある商材の棚卸在庫の一括償却が、"
      "11月のボトムラインを押し下げました。仕入・ロス・OPの見直しで粗利率を上げにいきます。"]),
    (f"イネイブラーは11月予算比{ENABLER_NOV['budget_rate']:.0f}%。生花プラグイン3件が12月に順次ローンチ",
     [f"11月は売上{ENABLER_NOV['sales'] / 1e6:.2f}百万円（予算比{ENABLER_NOV['budget_rate']:.0f}%）・限界利益"
      f"{ENABLER_NOV['mp'] / 1e6:.2f}百万円（{ENABLER_NOV['mp_budget_rate']:.0f}%）。SILK THE RICH（12/10）・HAKUBA CRAFT（12/11）・"
      "Color Your Life（12/15）の生花セット販売が始まりました。",
      "ギフティ様経由の日立ビルシステム様（1万件・14.5百万円）は12月納品、TENTIAL様は500セット軸で数量を詰めています。"
      f"進行中は{ENABLER_ACTIVE}件（商談・交渉{ENABLER_NEGO}、受注・制作中{ENABLER_WON}）。"]),
    (f"AFは売上{af_n['sales'] / 1e6:.1f}百万円（前月比{pct(af_o['sales'], af_n['sales'])}）。カインズとはECOPOTS卸の口座開設が完了",
     [f"10月の値下げを継続し、注文数は{af_o['orders']:,} → {af_n['orders']:,}件（{pct(af_o['orders'], af_n['orders'])}）。"
      f"広告費も積んだため広告費込み限界利益は{af_net_o:.1f} → {af_net_n:.1f}百万円（{pct(af_net_o, af_net_n)}）で、12月はクリスマス・年末需要で回収します。",
      "カインズ様は12/4に口座開設が完了し、来春の店舗展開に向けて棚割シミュレーションとPoC提案を進めています。"]),
]
y = 392
for head, body in TOPICS:
    text(s, 56, y, 1016, 30, head, size=20, bold=True, color=T.accent)
    y += 34
    for ln_ in body:
        vis = sum(1.0 if ord(ch) > 0x7F else 0.55 for ch in ln_)
        n = max(1, int(vis / 63) + 1)
        text(s, 56, y, 1016, 24 * n, ln_, size=14.5, spacing=1.45)
        y += 23 * n
    y += 12

# ---------------------------------------------------------------- 3. AF
af_s = AF["2026-09"]
af_net_s = (af_s["mp"] - AF_AD["2026-09"]) / 1e6
s = page(f"AF：売上は前月比{pct(af_o['sales'], af_n['sales'])[:-3]}%、件数{pct(af_o['orders'], af_n['orders'])[:-3]}%",
         accent=FLOWER)
message(s, f"広告費込み限界利益は{af_net_n:.1f}百万円（前月比{pct(af_net_o, af_net_n)}）。広告費を積んで件数を取りにいった月")
rate_s, rate_o, rate_n = (AF[k]["mp"] / AF[k]["sales"] * 100 for k in ("2026-09", "2026-10", "2026-11"))
nrate_s, nrate_o, nrate_n = (v * 1e6 / AF[k]["sales"] * 100 for v, k in ((af_net_s, "2026-09"), (af_net_o, "2026-10"), (af_net_n, "2026-11")))
kpi_table(s, 56, 160, 500, ["AF 自社EC", "9月", "10月", "11月", "前月比"], [
    ["売上（百万円）", f"{af_s['sales'] / 1e6:.1f}", f"{af_o['sales'] / 1e6:.1f}", f"{af_n['sales'] / 1e6:.1f}", pct(af_o["sales"], af_n["sales"])],
    ["注文数", f"{af_s['orders']:,}", f"{af_o['orders']:,}", f"{af_n['orders']:,}", pct(af_o["orders"], af_n["orders"])],
    ["客単価", f"{af_s['aov']:,}円", f"{af_o['aov']:,}円", f"{af_n['aov']:,}円", pct(af_o["aov"], af_n["aov"])],
    ["広告費（百万円）", f"{AF_AD['2026-09'] / 1e6:.1f}", f"{AF_AD['2026-10'] / 1e6:.1f}", f"{AF_AD['2026-11'] / 1e6:.1f}", pct(AF_AD["2026-10"], AF_AD["2026-11"])],
    ["限界利益", f"{af_s['mp'] / 1e6:.1f}", f"{af_o['mp'] / 1e6:.1f}", f"{af_n['mp'] / 1e6:.1f}", pct(af_o["mp"], af_n["mp"])],
    ["　限界利益率", f"{rate_s:.0f}%", f"{rate_o:.0f}%", f"{rate_n:.0f}%", pt_(rate_o, rate_n)],
    ["広告費込み限界利益", f"{af_net_s:.1f}", f"{af_net_o:.1f}", f"{af_net_n:.1f}", pct(af_net_o, af_net_n)],
    ["　同率", f"{nrate_s:.0f}%", f"{nrate_o:.0f}%", f"{nrate_n:.0f}%", pt_(nrate_o, nrate_n)],
], col_w=[176, 76, 76, 76, 96], bold_rows=(6,), row_h=36)
vline(s, 572, 160, 460)
rect(s, 596, 160, 476, 5, FLOWER)
text(s, 596, 182, 476, 30, "11月に行ったこと", size=18, bold=True)
y = bullets(s, 596, 218, 476, [
    "10/16の値下げ（8商品群を10〜20%）を継続し、効果を検証。件数は2か月連続で2桁成長",
    "商品写真の差し替えと商品ページ改善のテストを継続",
    "クリスマスに向けてギフティ様×スターバックス企画を準備",
    f"広告費は{AF_AD['2026-10'] / 1e6:.1f} → {AF_AD['2026-11'] / 1e6:.1f}百万円に増額（限界利益率は{rate_o:.0f}→{rate_n:.0f}%）",
], size=13, gap=7, color=FLOWER)
text(s, 596, y + 6, 476, 26, "オペレーションの改善", size=15, bold=True, color=FLOWER)
bullets(s, 596, y + 36, 476, [
    "商品オプションの設定方法を変更。花束・スタンド花・胡蝶蘭はボタンを押した時点でカートに入れ、オプションはシートで後から足す形に",
    "ステップメール（購入後CRM）を植物・花それぞれで再設計し、配信を進めた",
    "Amazonで生花の販売を開始、生花の即日発送数を現場のQRから調整できる運用に",
], size=13, gap=7, color=FLOWER)
text(s, 56, 650, 1016, 90, [
    "件数は伸びたが、広告費の増加と限界利益率の低下で広告費込み限界利益は前月を下回った。",
    "12月はクリスマス・年末、1月は成人の日で、価格・写真の適正化とCRMで広告費込み限界利益率を戻していく。",
], size=16, bold=True, spacing=1.5)
footnote(s, "※ AF自社EC（モールは含まない）、注文日ベース・税抜・送料込み。客単価は税抜。広告費は配信日ベースの花カテゴリ（管理画面）。前月比は10月→11月")

# ---------------------------------------------------------------- 3b. AF トピック
s = page("AF：スタンド花の導線変更と、クリスマス・成人式企画", accent=FLOWER)
message(s, "法人需要の大きいスタンド花は迷わず買える導線に。12月・1月の季節需要は専用商品と特集で取りにいく")
topic_columns(s, [
    ("スタンド花の購入導線（UI）を変更", FLOWER, [
        "発送希望日が未選択のままカートに進んだときのポップアップ警告をやめ、赤字の案内を出して入力欄まで自動で移動する形に",
        "花束・スタンド花・胡蝶蘭のオプション（立札・札名など）をシート形式に変更。ボタンを押した時点でカートに入り、オプションは後から足せる",
        "開店祝いページを「種類」と「予算（〜1万／〜1.5万／〜2万／〜3万円）」から探せる構成に",
        "イベント会社など複数本をまとめて贈る法人向けに「スタンド花おまとめ」の受付を開始",
    ], "※ 制作はハナイチの小売店ネットワークへの外注を12月から開始（次ページ以降）"),
    ("クリスマス向け", FLOWER, [
        "クリスマス特集ページとコレクションを11月上旬に公開し、商品ページにも季節演出を追加",
        "バラ特集への導線バナー、クリスマス向けメルマガ配信で既存顧客に訴求",
        "ギフティ様×スターバックス企画をクリスマスに合わせて準備",
    ], "※ 12月のAF売上は前年を上回るペース（12/13時点）"),
    ("成人式向け", FLOWER, [
        f"振袖の色に合わせて選べる5色×2サイズの「フラワーバルーンブーケ」を{SEIJIN_BOUQUET['start']}に発売。"
        f"「20」の数字バルーンをオプションで追加できる",
        f"発売2週間（{SEIJIN_BOUQUET['asof']}時点）で{SEIJIN_BOUQUET['orders']}件・{SEIJIN_BOUQUET['sales'] / 1e3:.0f}千円を受注",
        "成人の日特集ページを検索対応で作り直し（タイトル・FAQ・商品のパンくず）。検索は成人の日前週がピーク",
        "バルーンは約200個分の資材を確保。花材はハナイチと共同仕入れを検討",
    ], "※ 2027年の成人の日は1月11日（月・祝）"),
])
footnote(s, "※ 購入導線の変更は11〜12月に順次リリース。成人式ブーケの受注は注文通知ベース（税込・送料等を含む、キャンセル未反映）")

# ---------------------------------------------------------------- 4. ハナイチ
s = page(f"ハナイチ：2回目以降購入者は{rc_ly}人→{rc_now}人（{times(rc_ly, rc_now)}）", accent=HANA)
message(s, f"11月は購入者{h_now[3]}人（新規{h_now[1]}・2回目以降{rc_now}）。"
           f"生花を含む注文の売上は{times(HANA_FLOWER_SALES['2025-11'], HANA_FLOWER_SALES['2026-11'])}の{HANA_FLOWER_SALES['2026-11'] / 1e6:.1f}百万円")
text(s, 56, 160, 480, 24, "購入者数（新規・2回目以降）と2回目以降の割合　2025年11月〜", size=13, bold=True, color=SECONDARY)
legend(s, 56, 186, [("新規購入者", HANA_LIGHT), ("2回目以降購入者", HANA)])
legend(s, 250, 186, [("2回目以降の割合（右軸）", HANA_DARK)], line=True)
labels = []
for ym, *_ in HANA_MONTHLY:
    yy, mm = ym.split("-")
    labels.append(f"{yy[2:]}年\n{int(mm)}月" if ym in ("2025-11", "2026-01") else f"{int(mm)}月")
first = [r[1] for r in HANA_MONTHLY]
repc = [HANA_REPEAT_CUST[r[0]] for r in HANA_MONTHLY]
tot = [a + b for a, b in zip(first, repc)]
rate = [b / t * 100 for b, t in zip(repc, tot)]
ax = bar_chart(s, 40, 212, 500, 330, labels, [("新規", first), ("2回目以降", repc)], stacked=True,
               colors=[HANA_LIGHT, HANA], vmax=1100, ticks=(0, 200, 400, 600))
for i in (0, len(tot) - 1):
    text(s, ax.x(i) - 30, ax.yv(tot[i]) - 18, 60, 16, f"{repc[i]}人", size=10, bold=True, color=HANA_DARK, align=PP_ALIGN.CENTER, en=True)
ry = ax.yv2(50)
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
NOV_NEXT_EST = 18.0  # 11月コホートの翌月（12月）は観測途中。見込み18%を網掛けで示す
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
hatched(s, hx, ax.yv(NOV_NEXT_EST), bw_ - 3, ax.base - ax.yv(NOV_NEXT_EST), HANA, line=HANA_DARK)
text(s, hx - 14, ax.yv(NOV_NEXT_EST) - 30, bw_ + 28, 30, [f"{NOV_NEXT_EST:.0f}%", "観測中"], size=8.5, bold=True, color=HANA_DARK,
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
    f"11月の新規購入者（{c_nov[1]}人）の翌月リピートは観測途中（網掛けは{NOV_NEXT_EST:.0f}%の見込み）。来月の資料で確定値を報告する。",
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
    ], None),
    ("スタンド花の注文を小売店へ本格的に流す", HANA_DARK, [
        "アンドフラワーで受けるスタンド花・お祝い花の制作を、ハナイチの顧客である全国の花屋（小売店）に本格的に委託し始める",
        "自社拠点の制作負荷を下げ、お届け地域と即日対応の幅を広げる。小売店には花材の仕入れに加えて制作の仕事が入る",
        "仕入れ（ハナイチ）と制作委託（スタンド花）の両方で小売店とつながり、取引の頻度と単価を上げる",
    ], "※ 12月から花拠点の体制見直しと合わせて外注を開始"),
    ("教室が生徒を募集できるサイトを作れる機能", HANA_DARK, [
        "ハナイチの顧客には華道・フラワーアレンジ教室の先生が多く、レッスンの花材として毎週仕入れている",
        "教室自体が生徒を募集できるサイト（レッスン紹介・申込ページ）を、ハナイチ上で作れる機能を開発する",
        "教室の集客を支援することで仕入れ量と定着率を上げ、将来は生徒側の花材購入にもつなげる",
    ], "※ 仕様・時期は検討中"),
])
footnote(s, "※ アプリのリリース日は公開手続きの完了後に確定。キャンペーンの対象者数は12/9時点")

# ---------------------------------------------------------------- 5. イネイブラー 案件
s = page(f"イネイブラー：11月は予算比{ENABLER_NOV['budget_rate']:.0f}%、生花3件が開始")
text(s, 56, 104, 1016, 36,
     f"進行中{ENABLER_ACTIVE}件（商談・交渉{ENABLER_NEGO}、受注・制作中{ENABLER_WON}）。11月は売上{ENABLER_NOV['sales'] / 1e6:.2f}・"
     f"限界利益{ENABLER_NOV['mp'] / 1e6:.2f}百万円。日立ビルシステム様1万件は12月納品", size=17, color=SECONDARY)
DEALS = [
    ("日立ビルシステム", "プリ卸", "1万件、14.5百万円（ギフティ様経由）", "12/16に2,000個・12/22に8,800個の送り先連絡、12/25着", True),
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
            f"制作中{ENABLER_STATUS['制作中']}。継続取引{ENABLER_STATUS['継続中']}件・納品済み{ENABLER_STATUS['納品済み']}件は含まない。"
            f"11月の売上・限界利益はKPI管理表（予算比{ENABLER_NOV['budget_rate']:.1f}%／{ENABLER_NOV['mp_budget_rate']:.1f}%）。金額は税抜")

# ---------------------------------------------------------------- 6. 座組図
s = page("ギフト倉庫×消化仕入れの座組")
text(s, 56, 104, 1016, 36, "ブランド商品を当社倉庫で預かり、所有権はブランドのまま（消化仕入れ）アンドフラワー・LINEギフト・Amazon・楽天でも売る",
     size=16, color=SECONDARY)
SC = 0.82
OX, OY = 72, 150
TINT = RGBColor(0xE5, 0xFB, 0xF5)
SOFT = RGBColor(0xF3, 0xF6, 0xF6)
PINK_TINT = RGBColor(0xFD, 0xED, 0xF0)


def X(v):
    return OX + v * SC


def Y(v):
    return OY + v * SC


def box(x, y, w, h, fill=WHITE, line=MOSS, weight=1.0, rounded=True):
    sh = rect(s, X(x), Y(y), w * SC, h * SC, fill, line=line, weight=weight,
              shape=MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE)
    if rounded:
        sh.adjustments[0] = 0.08
    return sh


def t(x, y, w, body, size=12, color=MOSS, bold=False, align=PP_ALIGN.CENTER, en=False):
    text(s, X(x), Y(y) - size * 0.75, w * SC, size * 1.5, body, size=size, color=color, bold=bold, align=align,
         anchor=MSO_ANCHOR.MIDDLE, spacing=1.0, en=en)


def ar(x1, y1, x2, y2, color=MOSS, dash=False):
    arrow(s, X(x1), Y(y1), X(x2), Y(y2), color=color, dash=dash)


def ln(x1, y1, x2, y2):
    if y1 == y2:
        hline(s, X(x1), Y(y1), (x2 - x1) * SC, MOSS, 1.25)
    else:
        vline(s, X(x1), Y(min(y1, y2)), abs(y2 - y1) * SC, MOSS, 1.25)


# ブランド
box(40, 90, 200, 330)
t(40, 112, 200, "ブランド", 14, bold=True)
t(40, 132, 200, "イネイブラー事業の接点ブランド", 10.5, SECONDARY)
box(58, 155, 164, 36, SOFT, BORDER_LIGHT)
t(58, 173, 164, "自社ECで受注", 12)
box(58, 307, 164, 36, SOFT, BORDER_LIGHT)
t(58, 325, 164, "商品を預託", 12)
t(40, 364, 200, "所有権はブランドのまま", 10.5, SECONDARY)
# Domuz ギフト倉庫
box(350, 40, 270, 490, TINT, LIGHT, 1.5)
t(350, 62, 270, "Domuz", 15, LIGHT, bold=True, en=True)
t(350, 84, 270, "ギフト倉庫（在庫管理・加工・出荷）", 13, bold=True)
box(370, 143, 230, 60)
t(370, 162, 230, "出荷代行", 13, bold=True)
t(370, 182, 230, "ピッキング・梱包・発送", 10.5, SECONDARY)
box(370, 290, 230, 70)
t(370, 308, 230, "預かり在庫", 13, bold=True)
t(370, 327, 230, "在庫管理・保管・入出庫", 10.5, SECONDARY)
t(370, 345, 230, "所有権：ブランド／管理：当社", 10, SECONDARY)
box(370, 410, 230, 80)
t(370, 430, 230, "ギフト商品化", 13, bold=True)
t(370, 450, 230, "当社の花とのセット・ラッピング", 10.5, SECONDARY)
t(370, 468, 230, "メッセージカード・のし", 10.5, SECONDARY)
ar(485, 290, 485, 206)
t(492, 250, 110, "同じ在庫から", 10, SECONDARY, align=PP_ALIGN.LEFT)
ar(485, 360, 485, 408)
t(492, 386, 110, "セット組み", 10, SECONDARY, align=PP_ALIGN.LEFT)
# レーン①
t(650, 126, 400, "① 倉庫として使ってもらう（在庫管理・出荷代行）", 12, SECONDARY, bold=True, align=PP_ALIGN.LEFT)
ar(240, 173, 367, 173)
t(244, 162, 120, "出荷指示", 10, SECONDARY)
ar(600, 173, 997, 173)
t(700, 162, 200, "ブランド名義で出荷", 10, SECONDARY)
box(1000, 143, 160, 60)
t(1000, 173, 160, "ブランドのお客様", 12)
# レーン②
t(650, 258, 400, "② 消化仕入れで当社チャネルからも売る", 12, SECONDARY, bold=True, align=PP_ALIGN.LEFT)
ar(240, 325, 367, 325)
t(244, 314, 120, "預託（在庫移管）", 10, SECONDARY)
ar(350, 395, 243, 395, SECONDARY, dash=True)
t(236, 410, 120, "売れた分の仕入代金", 10, SECONDARY)
ln(600, 450, 655, 450)
ln(655, 305, 655, 497)
for yy_ in (305, 369, 433, 497):
    ar(655, yy_, 688, yy_)
t(602, 464, 50, "出品", 10, SECONDARY)
box(690, 280, 250, 50, PINK_TINT, FLOWER, 1.5)
t(700, 295, 230, "アンドフラワー", 13, FLOWER, bold=True, align=PP_ALIGN.LEFT)
t(700, 317, 230, "当社の花 × ブランド商品のギフトセット", 10.5, SECONDARY, align=PP_ALIGN.LEFT)
box(690, 344, 250, 50)
t(700, 359, 230, "LINEギフト", 13, bold=True, align=PP_ALIGN.LEFT)
t(700, 381, 230, "カジュアルギフト・住所不要", 10.5, SECONDARY, align=PP_ALIGN.LEFT)
box(690, 408, 250, 50)
t(700, 423, 230, "Amazon", 13, bold=True, align=PP_ALIGN.LEFT, en=True)
t(700, 445, 230, "当社出品・当社倉庫から出荷", 10.5, SECONDARY, align=PP_ALIGN.LEFT)
box(690, 472, 250, 50)
t(700, 487, 230, "楽天", 13, bold=True, align=PP_ALIGN.LEFT)
t(700, 509, 230, "当社出店・ギフト需要（母の日など）", 10.5, SECONDARY, align=PP_ALIGN.LEFT)
for yy_ in (305, 369, 433, 497):
    ln(940, yy_, 970, yy_)
ln(970, 305, 970, 497)
ar(970, 400, 997, 400)
t(960, 388, 50, "購入", 10, SECONDARY)
box(1000, 340, 160, 120)
t(1000, 380, 160, "ギフトを贈る人", 13, bold=True)
t(1000, 400, 160, "↓ 当社がギフト仕様で出荷", 10, SECONDARY)
t(1000, 423, 160, "受け取る人", 13, bold=True)
# 消化仕入れの流れ
t(40, 566, 400, "消化仕入れの流れ（所有権とお金）", 12, SECONDARY, bold=True, align=PP_ALIGN.LEFT)
for i, (head, body) in enumerate([("預託", "在庫は当社倉庫へ、所有権はブランドに残る"),
                                  ("販売", "売れた時点で当社が仕入計上（売れ残りは返品可）"),
                                  ("精算", "月次で仕入代金を支払い／倉庫・加工費は別途")]):
    bx = 40 + i * 380
    box(bx, 582, 360, 58, SOFT, BORDER_LIGHT)
    rect(s, X(bx + 12), Y(598), 30 * SC, 26 * SC, T.accent, shape=MSO_SHAPE.OVAL)
    t(bx + 12, 611, 30, str(i + 1), 11, WHITE, bold=True, en=True)
    t(bx + 50, 601, 300, head, 12.5, bold=True, align=PP_ALIGN.LEFT)
    t(bx + 50, 622, 310, body, 10.5, SECONDARY, align=PP_ALIGN.LEFT)
    if i < 2:
        ar(bx + 362, 611, bx + 379, 611, SECONDARY)
footnote(s, "※ 同じ在庫から①ブランド自社ECの出荷代行と②当社チャネル販売の2つの流れが出ていく。所有権はブランドに残り、売れた分だけ仕入計上して月次で精算する")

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
