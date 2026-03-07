"""
財務モデリング Excel 作成スクリプト
- 損益計算書 (P&L)
- 貸借対照表 (Balance Sheet)
- キャッシュフロー計算書 (Cash Flow)
- 財務指標 (Key Metrics)
- グラフ (Charts)
"""

import openpyxl
from openpyxl.styles import (
    Font, PatternFill, Alignment, Border, Side, numbers
)
from openpyxl.utils import get_column_letter
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.chart.series import DataPoint
from openpyxl.worksheet.table import Table, TableStyleInfo


# ─── カラーパレット ────────────────────────────────────────────────────────────
DARK_BLUE   = "1F3864"
MID_BLUE    = "2E75B6"
LIGHT_BLUE  = "BDD7EE"
VERY_LIGHT  = "DEEAF1"
GREEN       = "375623"
LIGHT_GREEN = "E2EFDA"
ORANGE      = "C55A11"
LIGHT_ORANGE= "FCE4D6"
GRAY        = "808080"
LIGHT_GRAY  = "F2F2F2"
WHITE       = "FFFFFF"
YELLOW      = "FFF2CC"
RED         = "C00000"


# ─── スタイルヘルパー ──────────────────────────────────────────────────────────
def fill(hex_color):
    return PatternFill(fill_type="solid", fgColor=hex_color)

def font(bold=False, color="000000", size=11, italic=False):
    return Font(bold=bold, color=color, size=size, italic=italic)

def border_thin():
    s = Side(style="thin", color="BFBFBF")
    return Border(left=s, right=s, top=s, bottom=s)

def border_medium_bottom():
    thin = Side(style="thin", color="BFBFBF")
    med  = Side(style="medium", color="1F3864")
    return Border(left=thin, right=thin, top=thin, bottom=med)

def align(h="left", v="center", wrap=False):
    return Alignment(horizontal=h, vertical=v, wrap_text=wrap)

def money_fmt():
    return '#,##0'

def pct_fmt():
    return '0.0%'


def style_header(cell, text, bg=DARK_BLUE, fg=WHITE, size=11, bold=True):
    cell.value = text
    cell.font  = font(bold=bold, color=fg, size=size)
    cell.fill  = fill(bg)
    cell.alignment = align("center")
    cell.border = border_thin()


def style_subheader(cell, text, bg=MID_BLUE, fg=WHITE):
    cell.value = text
    cell.font  = font(bold=True, color=fg, size=10)
    cell.fill  = fill(bg)
    cell.alignment = align("left")
    cell.border = border_thin()


def style_section(cell, text, bg=LIGHT_BLUE):
    cell.value = text
    cell.font  = font(bold=True, size=10)
    cell.fill  = fill(bg)
    cell.alignment = align("left")
    cell.border = border_thin()


def style_label(cell, text, indent=0, italic=False):
    cell.value = "  " * indent + text
    cell.font  = font(italic=italic, size=10)
    cell.alignment = align("left")
    cell.border = border_thin()


def style_number(cell, value, fmt=None, bold=False, bg=WHITE, color="000000"):
    cell.value = value
    cell.font  = font(bold=bold, color=color, size=10)
    cell.fill  = fill(bg)
    cell.alignment = align("right")
    cell.border = border_thin()
    if fmt:
        cell.number_format = fmt


def style_total(cell, value=None, formula=None, fg=WHITE, bg=DARK_BLUE, fmt=None):
    cell.value = formula if formula else value
    cell.font  = font(bold=True, color=fg, size=10)
    cell.fill  = fill(bg)
    cell.alignment = align("right")
    cell.border = border_medium_bottom()
    if fmt:
        cell.number_format = fmt


def style_subtotal(cell, value=None, formula=None, bg=LIGHT_BLUE, fmt=None):
    cell.value = formula if formula else value
    cell.font  = font(bold=True, size=10)
    cell.fill  = fill(bg)
    cell.alignment = align("right")
    cell.border = border_thin()
    if fmt:
        cell.number_format = fmt


# ─── ワークブック作成 ──────────────────────────────────────────────────────────
wb = openpyxl.Workbook()
wb.remove(wb.active)


# ══════════════════════════════════════════════════════════════════════════════
# 1. 前提条件シート (Assumptions)
# ══════════════════════════════════════════════════════════════════════════════
ws_ass = wb.create_sheet("前提条件")
ws_ass.sheet_view.showGridLines = False
ws_ass.column_dimensions["A"].width = 28
for col in ["B","C","D","E","F","G"]:
    ws_ass.column_dimensions[col].width = 14


