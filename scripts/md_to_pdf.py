"""Convert PROJECT_DOCUMENTATION.md to PDF."""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MD_PATH = ROOT / "PROJECT_DOCUMENTATION.md"
PDF_PATH = ROOT / "PROJECT_DOCUMENTATION.pdf"


def main() -> None:
    import markdown
    from xhtml2pdf import pisa

    body = markdown.markdown(
        MD_PATH.read_text(encoding="utf-8"),
        extensions=["tables", "fenced_code", "nl2br"],
    )
    html = (
        "<!DOCTYPE html><html><head><meta charset='utf-8'/>"
        "<style>"
        "body{font-family:Helvetica,Arial,sans-serif;font-size:10pt;line-height:1.45;margin:36pt;}"
        "h1{font-size:18pt;color:#2D1B4E;border-bottom:2px solid #5b3dc4;padding-bottom:6px;}"
        "h2{font-size:14pt;color:#3b2a5c;margin-top:18px;page-break-after:avoid;}"
        "h3{font-size:12pt;color:#4b3b73;page-break-after:avoid;}"
        "code,pre{font-family:Courier;font-size:8pt;background:#f4f0ff;}"
        "pre{padding:8px;white-space:pre-wrap;word-wrap:break-word;}"
        "table{border-collapse:collapse;width:100%;margin:10px 0;}"
        "th,td{border:1px solid #ccc;padding:6px;font-size:9pt;vertical-align:top;}"
        "th{background:#eadfff;}"
        "hr{border:none;border-top:1px solid #ccc;margin:20px 0;}"
        "li{margin-bottom:4px;}"
        "</style></head><body>"
        + body
        + "</body></html>"
    )
    with PDF_PATH.open("wb") as dest:
        status = pisa.CreatePDF(html.encode("utf-8"), dest=dest, encoding="utf-8")
    if status.err:
        raise SystemExit(f"PDF generation failed with {status.err} errors")
    print(f"Wrote {PDF_PATH} ({PDF_PATH.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
