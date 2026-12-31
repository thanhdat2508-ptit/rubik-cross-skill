---
name: rubik-cross
description: Tìm cross, X-cross, XX-cross và XXX-cross trắng hoặc vàng từ scramble Rubik 3×3 CFOP. Chỉ dùng R L U F D và r nhỏ. Hỗ trợ chọn hướng cầm sau inspection, vị trí hai ngón cái, chiều xoay đôi, finger tricks ít regrip, kiểm tra các cặp F2L và mô phỏng từng bước.
---

# Rubik Cross

Trả lời theo ngôn ngữ của người dùng. Áp dụng cả khi họ chỉ gửi scramble tiếp theo. Mặc định xét hai màu trắng, vàng và ưu tiên tay phải.

## Quy ước

- Trong lời giải và chỉ dẫn ngón chỉ dùng `R L U F D r` cùng hậu tố `'` hoặc `2`. Chỉ `r` xoay hai lớp bên phải. Giữ nguyên hướng cầm tổng thể khi giải. Mỗi nước tính một bước kể cả xoay đôi.
- Scramble được dùng cả sáu mặt chuẩn. Trộn với trắng trên, xanh lá trước, đỏ phải. Sau inspection, mô tả cách cầm bằng **ba màu tâm trên, trước, phải** lấy từ start. Trường grip chỉ để kiểm chứng tư thế ban đầu. Không chèn rotation vào lời giải.
- Đọc end để nêu màu dưới và trước sau cùng. Tâm có thể đổi chỗ khi xoay r. Slots FL, FR, BL, BR tính theo hướng cuối. Chỉ công nhận khi đủ bốn cạnh khớp tâm, đúng màu D và đủ cặp F2L.

## Chạy trình giải

Chạy từ thư mục chứa SKILL.md hoặc dùng đường dẫn tuyệt đối tới scripts/solve.py. Dùng Python 3.9+ và trình biên dịch C++17 như c++, clang++ hoặc g++. Trình giải tự biên dịch vào thư mục tạm, không cần mạng.

```sh
python3 scripts/solve.py "U R2 F U R B' U' L R2 U L2 F2 D L2 F2 B2 U2 B2 D' F2" --detail --top 2
```

Truyền scramble thật thay cho ví dụ, dưới dạng một đối số. Tìm trong hội thoại hoặc ảnh nếu người dùng nhắc lại. Với hình trải phẳng, đối chiếu các hàng màu trong faces. W R G Y O B tương ứng trắng, đỏ, xanh lá, vàng, cam, xanh dương. Hỏi lại khi không xác định được đề.

- `--colors W` hoặc `--colors Y` chọn màu. `--pairs 0` tìm cross, `--pairs 1` X-cross, `--pairs 2` XX-cross, `--pairs 3` XXX-cross. Mỗi mục tiêu yêu cầu ít nhất số cặp tương ứng. Có thể ghép như `--pairs 2 3`. Mặc định tìm cả bốn.
- `--shortest` chỉ lấy chuỗi ngắn nhất. `--deep` thử thêm một nước cả với XXX-cross khó. Dùng --deep khi cần so sánh độ ngắn với độ thuận tay. Nếu chạm giới hạn, trình giải có thể nối thêm một cặp từ XX-cross, khi đó minimum để trống.
- `--zero-regrip` lọc lời giải có 0 regrip ước tính và bật tìm sâu. `--thumbs FD` cố định ngón cái trái ở mặt trước và phải ở đáy. Thứ tự luôn là trái rồi phải. Mỗi chữ có thể là F, U hay D. Bỏ tham số để tự tìm vị trí. `--hand left` ưu tiên tay trái. `--no-wide` loại cả r.
- `--top 3` lấy tối đa ba chuỗi mỗi mục tiêu. `--detail` ghi cách bấm từng bước. `--json` cho dữ liệu cấu trúc. Nếu người dùng yêu cầu mô phỏng thì thêm `--html "/đường/dẫn/mới/luyen-cross.html"` để tạo bản 3D ngoại tuyến và liên kết tới tệp mới trong thư mục làm việc. Mẫu nằm ở assets/player.html.
- Muốn kiểm chứng, thêm `--grip "y2 x'"` và `--check "D' r U2 R' D R'"` vào lệnh ví dụ, thay bằng tư thế nội bộ và chuỗi thật. Bỏ --grip nếu giữ nguyên. Chỉ cần Python cho --check. Kiểm tra lại sau mọi sửa đổi chuỗi.

## Cách hướng dẫn

1. Chọn ít phương án có lợi ích khác nhau. Ưu tiên ít regrip, số nước, trigger thuận tay và để trống hai khe trước. Khi chỉ yêu cầu cross thuần, dùng --pairs 0. Không tự ý bỏ điều kiện nếu bộ lọc không có kết quả.
2. Cho từng phương án, ghi ba màu tâm sau inspection rồi vị trí ngón cái trái và phải từ hands.initial. Đặt ngón cái gần mép tương ứng của mặt F (trước), U (trên) hoặc D (dưới). Viết riêng chuỗi, chia thành cụm và nêu slot đã giải.
3. Dùng hands.steps cho từng nước khó. Đọc cue, direction, before và after, đặc biệt chiều của nước đôi và việc đổi giữa r và R. Nếu reset có nội dung, nêu chính xác trước nước nào, tay nào đổi và chuyển từ mặt nào sang mặt nào. Với nước đôi của cổ tay, ngón cái đi qua F.
4. Mô hình scripts/grip.py xét chín cặp vị trí ngón cái. Mỗi lần chỉnh riêng một cổ tay giữa hai nước tính một regrip. Di chuyển cùng lớp đang xoay hoặc nhấc nhẹ ngón rồi đặt lại cùng mặt không tính. Nói rõ đây là ước tính phục vụ luyện tập, chưa đo trên tay thật. Không cam kết tốc độ hoặc khả năng thực hiện của từng người.
5. Chỉ gọi ngắn nhất khi htm khớp minimum đã xác định của đúng màu và mục tiêu. Minimum tính trước khi lọc tư thế tay. Nếu thiếu kết quả, nói rõ giới hạn của tập ứng viên đã tìm, tránh kết luận không tồn tại lời giải.
