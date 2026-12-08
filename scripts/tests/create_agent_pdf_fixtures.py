"""Generate synthetic text/scanned PDFs for browser QA; run with Bench Python.

cd <repo>; /home/frappe/frappe-bench/env/bin/python scripts/tests/create_agent_pdf_fixtures.py
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from pypdf import PdfWriter
from pypdf.generic import DictionaryObject, NameObject, DecodedStreamObject


def main():
    root = Path(__file__).resolve().parents[2] / "output/playwright/agent-v3"
    root.mkdir(parents=True, exist_ok=True)
    writer = PdfWriter()
    for number in (1, 2):
        page = writer.add_blank_page(width=595, height=842)
        page[NameObject("/Resources")] = DictionaryObject({NameObject("/Font"): DictionaryObject({
            NameObject("/F1"): DictionaryObject({NameObject("/Type"): NameObject("/Font"),
                NameObject("/Subtype"): NameObject("/Type1"), NameObject("/BaseFont"): NameObject("/Helvetica")})})})
        stream = DecodedStreamObject()
        stream.set_data((f"BT /F1 15 Tf 40 780 Td (SYNTHETIC QA SOURCE - page {number}) Tj 0 -28 Td "
             "(Pressure reference: 8 bar. Inspection interval: 30 days.) Tj 0 -28 Td "
             "(Demonstration only. Not a service manual.) Tj ET").encode())
        page[NameObject("/Contents")] = writer._add_object(stream)
    with (root / "qa-text.pdf").open("wb") as output:
        writer.write(output)
    image = Image.new("RGB", (1600, 1900), "white")
    draw = ImageDraw.Draw(image)
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 42)
    for index, text in enumerate(["SYNTHETIC SCANNED QA SOURCE", "Pressure reference: 8 bar",
            "Inspection interval: 30 days", "Demonstration only. Not a service manual."]):
        draw.text((90, 120 + index * 100), text, fill="black", font=font)
    image.save(root / "qa-scan.pdf", "PDF", resolution=150)
    print("Generated qa-text.pdf (2 pages) and qa-scan.pdf (1 image page)")


if __name__ == "__main__":
    main()