# タイトル
ws_ass.merge_cells("A1:G1")
ws_ass["A1"].value = "財務モデル ― 前提条件 (Assumptions)"
ws_ass["A1"].font  = font(bold=True, color=WHITE, size=14)
ws_ass["A1"].fill  = fill(DARK_BLUE)
ws_ass["A1"].alignment = align("center")

ws_ass.row_dimensions[1].height = 30
ws_ass.row_dimensions[2].height = 5   # spacer

# 年度ヘッダー
years = [2024, 2025, 2026, 2027, 2028]
headers = ["項目", "単位"] + [f"{y}年度" for y in years]
for col, h in enumerate(headers, 1):
    style_header(ws_ass.cell(3, col), h)

# ─── 売上前提 ─────────────────────────────────────────────────────
assumptions = [
    # (ラベル, 単位, [値×5], section?)
    ("【売上前提】", None, None, True),
    ("売上高 (百万円)",          "百万円", [500, 580, 670, 760, 860], False),
    ("売上成長率",               "%",      [None, 0.16, 0.155, 0.134, 0.132], False),
    ("", None, None, False),
    ("【原価・費用前提】", None, None, True),
    ("売上原価率",               "%",      [0.55, 0.54, 0.53, 0.52, 0.51], False),
    ("販管費率",                 "%",      [0.20, 0.19, 0.185, 0.180, 0.175], False),
    ("減価償却費 (百万円)",      "百万円", [25, 28, 32, 36, 40], False),
    ("", None, None, False),
    ("【資本・投資前提】", None, None, True),
    ("設備投資 (CAPEX, 百万円)", "百万円", [40, 50, 60, 65, 70], False),
    ("運転資本変動 (百万円)",    "百万円", [10, 12, 14, 15, 16], False),
    ("", None, None, False),
    ("【貸借対照表前提】", None, None, True),
    ("売掛金回転日数",           "日",     [45, 44, 43, 42, 41], False),
    ("棚卸資産回転日数",         "日",     [60, 58, 56, 54, 52], False),
    ("買掛金回転日数",           "日",     [30, 31, 32, 33, 34], False),
    ("", None, None, False),
    ("【財務前提】", None, None, True),
    ("実効税率",                 "%",      [0.30, 0.30, 0.30, 0.30, 0.30], False),
    ("配当性向",                 "%",      [0.20, 0.20, 0.25, 0.25, 0.30], False),
    ("借入利率",                 "%",      [0.015, 0.015, 0.015, 0.015, 0.015], False),
]

row = 4
for item in assumptions:
    label, unit, vals, is_section = item
    if is_section:
        ws_ass.merge_cells(f"A{row}:G{row}")
        style_section(ws_ass.cell(row, 1), label, bg=MID_BLUE)
        ws_ass.cell(row, 1).font = font(bold=True, color=WHITE)
    elif label == "":
        ws_ass.row_dimensions[row].height = 8
    else:
        style_label(ws_ass.cell(row, 1), label)
        style_label(ws_ass.cell(row, 2), unit or "")
        for c, v in enumerate(vals, 3):
            if v is None:
                ws_ass.cell(row, c).value = "―"
                ws_ass.cell(row, c).alignment = align("center")
                ws_ass.cell(row, c).border = border_thin()
            else:
                fmt = pct_fmt() if unit == "%" else money_fmt() if unit == "百万円" else "#,##0"
                bg = VERY_LIGHT if c % 2 == 0 else WHITE
                style_number(ws_ass.cell(row, c), v, fmt=fmt, bg=bg)
    row += 1


# ══════════════════════════════════════════════════════════════════════════════
# 2. 損益計算書シート (P&L)
# ══════════════════════════════════════════════════════════════════════════════
ws_pl = wb.create_sheet("損益計算書")
ws_pl.sheet_view.showGridLines = False
ws_pl.column_dimensions["A"].width = 30
for col in ["B","C","D","E","F"]:
    ws_pl.column_dimensions[col].width = 14

# タイトル
ws_pl.merge_cells("A1:F1")
ws_pl["A1"].value = "損益計算書 (Profit & Loss Statement)"
ws_pl["A1"].font  = font(bold=True, color=WHITE, size=14)
ws_pl["A1"].fill  = fill(DARK_BLUE)
ws_pl["A1"].alignment = align("center")
ws_pl.row_dimensions[1].height = 30
ws_pl.row_dimensions[2].height = 5

# 年度ヘッダー
for col, h in enumerate(["項目"] + [f"{y}年度" for y in years], 1):
    style_header(ws_pl.cell(3, col), h)

