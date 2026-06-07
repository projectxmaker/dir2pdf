#!/usr/bin/env python3
import os
import sys
import argparse
import unicodedata
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Preformatted
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

# --- Đăng ký hệ thống Font Family hỗ trợ tiếng Việt chuẩn (Regular + Bold) ---
FONT_REGULAR = 'Helvetica'
FONT_BOLD = 'Helvetica-Bold'
FONT_MONO = 'Courier'

try:
    # 1. Đăng ký Font Sans-Serif Liberation cho Tiêu đề
    pdfmetrics.registerFont(TTFont('LiberationSans', '/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf'))
    pdfmetrics.registerFont(TTFont('LiberationSans-Bold', '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'))
    pdfmetrics.registerFontFamily('LiberationSans', normal='LiberationSans', bold='LiberationSans-Bold')
    FONT_REGULAR = 'LiberationSans'
    FONT_BOLD = 'LiberationSans-Bold'
    
    # 2. Đăng ký Font Monospace Liberation cho Cấu trúc cây & Nội dung file
    pdfmetrics.registerFont(TTFont('LiberationMono', '/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf'))
    pdfmetrics.registerFont(TTFont('LiberationMono-Bold', '/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf'))
    pdfmetrics.registerFontFamily('LiberationMono', normal='LiberationMono', bold='LiberationMono-Bold')
    FONT_MONO = 'LiberationMono'
except Exception as e:
    print(f"⚠️ Cảnh báo cấu hình font: {e}. Đang dùng font mặc định.")

def safe_nfc(text):
    """Chuẩn hóa chuỗi về dạng NFC giúp ReportLab nhận diện chính xác dấu Tiếng Việt"""
    if isinstance(text, str):
        return unicodedata.normalize('NFC', text)
    return text

def generate_tree(dir_path, exclude_names, exclude_paths, prefix=""):
    """Hàm sinh cấu trúc cây thư mục tương tự lệnh 'tree' có hỗ trợ loại trừ cả thư mục lẫn file"""
    output = []
    if prefix == "":
        output.append(os.path.basename(os.path.abspath(dir_path)) + "/")
    
    try:
        items = sorted(os.listdir(dir_path))
    except PermissionError:
        return output

    filtered_items = []
    for item in items:
        path = os.path.join(dir_path, item)
        abs_path = os.path.abspath(path)
        
        # CẢI TIẾN: Nếu tên file/thư mục hoặc đường dẫn nằm trong danh sách loại trừ -> Bỏ qua ngay lập tức
        if item in exclude_names or abs_path in exclude_paths:
            continue
            
        filtered_items.append((item, path))

    for i, (item, path) in enumerate(filtered_items):
        is_last = (i == len(filtered_items) - 1)
        connector = "└── " if is_last else "├── "
        
        if os.path.isdir(path):
            output.append(f"{prefix}{connector}{item}/")
            next_prefix = prefix + ("    " if is_last else "│   ")
            output.extend(generate_tree(path, exclude_names, exclude_paths, next_prefix))
        else:
            output.append(f"{prefix}{connector}{item}")
            
    return output

def is_text_file(filepath):
    """Kiểm tra nhanh tránh đọc các file binary làm hỏng PDF"""
    try:
        with open(filepath, 'tr', encoding='utf-8') as f:
            f.read(1024)
        return True
    except (UnicodeDecodeError, PermissionError):
        try:
            with open(filepath, 'rb') as f:
                chunk = f.read(1024)
                return b'\x00' not in chunk
        except Exception:
            return False

