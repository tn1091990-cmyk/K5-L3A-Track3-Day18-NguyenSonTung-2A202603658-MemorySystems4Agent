# Báo cáo cá nhân — Day18 Track3: Memory Systems for AI Agent

## Thông tin và cách tái hiện

- Họ và tên — Nguyễn Sơn Tùng (suy ra từ tên checkout NguyenSonTung).
- MSSV — 2A202603658.
- Repo — [checkout cá nhân](https://github.com/tn1091990-cmyk/K5-L3A-Track3-Day18-NguyenSonTung-2A202603658-MemorySystems4Agent).
- Commit code đã chạy tại máy — `e47a50ad85b56dfe57effe90ff664191de78f0fc`.
- Môi trường ngày 02/12/2026 — Windows, PowerShell, Python 3.13.5, pytest 8.4.2, python-dotenv 1.0.1 và tabulate 0.9.0. Benchmark chạy offline, với ngưỡng compact 600 token và giữ 4 message gần nhất.

```powershell
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r lab/config/requirements.txt
.venv/Scripts/python.exe lab/tools/check_frozen.py
.venv/Scripts/python.exe lab/tools/test_lab.py lab/tests/autograder -q
.venv/Scripts/python.exe lab/tools/test_lab.py lab/tests/student -q
.venv/Scripts/python.exe lab/tools/test_lab.py -q
.venv/Scripts/python.exe lab/src/benchmark.py
```

## Thiết kế CP1–CP3

- **Short-term** — Baseline lưu trọn danh sách message trong RAM theo cặp user và thread. Agent trích fact từ các lượt user trong đúng lịch sử này. Advanced cũng tách theo cặp user và thread, và giữ nguyên phần lịch sử gần nhất khi compact. API counter chỉ nhận thread ID nên cộng các phiên trùng thread ID nếu nhiều user dùng chung tên thread.
- **Hồ sơ bền vững** — Advanced đọc `User.md` khi xử lý mỗi lượt và ghi lại khi phát hiện fact có thay đổi. Mỗi fact nằm trên một dòng Markdown với khóa cố định. ID được kiểm tra ký tự và mã hóa UTF-8 sang hex để các ID như `Mai` và `mai` vẫn ánh xạ tới hai thư mục trên Windows. `path_for` kiểm tra đường dẫn sau khi resolve. Ghi qua file tạm cùng thư mục rồi thay thế file đích để tránh profile dang dở khi ghi lỗi. Hai lượt cập nhật đồng thời cùng user vẫn có thể ghi đè nhau vì thao tác đọc–sửa–ghi chưa có khóa.
- **Correction và nhiễu** — `extract_profile_updates` tìm các mẫu khẳng định, bỏ câu hỏi và dấu hiệu nói đùa hoặc địa điểm tạm thời. Mỗi field giữ giá trị mới nhất. Khi trả lời, giá trị trong profile được ưu tiên trước các giá trị cũ có thể còn trong một thread. Với địa danh ngoài danh sách cho sẵn, câu khẳng định trực tiếp như “Tôi sống ở Pleiku” vẫn dùng được.
- **Compact** — Khi tổng token ước lượng của summary và lịch sử vượt ngưỡng và có message cũ để nén, `append` đưa phần cũ vào summary rồi tăng counter. Summary hợp nhất fact có cấu trúc của các lần trước và tối đa sáu trích đoạn ngắn, mỗi đoạn lấy tối đa 96 ký tự đầu trước dấu lược. Các message gần nhất vẫn giữ nguyên thứ tự và nội dung.

Mã chính nằm trong [memory_store.py](../../lab/src/memory_store.py), [agent_baseline.py](../../lab/src/agent_baseline.py) và [agent_advanced.py](../../lab/src/agent_advanced.py).

## Hai bảng benchmark CP4

### Standard

| Agent    |   Agent tokens only |   Prompt tokens processed |   Cross-session recall |   Response quality |   Memory growth (bytes) |   Compactions |
|:---------|--------------------:|--------------------------:|-----------------------:|-------------------:|------------------------:|--------------:|
| Baseline |                2133 |                      9934 |                 0.0000 |             0.0000 |                       0 |             0 |
| Advanced |                2277 |                     16662 |                 1.0000 |             5.0000 |                     277 |             0 |

### Long-Context Stress

| Agent    |   Agent tokens only |   Prompt tokens processed |   Cross-session recall |   Response quality |   Memory growth (bytes) |   Compactions |
|:---------|--------------------:|--------------------------:|-----------------------:|-------------------:|------------------------:|--------------:|
| Baseline |                2463 |                     20959 |                 0.0000 |             0.0000 |                       0 |             0 |
| Advanced |                2535 |                      8490 |                 1.0000 |             5.0000 |                     243 |             9 |

Nguồn số liệu là [benchmark.txt](../../lab/results/benchmark.txt). Standard có 10 conversation, 101 lượt nạp và 14 câu recall. Stress có 1 conversation, 16 lượt nạp và 3 câu recall. Hai lần chạy độc lập dùng thư mục tạm sạch cho từng suite và cho ra cùng output.

- **Agent tokens only** — Cộng token user và assistant ở tất cả lượt, gồm recall. Mỗi đoạn văn dùng công thức `ceil(len(text.strip()) / 4)`.
- **Prompt tokens processed** — Cộng context trên từng lần gọi. Baseline đếm toàn bộ message trong thread tới lượt user hiện tại. Advanced đếm hồ sơ, summary và recent messages, gồm message hiện tại một lần. Hai agent offline không thêm system prompt.
- **Cross-session recall** — Chuẩn hóa NFC rồi `casefold()` trước khi dò chuỗi con. Một câu đạt 1 nếu khớp tất cả, 0,5 nếu khớp một phần và 0 nếu không khớp hoặc không có chuỗi kỳ vọng. Điểm bảng là trung bình các câu recall.
- **Response quality** — Với mỗi câu recall có đáp án kỳ vọng, điểm bằng 5 nhân với số chuỗi khớp chia cho tổng số chuỗi kỳ vọng. Danh sách rỗng được 0. Điểm bảng là trung bình các câu recall.
- **Memory growth và compactions** — Lấy tổng byte profile cuối suite trừ đầu suite. Cộng compaction của mọi thread nạp và recall. Mỗi câu recall đi vào thread trống riêng ngay sau conversation liên quan. Benchmark tiếp tục dùng profile đã tích lũy trong cùng suite.

## Phân tích và test CP5

Advanced trả về đủ chuỗi kỳ vọng cho 14/14 câu Standard và 3/3 câu Stress. Benchmark dùng thread mới trong cùng instance. Test cá nhân dựng một instance Advanced khác trên cùng thư mục state để xác nhận khả năng đọc profile từ đĩa. Với luồng ngắn, Advanced xử lý 16.662 token prompt so với 9.934 của Baseline, tăng khoảng 67,7%. Profile được đưa vào mỗi lượt và chưa có lần compact nào. Ở Stress, Advanced compact 9 lần và xử lý 8.490 token prompt so với 20.959 của Baseline, giảm khoảng 59,5%. Token hội thoại vẫn tăng từ 2.463 lên 2.535 vì Advanced trả lời recall với các fact cụ thể.

Profile tăng 277 byte trong Standard và 243 byte trong Stress. Hồ sơ hiện giữ một giá trị cho mỗi field, nhưng kích thước tổng tiếp tục tăng khi có thêm user. Mẫu ngôn ngữ có thể bỏ sót cách diễn đạt mới hoặc lưu nhầm một khẳng định có điều kiện. Summary có thể mất lý do hoặc chi tiết ở cuối một message dài. Phép so khớp chuỗi có thể cho điểm một câu chứa cả thông tin đúng và cũ, và có thể bỏ sót câu dùng từ đồng nghĩa. Token ước lượng và điểm quality chỉ dùng cho so sánh mô phỏng.

Bốn [test cá nhân](../../lab/tests/student/test_agents.py) kiểm tra CRUD và phân biệt ID `Mai` với `mai`, compact nhiều lần và bảo toàn fact ban đầu, recall sau khi mở instance mới, và giảm token prompt trên luồng dài. Ca ngoài dataset dùng Pleiku → Kon Tum với câu hỏi chứa nơi cũ và một user khác dùng cùng tên thread. Bản đầu nhận nhầm “chuyển sang sống ở” là đổi nghề. Sau khi loại mẫu chỉ nơi cư trú khỏi bộ trích nghề, case correction trong autograder pass. Kết quả cuối gồm [27 test autograder](../../lab/results/pytest-core.txt), [4 test cá nhân](../../lab/results/pytest-student.txt) và 51 test toàn suite. Checker xác nhận 39/39 file khóa.

## Bonus và tự đánh giá

| Tiêu chí | Tự chấm | Căn cứ |
| --- | ---: | --- |
| C1 | 5/5 | Estimator chung và test đầu vào rỗng |
| C2 | 10/10 | CRUD, kiểm tra đường dẫn và phân biệt hồ sơ |
| C3 | 14/15 | Giữ fact và recent, giảm prompt, trích đoạn vẫn có thể mất chi tiết |
| C4 | 10/10 | Nhớ theo thread, có hai loại counter |
| C5 | 15/15 | Đọc lại hồ sơ khi đổi instance |
| C6 | 9/10 | Case correction, nhiễu và cô lập pass, mẫu tiếng Việt còn hữu hạn |
| C7 | 10/10 | Đủ chỉ số và công thức có thể tái hiện |
| C8 | 10/10 | Giao thức được SpyAgent kiểm tra, hai lần chạy giống nhau |
| C9 | 5/5 | Bốn test có assertion kiểm tra kết quả |
| C10 | 10/10 | Báo cáo, commit code và log thật |
| **Tổng bắt buộc tự chấm** | **98/100** | |
| **Bonus** | **0/10** | B1 0/3, B2 0/3, B3 0/4. Không thực hiện bonus. |

## AI, tài liệu tham khảo và khó khăn

Codex triển khai code, viết test và soạn báo cáo từ kết quả do các lệnh cục bộ tạo ra. Phần triển khai dựa trên [hợp đồng](../../docs/contracts.md), [checkpoint](../../docs/CHECKPOINTS.md), helper tiếng Việt và autograder của đề. Việc chạy test và đối chiếu benchmark xác nhận hành vi được mô tả trong báo cáo. Người nộp cần tự kiểm chứng và giải thích code. Quyết định thiết kế cần giải thích là vì sao một fact có thể được ghi một lần vào profile để tồn tại qua phiên trong khi phần lịch sử cũ chỉ giữ fact đã trích và một số trích đoạn ngắn để hạn chế chi phí prompt.