# P&L データ
pl_data = {
    "売上高":           [500, 580, 670, 760, 860],
    "売上原価":         [275, 313, 355, 395, 439],
    "売上総利益":       None,   # 計算
    "売上総利益率":     None,
    "_sep1": None,
    "販売費及び一般管理費": [100, 110, 124, 137, 151],
    "EBITDA":          None,
    "EBITDA率":        None,
    "_sep2": None,
    "減価償却費":       [25, 28, 32, 36, 40],
    "EBIT (営業利益)": None,
    "EBIT率":          None,
    "_sep3": None,
    "支払利息":         [3, 3, 3, 2, 2],
    "税引前利益 (EBT)":None,
    "法人税等":         None,
    "当期純利益 (EAT)":None,
    "当期純利益率":     None,
}

# 実際の計算値
sales    = [500, 580, 670, 760, 860]
cogs     = [275, 313, 355, 395, 439]
gp       = [s-c for s,c in zip(sales, cogs)]
sga      = [100, 110, 124, 137, 151]
ebitda   = [g-s for g,s in zip(gp, sga)]
da       = [25, 28, 32, 36, 40]
ebit     = [e-d for e,d in zip(ebitda, da)]
interest = [3, 3, 3, 2, 2]
ebt      = [e-i for e,i in zip(ebit, interest)]
tax      = [round(e*0.30) for e in ebt]
eat      = [e-t for e,t in zip(ebt, tax)]

rows_pl = [
    ("売上高",                  sales,   False, False, money_fmt()),
    ("売上原価",                cogs,    False, False, money_fmt()),
    ("売上総利益",              gp,      True,  False, money_fmt()),
    ("売上総利益率",            [g/s for g,s in zip(gp,sales)], False, True, pct_fmt()),
    ("",                        None,    False, False, None),
    ("販売費及び一般管理費",    sga,     False, False, money_fmt()),
    ("EBITDA",                  ebitda,  True,  False, money_fmt()),
    ("EBITDA率",                [e/s for e,s in zip(ebitda,sales)], False, True, pct_fmt()),
    ("",                        None,    False, False, None),
    ("減価償却費",              da,      False, False, money_fmt()),
    ("EBIT (営業利益)",         ebit,    True,  False, money_fmt()),
    ("EBIT率",                  [e/s for e,s in zip(ebit,sales)], False, True, pct_fmt()),
    ("",                        None,    False, False, None),
    ("支払利息",                interest,False, False, money_fmt()),
    ("税引前利益 (EBT)",        ebt,     True,  False, money_fmt()),
    ("法人税等 (30%)",          tax,     False, False, money_fmt()),
    ("当期純利益",              eat,     True,  False, money_fmt()),
    ("当期純利益率",            [e/s for e,s in zip(eat,sales)], False, True, pct_fmt()),
]

row = 4
pl_row_map = {}  # ラベル→行番号
for label, vals, is_total, is_pct, fmt in rows_pl:
    if label == "":
        ws_pl.row_dimensions[row].height = 6
        row += 1
        continue
    pl_row_map[label] = row
    style_label(ws_pl.cell(row, 1), label)
    if is_total:
        ws_pl.cell(row, 1).font = font(bold=True, size=10)
        ws_pl.cell(row, 1).fill = fill(LIGHT_BLUE)
    if is_pct:
        ws_pl.cell(row, 1).font = font(italic=True, size=10, color=GRAY)
        ws_pl.cell(row, 1).fill = fill(LIGHT_GRAY)

    for col, v in enumerate(vals, 2):
        bg = LIGHT_BLUE if is_total else (LIGHT_GRAY if is_pct else (VERY_LIGHT if col % 2 == 0 else WHITE))
        c_color = "000000" if not is_pct else GRAY
        if is_total:
            style_subtotal(ws_pl.cell(row, col), value=v, fmt=fmt)
        else:
            style_number(ws_pl.cell(row, col), v, fmt=fmt, bg=bg, color=c_color)
    row += 1

# 純利益行を記録
pl_eat_row = pl_row_map["当期純利益"]


# ══════════════════════════════════════════════════════════════════════════════
# 3. 貸借対照表シート (Balance Sheet)
# ══════════════════════════════════════════════════════════════════════════════
ws_bs = wb.create_sheet("貸借対照表")
ws_bs.sheet_view.showGridLines = False
ws_bs.column_dimensions["A"].width = 30
for col in ["B","C","D","E","F"]:
    ws_bs.column_dimensions[col].width = 14

ws_bs.merge_cells("A1:F1")
ws_bs["A1"].value = "貸借対照表 (Balance Sheet)"
ws_bs["A1"].font  = font(bold=True, color=WHITE, size=14)
ws_bs["A1"].fill  = fill(DARK_BLUE)
ws_bs["A1"].alignment = align("center")
ws_bs.row_dimensions[1].height = 30
ws_bs.row_dimensions[2].height = 5

