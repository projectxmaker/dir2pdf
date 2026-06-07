#!/bin/bash

# 1. Kiểm tra nếu người dùng không truyền tham số đầu vào
if [ -z "$1" ]; then
    echo "❌ Lỗi: Vui lòng cung cấp tên hoặc đường dẫn file PDF đầu ra."
    echo "👉 Cú pháp sử dụng: genpdf <tên_file_hoặc_đường_dẫn.pdf>"
    exit 1
fi

# 2. Gán tham số đầu tiên vào biến OUTPUT_FILE
OUTPUT_FILE="$1"

echo "⏳ Đang chạy dir2pdf trong Docker container..."
echo "📂 Thư mục quét: /input_dir"
echo "📄 File PDF xuất ra: $OUTPUT_FILE"
echo "🚫 Danh sách loại trừ: node_modules, .shopify, package-lock.json"
echo "--------------------------------------------------"

# 3. Chạy lệnh Docker và thay thế tên file bằng biến
docker exec -it dir2pdf_app_core .venv/bin/python3 dir2pdf.py /input_dir "$OUTPUT_FILE" -e node_modules .shopify package-lock.json

# 4. Kiểm tra trạng thái lệnh vừa chạy
if [ $? -eq 0 ]; then
    echo "--------------------------------------------------"
    echo "✅ Hoàn thành xuất file PDF!"
else
    echo "--------------------------------------------------"
    echo "❌ Đã xảy ra lỗi trong quá trình xuất PDF."
fi
