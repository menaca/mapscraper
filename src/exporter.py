from pathlib import Path
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side


# Sütun sırası: Maps linki | Durum | Sebep | İsim | Kategori | Şehir | Telefon | Adres | Website
HEADERS = [
    "Maps",
    "Durum",
    "Sebep",
    "İsim",
    "Kategori",
    "Şehir",
    "Telefon",
    "Adres",
    "Website",
]

# Renkler
GREEN_FILL = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")  # Açık yeşil
RED_FILL = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")    # Açık kırmızı
HEADER_FILL = PatternFill(start_color="2F5496", end_color="2F5496", fill_type="solid") # Koyu mavi
HEADER_FONT = Font(bold=True, color="FFFFFF", size=11)
THIN_BORDER = Border(
    left=Side(style="thin"),
    right=Side(style="thin"),
    top=Side(style="thin"),
    bottom=Side(style="thin"),
)


def _normalize_website_url(url: str) -> str:
    """Website URL'ini tıklanabilir formata getir."""
    if not url or not str(url).strip():
        return ""
    url = str(url).strip()
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    return url


def _write_row(ws, row_idx: int, item: dict, row_fill: PatternFill) -> None:
    """Tek bir satır yaz."""
    place_url = item.get("place_url", "") or ""
    isim = item.get("isletme_adi", "") or ""

    def _cell(col: int, val: Any, wrap: bool = False) -> None:
        c = ws.cell(row=row_idx, column=col, value=val)
        c.fill = row_fill
        c.border = THIN_BORDER
        if wrap:
            c.alignment = Alignment(wrap_text=True, vertical="center")

    # A1: Maps - Tıklanınca Maps'e gider
    cell = ws.cell(row=row_idx, column=1)
    if place_url:
        cell.hyperlink = place_url
        cell.value = "Maps'te Görüntüle"
        cell.font = Font(color="0563C1", underline="single")
    else:
        cell.value = ""
    cell.fill = row_fill
    cell.border = THIN_BORDER
    cell.alignment = Alignment(vertical="center")

    _cell(2, item.get("durum", ""))
    _cell(3, item.get("sebep", ""))
    _cell(4, isim)
    _cell(5, item.get("kategori", ""))
    _cell(6, item.get("sehir", ""))
    _cell(7, item.get("telefon", ""))
    _cell(8, item.get("adres", ""), wrap=True)

    website_raw = item.get("website", "") or ""
    website_url = _normalize_website_url(website_raw)
    cell9 = ws.cell(row=row_idx, column=9)
    if website_url:
        cell9.hyperlink = website_url
        cell9.value = website_raw if website_raw else website_url
        cell9.font = Font(color="0563C1", underline="single")
    else:
        cell9.value = ""
    cell9.fill = row_fill
    cell9.border = THIN_BORDER


def to_excel(leads: list[dict[str, Any]], output_path: str | Path) -> Path:
    """
    Lead listesini tek sayfada profesyonel Excel'e yaz.
    Üstte uygunlar (yeşil), altta uygun olmayanlar (kırmızı).
    """
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    uygunlar = [l for l in leads if l.get("durum") == "UYGUN"]
    uygun_olmayanlar = [l for l in leads if l.get("durum") == "UYGUN DEĞİL"]
    diger = [l for l in leads if l.get("durum") not in ("UYGUN", "UYGUN DEĞİL")]

    wb = Workbook()
    ws = wb.active
    ws.title = "Leads"

    # Header
    for col, header in enumerate(HEADERS, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = THIN_BORDER

    row = 2
    for item in uygunlar:
        _write_row(ws, row, item, GREEN_FILL)
        row += 1
    for item in uygun_olmayanlar:
        _write_row(ws, row, item, RED_FILL)
        row += 1
    for item in diger:
        _write_row(ws, row, item, PatternFill(start_color="E2EFDA", end_color="E2EFDA", fill_type="solid"))
        row += 1

    total_rows = row - 1
    if total_rows > 0:
        ws.auto_filter.ref = f"A1:I{total_rows + 1}"

    ws.column_dimensions["A"].width = 18
    ws.column_dimensions["B"].width = 14
    ws.column_dimensions["C"].width = 22
    ws.column_dimensions["D"].width = 32
    ws.column_dimensions["E"].width = 28
    ws.column_dimensions["F"].width = 12
    ws.column_dimensions["G"].width = 18
    ws.column_dimensions["H"].width = 40
    ws.column_dimensions["I"].width = 35
    ws.freeze_panes = "A2"

    wb.save(path)
    return path