for col, h in enumerate(["項目"] + [f"{y}年度" for y in years], 1):
    style_header(ws_bs.cell(3, col), h)

# 貸借対照表データ
ar   = [62, 70, 79, 87, 97]   # 売掛金
inv  = [45, 50, 56, 62, 67]   # 棚卸資産
oth_ca = [15, 17, 19, 21, 23] # その他流動資産
cash = [50, 60, 75, 90, 110]  # 現金
total_ca = [c+a+i+o for c,a,i,o in zip(cash,ar,inv,oth_ca)]

ppe  = [200, 222, 250, 279, 309]  # 固定資産
intangible = [30, 28, 26, 24, 22]
total_nca = [p+i for p,i in zip(ppe, intangible)]
total_assets = [ca+nca for ca,nca in zip(total_ca, total_nca)]

ap   = [23, 27, 31, 36, 41]   # 買掛金
st_debt = [30, 30, 30, 25, 25] # 短期借入金
oth_cl = [20, 22, 24, 26, 28]  # その他流動負債
total_cl = [a+s+o for a,s,o in zip(ap, st_debt, oth_cl)]

lt_debt = [80, 70, 60, 50, 40] # 長期借入金
oth_ncl = [10, 11, 12, 13, 14]
total_ncl = [l+o for l,o in zip(lt_debt, oth_ncl)]
total_liab = [cl+ncl for cl,ncl in zip(total_cl, total_ncl)]

paid_in = [150]*5
retained = [50, 70, 95, 124, 158]  # 累積利益剰余金
total_equity = [p+r for p,r in zip(paid_in, retained)]
total_le = [l+e for l,e in zip(total_liab, total_equity)]

bs_rows = [
    ("【資産の部】",                None,       "section", None),
    ("■ 流動資産",                 None,       "sub",     None),
    ("  現金及び現金同等物",        cash,       "indent",  money_fmt()),
    ("  売掛金",                    ar,         "indent",  money_fmt()),
    ("  棚卸資産",                  inv,        "indent",  money_fmt()),
    ("  その他流動資産",            oth_ca,     "indent",  money_fmt()),
    ("流動資産合計",                total_ca,   "total",   money_fmt()),
    ("",                            None,       "blank",   None),
    ("■ 固定資産",                 None,       "sub",     None),
    ("  有形固定資産 (純額)",       ppe,        "indent",  money_fmt()),
    ("  無形固定資産",              intangible, "indent",  money_fmt()),
    ("固定資産合計",                total_nca,  "total",   money_fmt()),
    ("",                            None,       "blank",   None),
    ("資産合計",                    total_assets,"grand",  money_fmt()),
    ("",                            None,       "blank",   None),
    ("【負債の部】",                None,       "section", None),
    ("■ 流動負債",                 None,       "sub",     None),
    ("  買掛金",                    ap,         "indent",  money_fmt()),
    ("  短期借入金",                st_debt,    "indent",  money_fmt()),
    ("  その他流動負債",            oth_cl,     "indent",  money_fmt()),
    ("流動負債合計",                total_cl,   "total",   money_fmt()),
    ("",                            None,       "blank",   None),
    ("■ 固定負債",                 None,       "sub",     None),
    ("  長期借入金",                lt_debt,    "indent",  money_fmt()),
    ("  その他固定負債",            oth_ncl,    "indent",  money_fmt()),
    ("固定負債合計",                total_ncl,  "total",   money_fmt()),
    ("",                            None,       "blank",   None),
    ("負債合計",                    total_liab, "grand",   money_fmt()),
    ("",                            None,       "blank",   None),
    ("【純資産の部】",              None,       "section", None),
    ("  資本金",                    paid_in,    "indent",  money_fmt()),
    ("  利益剰余金",                retained,   "indent",  money_fmt()),
    ("純資産合計",                  total_equity,"total",  money_fmt()),
    ("",                            None,       "blank",   None),
    ("負債純資産合計",              total_le,   "grand",   money_fmt()),
]

