#!/bin/bash
set -e
curl -fsSL --max-time 30 https://tgpsaigon.net/gioi-thieu-giao-xu/ -o cache/parish.html
curl -fsSL --max-time 30 https://tgpsaigon.net/bai-viet/thuyen-chuyen-va-bo-nhiem-linh-muc-nam-2026-90775 -o cache/assignment2026.html
curl -fsSL --max-time 30 https://tgpsaigon.net/bai-viet/danh-sach-linh-muc-duoc-thuyen-chuyen-va-bo-nhiem-nam-2025-81636 -o cache/assignment2025.html
curl -fsSL --max-time 30 https://tgpsaigon.net/bai-viet/danh-sach-linh-muc-duoc-thuyen-chuyen-va-bo-nhiem-nam-2024-75254 -o cache/assignment2024.html
curl -fsSL --max-time 30 https://tgpsaigon.net/diem-tin/thong-bao-43 -o cache/news.html
