"""Create two synthetic, text-searchable PDFs for a manual RAG video demo.

No site connection, upload, indexing, model invocation or business write occurs.
Requires PyMuPDF, fontTools and pypdf. Run from the repository with Python.
"""
from pathlib import Path
import argparse
import hashlib
import json
from io import BytesIO

import pymupdf as fitz
from pypdf import PdfReader
from fontTools import subset
from fontTools.ttLib import TTFont


def font_bytes(path: Path, text: str):
    font=TTFont(path)
    options=subset.Options()
    options.retain_gids=True
    options.drop_tables.append("FFTM")
    subsetter=subset.Subsetter(options=options)
    subsetter.populate(text=text)
    subsetter.subset(font)
    buffer=BytesIO()
    font.save(buffer)
    font.close()
    return buffer.getvalue()


def generate(output: Path, regular: Path, bold: Path):
    output.mkdir(parents=True, exist_ok=True)
    exports = []
    for version, marker in [("v1", "SEN-XANH-7429"), ("v2", "SEN-XANH-9631")]:
        display_version="VIDEO-"+version
        document = fitz.open()
        pages = [
            ("A · Phạm vi tài liệu", [
                "Dữ liệu tổng hợp phục vụ quay video Smart HelpDesk.",
                "Tài liệu không phải hướng dẫn vận hành hoặc sửa chữa máy thật.",
                "Model thiết bị trong bộ demo: DEMO-AIR-15.",
                "Mã máy dùng khi tra cứu: DEMO-AIR-001.",
                "Chủ đề: biên bản kiểm chứng nguồn PDF.",
                "Tham chiếu tài liệu: VIDEO-SOP-AIR15.",
                "Mục B trên trang 2 chứa dấu nhận diện của phiên bản này.",
            ]),
            ("B · Dấu nhận diện nguồn PDF", [
                "Biên bản kiểm chứng nguồn PDF của VIDEO-SOP-AIR15.",
                f"Mã xác nhận nguồn: {marker}.",
                "Nhãn bộ hồ sơ: BAO-CAO-SEN.",
                "Người đối chiếu trong bộ demo: Giám sát tài liệu.",
                "Dấu nhận diện thuộc nội dung của tài liệu tổng hợp này.",
                "Tài liệu không quy định thông số an toàn, áp suất hay lịch bảo trì.",
            ]),
        ]
        all_text="SMART HELPDESK · KIỂM CHỨNG RAG\n"+f"Phiên bản {display_version} · Model DEMO-AIR-15 · DỮ LIỆU GIẢ LẬP\n"
        all_text+='\n'.join(heading+'\n'+'\n'.join(paragraphs) for heading,paragraphs in pages)
        all_text+=f"VIDEO-SOP-AIR15 · {display_version} · Trang 1/2 Trang 2/2"
        regular_buffer=font_bytes(regular,all_text)
        bold_buffer=font_bytes(bold,all_text)
        for number, (heading, paragraphs) in enumerate(pages, 1):
            page = document.new_page(width=595, height=842)
            page.insert_font(fontname="DemoBody", fontbuffer=regular_buffer)
            page.insert_font(fontname="DemoBold", fontbuffer=bold_buffer)
            page.draw_rect(fitz.Rect(42, 42, 553, 48), fill=(0.114, 0.306, 0.847), color=None)
            page.insert_text((42, 85), "SMART HELPDESK · KIỂM CHỨNG RAG", fontname="DemoBold", fontsize=17, color=(0.059, 0.09, 0.165))
            page.insert_text((42, 112), f"Phiên bản {display_version} · Model DEMO-AIR-15 · DỮ LIỆU GIẢ LẬP", fontname="DemoBody", fontsize=10, color=(0.28, 0.33, 0.41))
            page.insert_text((42, 166), heading, fontname="DemoBold", fontsize=16, color=(0.114, 0.306, 0.847))
            remaining = page.insert_textbox(fitz.Rect(42, 196, 553, 680), "\n\n".join(paragraphs),
                fontname="DemoBody", fontsize=13, lineheight=1.5, color=(0.059, 0.09, 0.165))
            if remaining < 0:
                raise ValueError("PDF body overflow")
            page.draw_line((42, 756), (553, 756), color=(0.886, 0.91, 0.941))
            page.insert_text((42, 783), f"VIDEO-SOP-AIR15 · {display_version} · Trang {number}/2", fontname="DemoBody", fontsize=10, color=(0.28, 0.33, 0.41))
        target = output / f"ai-video-source-{version}.pdf"
        document.save(target, deflate=True)
        document.close()
        extracted = [page.extract_text(extraction_mode="layout") or "" for page in PdfReader(target).pages]
        if len(extracted) != 2 or marker in extracted[0] or marker not in extracted[1]:
            raise ValueError("Source marker must appear only on PDF page 2")
        with fitz.open(target) as rendered:
            for index, page in enumerate(rendered, 1):
                page.get_pixmap(matrix=fitz.Matrix(1.2, 1.2)).save(output / f"preview-{version}-page-{index}.png")
        exports.append({"file":target.name,"pages":2,"version":version,"document_version":display_version,"marker":marker,"marker_page":2,
            "sha256":hashlib.sha256(target.read_bytes()).hexdigest(),"bytes":target.stat().st_size})
    (output / "answer-key.json").write_text(json.dumps({"synthetic":True,"model":"DEMO-AIR-15","equipment":"DEMO-AIR-001",
        "reference":"VIDEO-SOP-AIR15","files":exports,"site_uploaded":False},ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({"output":str(output),"files":exports,"site_uploaded":False},ensure_ascii=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,default=Path(__file__).resolve().parents[2]/"output/pdf/ai-video")
    font_root=next((root for root in [Path('/usr/share/fonts/truetype/dejavu'),
        Path('//wsl.localhost/Ubuntu/usr/share/fonts/truetype/dejavu')]
        if (root/'DejaVuSans.ttf').is_file()),Path('C:/Windows/Fonts'))
    parser.add_argument("--font",type=Path,default=font_root/"DejaVuSans.ttf")
    parser.add_argument("--bold-font",type=Path,default=font_root/"DejaVuSans-Bold.ttf")
    args=parser.parse_args()
    if not args.font.is_file() or not args.bold_font.is_file():
        parser.error("Provide TrueType fonts covering Vietnamese via --font and --bold-font")
    generate(args.output,args.font,args.bold_font)