row = 4
for label, vals, rtype, fmt in bs_rows:
    if rtype == "blank":
        ws_bs.row_dimensions[row].height = 6
        row += 1; continue
    if rtype == "section":
        ws_bs.merge_cells(f"A{row}:F{row}")
        style_section(ws_bs.cell(row, 1), label, bg=MID_BLUE)
        ws_bs.cell(row, 1).font = font(bold=True, color=WHITE)
        row += 1; continue
    if rtype == "sub":
        ws_bs.merge_cells(f"A{row}:F{row}")
        style_section(ws_bs.cell(row, 1), label, bg=LIGHT_BLUE)
        row += 1; continue

    style_label(ws_bs.cell(row, 1), label)
    if rtype in ("total", "grand"):
        ws_bs.cell(row, 1).font = font(bold=True, size=10)
        bg_c = DARK_BLUE if rtype == "grand" else LIGHT_BLUE
        fg_c = WHITE if rtype == "grand" else "000000"
        ws_bs.cell(row, 1).fill = fill(bg_c)
        ws_bs.cell(row, 1).font = font(bold=True, color=fg_c, size=10)
        for col, v in enumerate(vals, 2):
            if rtype == "grand":
                style_total(ws_bs.cell(row, col), value=v, fmt=fmt)
            else:
                style_subtotal(ws_bs.cell(row, col), value=v, fmt=fmt)
    else:
        for col, v in enumerate(vals, 2):
            bg = VERY_LIGHT if col % 2 == 0 else WHITE
            style_number(ws_bs.cell(row, col), v, fmt=fmt, bg=bg)
    row += 1


# ══════════════════════════════════════════════════════════════════════════════
# 4. キャッシュフロー計算書 (Cash Flow)
# ══════════════════════════════════════════════════════════════════════════════
ws_cf = wb.create_sheet("CF計算書")
ws_cf.sheet_view.showGridLines = False
ws_cf.column_dimensions["A"].width = 32
for col in ["B","C","D","E","F"]:
    ws_cf.column_dimensions[col].width = 14

ws_cf.merge_cells("A1:F1")
ws_cf["A1"].value = "キャッシュフロー計算書 (Cash Flow Statement)"
ws_cf["A1"].font  = font(bold=True, color=WHITE, size=14)
ws_cf["A1"].fill  = fill(DARK_BLUE)
ws_cf["A1"].alignment = align("center")
ws_cf.row_dimensions[1].height = 30
ws_cf.row_dimensions[2].height = 5

for col, h in enumerate(["項目"] + [f"{y}年度" for y in years], 1):
    style_header(ws_cf.cell(3, col), h)

# キャッシュフロー計算
ocf_eat    = eat
ocf_da     = da
ocf_wc     = [-10, -12, -14, -15, -16]
ocf_total  = [e+d+w for e,d,w in zip(ocf_eat, ocf_da, ocf_wc)]

icf_capex  = [-40, -50, -60, -65, -70]
icf_total  = icf_capex

div        = [round(e*0.20) if i < 2 else round(e*0.25) if i < 4 else round(e*0.30)
              for i,e in enumerate(eat)]
fcf_debt   = [0, -10, -10, -10, -10]  # 借入金返済
fcf_total  = [f+d for f,d in zip(fcf_debt, [-d for d in div])]
# 1年目は配当なし(簡略化)
fcf_total[0] = fcf_debt[0]

net_cf = [o+i+f for o,i,f in zip(ocf_total, icf_total, fcf_total)]
begin_cash = [0] + cash[:-1]
end_cash   = cash

cf_rows = [
    ("【営業活動によるCF】",      None,       "section"),
    ("  当期純利益",               ocf_eat,    "indent"),
    ("  減価償却費 (加算)",        ocf_da,     "indent"),
    ("  運転資本増減 (△増加)",    ocf_wc,     "indent"),
    ("営業CF合計",                 ocf_total,  "total"),
    ("",                           None,       "blank"),
    ("【投資活動によるCF】",       None,       "section"),
    ("  設備投資 (CAPEX)",         icf_capex,  "indent"),
    ("投資CF合計",                 icf_total,  "total"),
    ("",                           None,       "blank"),
    ("【財務活動によるCF】",       None,       "section"),
    ("  借入金返済",               fcf_debt,   "indent"),
    ("  配当金支払",               [-d for d in div], "indent"),
    ("財務CF合計",                 fcf_total,  "total"),
    ("",                           None,       "blank"),
    ("フリーCF (FCF = 営業+投資)", [o+i for o,i in zip(ocf_total, icf_total)], "grand"),
    ("",                           None,       "blank"),
    ("期首現金残高",               begin_cash, "plain"),
    ("当期CF増減",                 net_cf,     "plain"),
    ("期末現金残高",               end_cash,   "grand"),
]