def create_pdf(input_dir, output_pdf, exclude_names, exclude_paths):
    doc = SimpleDocTemplate(
        output_pdf, 
        pagesize=letter,
        rightMargin=40, leftMargin=40,
        topMargin=40, bottomMargin=40
    )
    story = []
    
    title_style = ParagraphStyle(
        'TitleStyle',
        fontName=FONT_BOLD,
        fontSize=16,
        leading=20,
        spaceAfter=15,
        textColor='#1a365d'
    )
    
    file_header_style = ParagraphStyle(
        'FileHeaderStyle',
        fontName=FONT_BOLD,
        fontSize=11,
        leading=15,
        spaceBefore=18,
        spaceAfter=6,
        keepWithNext=True,
        textColor='#2b6cb0'
    )

    code_style = ParagraphStyle(
        'CodeStyle',
        fontName=FONT_MONO,
        fontSize=8.5,
        leading=11,
        textColor='#2d3748'
    )

    # === PHẦN 1: SƠ ĐỒ CẤU TRÚC THƯ MỤC ===
    story.append(Paragraph(safe_nfc("=== PHẦN 1: CẤU TRÚC THƯ MỤC ==="), title_style))
    story.append(Spacer(1, 10))
    
    tree_lines = generate_tree(input_dir, exclude_names, exclude_paths)
    tree_text = "\n".join(tree_lines)
    story.append(Preformatted(safe_nfc(tree_text), code_style))
    story.append(Spacer(1, 25))
    
    # === PHẦN 2: NỘI DUNG CHI TIẾT CÁC FILE ===
    story.append(Paragraph(safe_nfc("=== PHẦN 2: NỘI DUNG CÁC FILE ==="), title_style))
    story.append(Spacer(1, 10))
    
    for root, dirs, files in os.walk(input_dir):
        # Loại bỏ các thư mục nằm trong danh sách exclude ra khỏi os.walk
        dirs[:] = [d for d in dirs if d not in exclude_names and os.path.abspath(os.path.join(root, d)) not in exclude_paths]
            
        for file in sorted(files):
            file_path = os.path.join(root, file)
            abs_file_path = os.path.abspath(file_path)
            
            # CẢI TIẾN: Chốt chặn kiểm tra file trước khi xử lý nội dung
            if file in exclude_names or abs_file_path in exclude_paths:
                continue
                
            relative_path = os.path.relpath(file_path, input_dir)
            
            if is_text_file(file_path):
                story.append(Paragraph(safe_nfc(f"📄 File: {relative_path}"), file_header_style))
                try:
                    with open(file_path, 'r', encoding='utf-8', errors='replace') as f:
                        lines = f.readlines()
                    
                    numbered_lines = []
                    for idx, line in enumerate(lines, start=1):
                        cleaned_line = line.rstrip('\r\n')
                        numbered_lines.append(f"{idx:4d} | {cleaned_line}")
                    
                    content = "\n".join(numbered_lines)
                    story.append(Preformatted(safe_nfc(content), code_style))
                except Exception as e:
                    story.append(Preformatted(safe_nfc(f"[Lỗi không thể đọc file: {str(e)}]"), code_style))
                story.append(Spacer(1, 10))
                
    doc.build(story)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Chuyển cấu trúc thư mục & nội dung file thành PDF (Hỗ trợ loại trừ thư mục và file).")
    parser.add_argument("input_dir", help="Đường dẫn đến thư mục cần quét")
    parser.add_argument("output_pdf", help="Đường dẫn file PDF đầu ra")
    parser.add_argument("-e", "--exclude", nargs="+", default=[], help="Danh sách tên hoặc đường dẫn thư mục/file muốn loại bỏ")
    
    args = parser.parse_args()
    
    if not os.path.isdir(args.input_dir):
        print(f"❌ Lỗi: '{args.input_dir}' không phải là một thư mục hợp lệ.")
        sys.exit(1)
        
    exclude_names = set(args.exclude)
    exclude_paths = set()
    for item in args.exclude:
        exclude_paths.add(os.path.abspath(item))
        exclude_paths.add(os.path.abspath(os.path.join(args.input_dir, item)))
        
    exclude_names.add('.git')
    
    try:
        create_pdf(args.input_dir, args.output_pdf, exclude_names, exclude_paths)
        print(f"✅ Đã tạo thành công file PDF tại: {os.path.abspath(args.output_pdf)}")
    except Exception as e:
        print(f"❌ Đã xảy ra lỗi: {str(e)}")
        sys.exit(1)