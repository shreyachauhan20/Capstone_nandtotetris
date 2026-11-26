import os
import sys

class PDFBuilder:
    def __init__(self, output_path):
        self.output_path = output_path
        self.pages = []
        self.current_page_stream = []
        self.width = 595.28   # A4 width in points
        self.height = 841.89  # A4 height in points
        self.margin_x = 42.0
        self.margin_top = 42.0
        self.margin_bottom = 42.0
        self.content_width = self.width - 2 * self.margin_x

    def new_page(self):
        if self.current_page_stream:
            self.pages.append("".join(self.current_page_stream))
            self.current_page_stream = []
        # Return page number (1-indexed)
        return len(self.pages) + 1

    def end_page(self):
        if self.current_page_stream:
            self.pages.append("".join(self.current_page_stream))
            self.current_page_stream = []

    def set_fill_color(self, r, g, b):
        self.current_page_stream.append(f"{r:.3f} {g:.3f} {b:.3f} rg\n")

    def set_stroke_color(self, r, g, b):
        self.current_page_stream.append(f"{r:.3f} {g:.3f} {b:.3f} RG\n")

    def set_line_width(self, w):
        self.current_page_stream.append(f"{w:.2f} w\n")

    def rect(self, x, y, w, h, fill=False, stroke=True):
        # PDF coordinates: (0,0) is bottom-left
        self.current_page_stream.append(f"{x:.2f} {y:.2f} {w:.2f} {h:.2f} re ")
        if fill and stroke:
            self.current_page_stream.append("B\n")
        elif fill:
            self.current_page_stream.append("f\n")
        elif stroke:
            self.current_page_stream.append("S\n")

    def line(self, x1, y1, x2, y2):
        self.current_page_stream.append(f"{x1:.2f} {y1:.2f} m {x2:.2f} {y2:.2f} l S\n")

    def escape_text(self, text):
        # Normalize special unicode punctuation to standard ASCII
        t = text.replace("\u2013", "-").replace("\u2014", "-").replace("\u2022", "*")
        t = t.replace("\u2018", "'").replace("\u2019", "'").replace("\u201c", '"').replace("\u201d", '"')
        t = t.replace("\u00d7", "x").replace("\u2260", "!=").replace("\u2192", "->")
        return t.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

    def text(self, x, y, font, size, text, r=0.1, g=0.1, b=0.1):
        self.set_fill_color(r, g, b)
        esc = self.escape_text(text)
        self.current_page_stream.append(f"BT /{font} {size:.2f} Tf {x:.2f} {y:.2f} Td ({esc}) Tj ET\n")

    def draw_header(self, page_num):
        # Top running header on pages 2-4
        if page_num > 1:
            self.set_fill_color(0.96, 0.97, 0.99)
            self.rect(self.margin_x, 804, self.content_width, 18, fill=True, stroke=False)
            self.text(self.margin_x + 6, 809, "F2", 8, "NAND TO TETRIS – I (ETCNTC301) | CAPSTONE REPORT", 0.15, 0.25, 0.45)
            self.text(self.width - self.margin_x - 170, 809, "F1", 8, "Shreya Chauhan | Roll: 2501730363 (K=63)", 0.35, 0.4, 0.5)
            self.set_stroke_color(0.8, 0.85, 0.92)
            self.set_line_width(0.7)
            self.line(self.margin_x, 804, self.width - self.margin_x, 804)

        # Footer on all pages
        self.set_stroke_color(0.85, 0.88, 0.92)
        self.set_line_width(0.7)
        self.line(self.margin_x, 32, self.width - self.margin_x, 32)
        self.text(self.margin_x, 22, "F1", 8, "School of Engineering & Technology, K.R. Mangalam University", 0.4, 0.45, 0.5)
        self.text(self.width - self.margin_x - 55, 22, "F2", 8, f"Page {page_num} of 4", 0.2, 0.3, 0.5)

    def draw_box(self, x, y, w, h, title, subtitle="", height_in_pts=0):
        # Draw clean screenshot placeholder box
        self.set_fill_color(0.97, 0.98, 0.99)
        self.set_stroke_color(0.7, 0.77, 0.88)
        self.set_line_width(1.0)
        self.rect(x, y, w, h, fill=True, stroke=True)
        # Inner dashed aesthetic or clean center label
        self.set_fill_color(0.92, 0.94, 0.97)
        self.rect(x + 10, y + h/2 - 14, w - 20, 28, fill=True, stroke=False)
        self.text(x + 20, y + h/2 + 2, "F2", 9, title, 0.15, 0.25, 0.5)
        if subtitle:
            self.text(x + 20, y + h/2 - 10, "F3", 8, subtitle, 0.45, 0.5, 0.55)

    def build_pdf(self):
        self.end_page()
        # Build PDF stream
        obj_offsets = {}
        out = bytearray()
        
        def write(s):
            if isinstance(s, str):
                out.extend(s.encode('latin1'))
            else:
                out.extend(s)

        write("%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")

        # Object 1: Catalog
        obj_offsets[1] = len(out)
        write("1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n")

        # Object 2: Pages
        obj_offsets[2] = len(out)
        kids_refs = " ".join([f"{3 + i} 0 R" for i in range(len(self.pages))])
        write(f"2 0 obj\n<< /Type /Pages /Kids [{kids_refs}] /Count {len(self.pages)} >>\nendobj\n")

        # Page objects start from 3
        # Resources object is shared
        num_pages = len(self.pages)
        res_obj_id = 3 + num_pages
        font1_obj_id = res_obj_id + 1
        font2_obj_id = res_obj_id + 2
        font3_obj_id = res_obj_id + 3
        font4_obj_id = res_obj_id + 4
        font5_obj_id = res_obj_id + 5

        # Content streams follow fonts
        first_content_obj_id = font5_obj_id + 1

        for i in range(num_pages):
            page_obj_id = 3 + i
            content_obj_id = first_content_obj_id + i
            obj_offsets[page_obj_id] = len(out)
            write(f"{page_obj_id} 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {self.width:.2f} {self.height:.2f}] /Resources {res_obj_id} 0 R /Contents {content_obj_id} 0 R >>\nendobj\n")

        # Resources object
        obj_offsets[res_obj_id] = len(out)
        write(f"{res_obj_id} 0 obj\n<< /Font << /F1 {font1_obj_id} 0 R /F2 {font2_obj_id} 0 R /F3 {font3_obj_id} 0 R /F4 {font4_obj_id} 0 R /F5 {font5_obj_id} 0 R >> >>\nendobj\n")

        # Standard 14 Fonts (Helvetica, Helvetica-Bold, Helvetica-Oblique, Courier, Courier-Bold)
        fonts = [
            (font1_obj_id, "Helvetica"),
            (font2_obj_id, "Helvetica-Bold"),
            (font3_obj_id, "Helvetica-Oblique"),
            (font4_obj_id, "Courier"),
            (font5_obj_id, "Courier-Bold")
        ]
        for f_id, f_name in fonts:
            obj_offsets[f_id] = len(out)
            write(f"{f_id} 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /{f_name} /Encoding /WinAnsiEncoding >>\nendobj\n")

        # Page contents
        for i, page_str in enumerate(self.pages):
            c_id = first_content_obj_id + i
            obj_offsets[c_id] = len(out)
            stream_bytes = page_str.encode('latin1')
            write(f"{c_id} 0 obj\n<< /Length {len(stream_bytes)} >>\nstream\n")
            write(stream_bytes)
            write("\nendstream\nendobj\n")

        # Xref table
        xref_offset = len(out)
        total_objs = first_content_obj_id + num_pages
        write(f"xref\n0 {total_objs}\n0000000000 65535 f \n")
        for i in range(1, total_objs):
            offset = obj_offsets.get(i, 0)
            write(f"{offset:010d} 00000 n \n")

        write(f"trailer\n<< /Size {total_objs} /Root 1 0 R >>\nstartxref\n{xref_offset}\n%%EOF\n")

        with open(self.output_path, "wb") as f:
            f.write(out)
        print(f"Successfully generated {self.output_path} ({len(out)} bytes, {num_pages} pages).")

print("PDFBuilder module defined successfully")