row = 4
for item in cf_rows:
    label, vals, rtype = item
    if rtype == "blank":
        ws_cf.row_dimensions[row].height = 6
        row += 1; continue
    if rtype == "section":
        ws_cf.merge_cells(f"A{row}:F{row}")
        style_section(ws_cf.cell(row, 1), label, bg=MID_BLUE)
        ws_cf.cell(row, 1).font = font(bold=True, color=WHITE)
        row += 1; continue

    style_label(ws_cf.cell(row, 1), label)
    if rtype in ("total", "grand"):
        ws_cf.cell(row, 1).font = font(bold=True, size=10)
        bg_c = DARK_BLUE if rtype == "grand" else LIGHT_BLUE
        fg_c = WHITE if rtype == "grand" else "000000"
        ws_cf.cell(row, 1).fill = fill(bg_c)
        ws_cf.cell(row, 1).font = font(bold=True, color=fg_c, size=10)
        for col, v in enumerate(vals, 2):
            if rtype == "grand":
                style_total(ws_cf.cell(row, col), value=v, fmt=money_fmt())
            else:
                style_subtotal(ws_cf.cell(row, col), value=v, fmt=money_fmt())
    else:
        for col, v in enumerate(vals, 2):
            color = RED if isinstance(v, (int,float)) and v < 0 else "000000"
            bg = VERY_LIGHT if col % 2 == 0 else WHITE
            style_number(ws_cf.cell(row, col), v, fmt=money_fmt(), bg=bg, color=color)
    row += 1


# ══════════════════════════════════════════════════════════════════════════════
# 5. 財務指標シート (KPI Dashboard)
# ══════════════════════════════════════════════════════════════════════════════
ws_kpi = wb.create_sheet("財務指標")
ws_kpi.sheet_view.showGridLines = False
ws_kpi.column_dimensions["A"].width = 30
for col in ["B","C","D","E","F"]:
    ws_kpi.column_dimensions[col].width = 14

ws_kpi.merge_cells("A1:F1")
ws_kpi["A1"].value = "財務指標 (Key Financial Metrics)"
ws_kpi["A1"].font  = font(bold=True, color=WHITE, size=14)
ws_kpi["A1"].fill  = fill(DARK_BLUE)
ws_kpi["A1"].alignment = align("center")
ws_kpi.row_dimensions[1].height = 30
ws_kpi.row_dimensions[2].height = 5

for col, h in enumerate(["指標"] + [f"{y}年度" for y in years], 1):
    style_header(ws_kpi.cell(3, col), h)

# 指標計算
gross_margin  = [g/s for g,s in zip(gp, sales)]
ebitda_margin = [e/s for e,s in zip(ebitda, sales)]
ebit_margin   = [e/s for e,s in zip(ebit, sales)]
net_margin    = [e/s for e,s in zip(eat, sales)]
roe           = [e/eq for e,eq in zip(eat, total_equity)]
roa           = [e/a for e,a in zip(eat, total_assets)]
de_ratio      = [(s+l)/(eq) for s,l,eq in zip(st_debt, lt_debt, total_equity)]
current_ratio = [ca/cl for ca,cl in zip(total_ca, total_cl)]
interest_cov  = [e/i for e,i in zip(ebit, interest)]

kpi_rows = [
    ("【収益性指標】",      None,       "section"),
    ("売上総利益率",        gross_margin,   pct_fmt()),
    ("EBITDAマージン",      ebitda_margin,  pct_fmt()),
    ("EBITマージン",        ebit_margin,    pct_fmt()),
    ("純利益率",            net_margin,     pct_fmt()),
    ("",                    None,           None),
    ("【効率性指標】",      None,           "section"),
    ("ROE (自己資本利益率)",roe,            pct_fmt()),
    ("ROA (総資産利益率)",  roa,            pct_fmt()),
    ("",                    None,           None),
    ("【安全性指標】",      None,           "section"),
    ("D/Eレシオ",           de_ratio,       "0.00x"),
    ("流動比率",            current_ratio,  "0.00x"),
    ("インタレスト・カバレッジ", interest_cov, "0.0x"),
    ("",                    None,           None),
    ("【成長性指標】",      None,           "section"),
    ("売上高成長率",        [None]+[sales[i]/sales[i-1]-1 for i in range(1,5)], pct_fmt()),
    ("EBITDA成長率",        [None]+[ebitda[i]/ebitda[i-1]-1 for i in range(1,5)], pct_fmt()),
    ("純利益成長率",        [None]+[eat[i]/eat[i-1]-1 for i in range(1,5)], pct_fmt()),
    ("",                    None,           None),
    ("【バリュエーション参考】",None,        "section"),
    ("EBITDA (百万円)",     ebitda,         money_fmt()),
    ("EBIT (百万円)",       ebit,           money_fmt()),
    ("純利益 (百万円)",     eat,            money_fmt()),
    ("FCF (百万円)",        [o+i for o,i in zip(ocf_total, icf_total)], money_fmt()),
]

