# Rubik Cross Skill (`rubik-cross`)

Skill cho Antigravity giúp tìm **Cross, X-Cross, XX-Cross và XXX-Cross** (trắng hoặc vàng) từ scramble Rubik 3×3 CFOP.

## Tính năng chính
- Chỉ sử dụng các mặt thuận tay: `R`, `L`, `U`, `F`, `D` và `r` (xoay 2 lớp phải).
- Chọn hướng cầm tối ưu sau inspection và vị trí hai ngón cái (F / U / D).
- Gợi ý finger tricks chi tiết từng bước, hạn chế regrip (`--zero-regrip`, `--hand left`, `--no-wide`).
- Kiểm tra lời giải và số cặp F2L hoàn thành (`--check`).
- Xuất file HTML mô phỏng 3D ngoại tuyến (`--html`) để luyện từng bước.

## Yêu cầu
- Python 3.9+
- Trình biên dịch C++17 (`c++`, `clang++`, hoặc `g++`) — tự biên dịch cục bộ vào thư mục tạm, không cần mạng.

## Cài đặt vào Antigravity

Cài toàn máy (dùng cho mọi dự án):

```bash
git clone https://github.com/thanhdat2508-ptit/rubik-cross-skill.git ~/.gemini/config/skills/rubik-cross
```

Hoặc cài riêng cho 1 dự án:

```bash
git clone https://github.com/thanhdat2508-ptit/rubik-cross-skill.git .agents/skills/rubik-cross
```

Sau khi cài, mở một cuộc trò chuyện mới và gửi scramble Rubik 3×3 để sử dụng.

## Chạy trực tiếp bằng CLI

```bash
python3 scripts/solve.py "D R2 B2 U2 L' U2 B' R' D F2 U2 R' U2 R2 F2 U2 R' F2 L" --detail --top 2
```

## Cấu trúc thư mục

```text
.
├── SKILL.md            # Hướng dẫn chính cho agent
├── agents/
│   └── openai.yaml     # Metadata giao diện
├── assets/
│   └── player.html     # Mẫu trình mô phỏng 3D ngoại tuyến
└── scripts/
    ├── solve.py        # Trình chạy chính & định dạng kết quả
    ├── search.cpp      # Bộ tìm kiếm C++17
    ├── cube.py         # Mô phỏng trạng thái Rubik
    └── grip.py         # Mô hình ước tính vị trí ngón cái & regrip
```