row = 4
for item in kpi_rows:
    label, vals, fmt = item
    if fmt == "section":
        ws_kpi.merge_cells(f"A{row}:F{row}")
        style_section(ws_kpi.cell(row, 1), label, bg=MID_BLUE)
        ws_kpi.cell(row, 1).font = font(bold=True, color=WHITE)
        row += 1; continue
    if label == "":
        ws_kpi.row_dimensions[row].height = 6
        row += 1; continue

    style_label(ws_kpi.cell(row, 1), label)
    for col, v in enumerate(vals, 2):
        if v is None:
            ws_kpi.cell(row, col).value = "初年度"
            ws_kpi.cell(row, col).alignment = align("center")
            ws_kpi.cell(row, col).font = font(italic=True, color=GRAY, size=9)
            ws_kpi.cell(row, col).border = border_thin()
        else:
            bg = VERY_LIGHT if col % 2 == 0 else WHITE
            style_number(ws_kpi.cell(row, col), v, fmt=fmt, bg=bg)
    row += 1


# ══════════════════════════════════════════════════════════════════════════════
# 6. グラフシート (Charts)
# ══════════════════════════════════════════════════════════════════════════════
ws_chart = wb.create_sheet("グラフ")
ws_chart.sheet_view.showGridLines = False
ws_chart.column_dimensions["A"].width = 2

ws_chart.merge_cells("B1:Q1")
ws_chart["B1"].value = "財務サマリー グラフ"
ws_chart["B1"].font  = font(bold=True, color=WHITE, size=14)
ws_chart["B1"].fill  = fill(DARK_BLUE)
ws_chart["B1"].alignment = align("center")
ws_chart.row_dimensions[1].height = 30

# データ埋め込み (グラフ用)
chart_data_row = 3
ws_chart.cell(chart_data_row, 2).value = "年度"
for i, y in enumerate(years):
    ws_chart.cell(chart_data_row, 3+i).value = y

metrics = [
    ("売上高",     sales),
    ("売上総利益", gp),
    ("EBITDA",    ebitda),
    ("EBIT",      ebit),
    ("当期純利益", eat),
]
for r, (label, vals) in enumerate(metrics):
    ws_chart.cell(chart_data_row + 1 + r, 2).value = label
    for c, v in enumerate(vals):
        ws_chart.cell(chart_data_row + 1 + r, 3+c).value = v

# ─── 棒グラフ: 売上・損益 ────────────────────────────────────────────────────
bar = BarChart()
bar.type    = "col"
bar.title   = "売上高・利益推移 (百万円)"
bar.y_axis.title = "百万円"
bar.x_axis.title = "年度"
bar.style   = 10
bar.width   = 18
bar.height  = 12
bar.grouping = "clustered"

# 売上高
data_sales = Reference(ws_chart, min_col=3, max_col=7, min_row=chart_data_row+1, max_row=chart_data_row+1)
bar.add_data(data_sales, titles_from_data=False)
bar.series[0].title = openpyxl.chart.series.SeriesLabel(v="売上高")

# EBITDA
data_ebitda = Reference(ws_chart, min_col=3, max_col=7, min_row=chart_data_row+3, max_row=chart_data_row+3)
bar.add_data(data_ebitda, titles_from_data=False)
bar.series[1].title = openpyxl.chart.series.SeriesLabel(v="EBITDA")

# 純利益
data_eat = Reference(ws_chart, min_col=3, max_col=7, min_row=chart_data_row+5, max_row=chart_data_row+5)
bar.add_data(data_eat, titles_from_data=False)
bar.series[2].title = openpyxl.chart.series.SeriesLabel(v="当期純利益")

cats = Reference(ws_chart, min_col=3, max_col=7, min_row=chart_data_row)
bar.set_categories(cats)
ws_chart.add_chart(bar, "B3")

# ─── 折れ線グラフ: 利益率 ────────────────────────────────────────────────────
# マージンデータ
margin_row = chart_data_row + 10
ws_chart.cell(margin_row, 2).value = "年度"
for i, y in enumerate(years):
    ws_chart.cell(margin_row, 3+i).value = y

margin_data = [
    ("売上総利益率", gross_margin),
    ("EBITDAマージン", ebitda_margin),
    ("純利益率",     net_margin),
]
for r, (label, vals) in enumerate(margin_data):
    ws_chart.cell(margin_row+1+r, 2).value = label
    for c, v in enumerate(vals):
        ws_chart.cell(margin_row+1+r, 3+c).value = v

line = LineChart()
line.title   = "利益率推移 (%)"
line.y_axis.title = "利益率"
line.x_axis.title = "年度"
line.style   = 10
line.width   = 18
line.height  = 12
line.y_axis.numFmt = '0%'
line.y_axis.majorGridlines = None

for r in range(3):
    d = Reference(ws_chart, min_col=3, max_col=7,
                  min_row=margin_row+1+r, max_row=margin_row+1+r)
    line.add_data(d, titles_from_data=False)
    line.series[r].title = openpyxl.chart.series.SeriesLabel(
        v=margin_data[r][0])
    line.series[r].smooth = True

cats2 = Reference(ws_chart, min_col=3, max_col=7, min_row=margin_row)
line.set_categories(cats2)
ws_chart.add_chart(line, "K3")


# ══════════════════════════════════════════════════════════════════════════════
# 7. サマリーシート (Executive Summary)  ← 最初に配置
# ══════════════════════════════════════════════════════════════════════════════
ws_sum = wb.create_sheet("エグゼクティブサマリー", 0)
ws_sum.sheet_view.showGridLines = False
ws_sum.column_dimensions["A"].width = 2
for col in ["B","C","D","E","F","G","H"]:
    ws_sum.column_dimensions[col].width = 16
ws_sum.column_dimensions["B"].width = 26

# 大タイトル
ws_sum.merge_cells("B1:H1")
ws_sum["B1"].value = "財務モデル ― エグゼクティブサマリー"
ws_sum["B1"].font  = font(bold=True, color=WHITE, size=16)
ws_sum["B1"].fill  = fill(DARK_BLUE)
ws_sum["B1"].alignment = align("center")
ws_sum.row_dimensions[1].height = 35

ws_sum.merge_cells("B2:H2")
ws_sum["B2"].value = f"作成日: 2026年3月7日　／　単位: 百万円"
ws_sum["B2"].font  = font(italic=True, color=GRAY, size=10)
ws_sum["B2"].alignment = align("right")
ws_sum.row_dimensions[2].height = 18
ws_sum.row_dimensions[3].height = 8

# 年度ヘッダー
for col, h in enumerate(["主要財務指標"] + [f"{y}年度" for y in years], 2):
    style_header(ws_sum.cell(4, col), h, bg=MID_BLUE)

summary_kpis = [
    ("売上高 (百万円)",       sales,         money_fmt()),
    ("売上成長率",            [None]+[sales[i]/sales[i-1]-1 for i in range(1,5)], pct_fmt()),
    ("売上総利益 (百万円)",   gp,            money_fmt()),
    ("売上総利益率",          gross_margin,  pct_fmt()),
    ("EBITDA (百万円)",       ebitda,        money_fmt()),
    ("EBITDAマージン",        ebitda_margin, pct_fmt()),
    ("当期純利益 (百万円)",   eat,           money_fmt()),
    ("純利益率",              net_margin,    pct_fmt()),
    ("FCF (百万円)",          [o+i for o,i in zip(ocf_total, icf_total)], money_fmt()),
    ("ROE",                   roe,           pct_fmt()),
    ("ROA",                   roa,           pct_fmt()),
    ("D/Eレシオ",             de_ratio,      "0.00x"),
    ("期末現金 (百万円)",     cash,          money_fmt()),
]

row = 5
alt = False
for label, vals, fmt in summary_kpis:
    bg = VERY_LIGHT if alt else WHITE
    style_label(ws_sum.cell(row, 2), label)
    ws_sum.cell(row, 2).fill = fill(bg)
    ws_sum.cell(row, 2).border = border_thin()
    for col, v in enumerate(vals, 3):
        if v is None:
            ws_sum.cell(row, col).value = "―"
            ws_sum.cell(row, col).alignment = align("center")
            ws_sum.cell(row, col).fill = fill(bg)
            ws_sum.cell(row, col).border = border_thin()
        else:
            style_number(ws_sum.cell(row, col), v, fmt=fmt, bg=bg)
    alt = not alt
    row += 1

# 注記
ws_sum.row_dimensions[row+1].height = 8
ws_sum.merge_cells(f"B{row+2}:H{row+2}")
ws_sum.cell(row+2, 2).value = "※ 本モデルは将来予測を含みます。実際の業績は様々なリスクにより異なる場合があります。"
ws_sum.cell(row+2, 2).font  = font(italic=True, color=GRAY, size=9)
ws_sum.cell(row+2, 2).alignment = align("left")


# ══════════════════════════════════════════════════════════════════════════════
# シート順序調整・保存
# ══════════════════════════════════════════════════════════════════════════════
# タブカラー設定
tab_colors = {
    "エグゼクティブサマリー": "1F3864",
    "前提条件":               "2E75B6",
    "損益計算書":             "375623",
    "貸借対照表":             "C55A11",
    "CF計算書":               "7030A0",
    "財務指標":               "C00000",
    "グラフ":                 "808080",
}
for name, color in tab_colors.items():
    if name in wb.sheetnames:
        wb[name].sheet_properties.tabColor = color

output_path = "/home/user/new/財務モデル.xlsx"
wb.save(output_path)
print(f"✅ 財務モデルを作成しました: {output_path}")
print(f"   シート構成:")
for s in wb.sheetnames:
    print(f"     - {s}")
