# Nộp bài — Day18 Track3: Memory Systems for AI Agent

## Fork và đặt tên thế nào?

Đây là bài cá nhân. Fork [repo đề bài](https://github.com/VinUni-AI20k/K5-L34-Track3-DAY18-MemorySystems4Agent), đặt tên repo bài nộp theo mẫu:

```text
K5-L34-Track3-DAY18-HoVaTen-MSSV-MemorySystems4Agent
```

Ví dụ minh họa: `K5-L34-Track3-DAY18-NguyenVanAn-20241234-MemorySystems4Agent`. Tên không dấu, không khoảng trắng; giữ `L34`, `Track3`, `DAY18` theo đề này. Đặt thư mục checkout cùng tên để dễ nhận diện. Không cần `TEAM.md` hoặc báo cáo nhóm.

Đổi tên `report/individual/MSSV_HoTen.md` thành báo cáo mang MSSV và họ tên của bạn, ví dụ `report/individual/20241234_NguyenVanAn.md`. Không nộp báo cáo ở `REPORT.md` ngoài root.

## Sản phẩm phải có

1. Code tự làm ở `lab/src/`, giữ interface scaffold.
2. Bốn test cá nhân hoàn thiện ở `lab/tests/student/test_agents.py` và test ngoài dataset nếu bổ sung.
3. Báo cáo cá nhân có hai bảng benchmark, công thức quality, thiết kế ba lớp memory, correction, phân tích token/memory và giới hạn offline.
4. Log chạy thật: `lab/results/pytest-core.txt`, `pytest-student.txt`, `benchmark.txt`. Nếu làm bonus, thêm log riêng đã loại secret và mô tả cách tái hiện.

## Kiểm tra và lưu log

Từ root repo trong môi trường đã kích hoạt, chạy checker trước. Lưu log cho từng lệnh; nếu một lệnh fail, đọc lỗi và sửa trước khi nộp, không sửa tay log.

```powershell
python lab/tools/check_frozen.py
python lab/tools/test_lab.py lab/tests/autograder -q 2>&1 | Tee-Object lab/results/pytest-core.txt
python lab/tools/test_lab.py lab/tests/student -q 2>&1 | Tee-Object lab/results/pytest-student.txt
python lab/src/benchmark.py 2>&1 | Tee-Object lab/results/benchmark.txt
```

Trong PowerShell, đọc `$LASTEXITCODE` ngay sau từng lệnh; phải là 0 khi hoàn thành. Với Bash, bật `pipefail` để `tee` không che mã lỗi Python:

```bash
set -o pipefail
python lab/tools/check_frozen.py
python lab/tools/test_lab.py lab/tests/autograder -q 2>&1 | tee lab/results/pytest-core.txt
python lab/tools/test_lab.py lab/tests/student -q 2>&1 | tee lab/results/pytest-student.txt
python lab/src/benchmark.py 2>&1 | tee lab/results/benchmark.txt
```

Chạy thêm `python lab/tools/test_lab.py -q` để kiểm tra toàn bộ và chạy benchmark lần nữa để đối chiếu tính lặp lại. Bảng cần đủ Standard/Stress, Baseline/Advanced và sáu chỉ số. Kết quả browser/checklist HTML không thay cho output Python. Báo cáo ghi commit của code đã chạy và các giới hạn còn lại.

## Nộp ở đâu, lúc nào?

Push lên repo cá nhân hoặc GitHub Classroom của lớp, rồi **tự nộp link repo trên LMS bằng tài khoản cá nhân**. Lấy link lớp và ngày tổ chức từ coach/LMS; repo không chứa một URL LMS riêng. Mặc định chốt **23:59 GMT+7 ngày tổ chức lab**; thông báo riêng của coach/LMS được ưu tiên, ngoại lệ/gia hạn trong phạm vi 48 giờ theo quy ước. Nộp muộn và sửa sau hạn theo [RULES](RULES.md).

## Checklist trước khi nộp

- [x] Repo đúng mẫu cá nhân, giữ Track3 và DAY18.
- [x] Đã đổi tên và điền báo cáo `MSSV_HoTen.md`.
- [x] Core test, test cá nhân và benchmark đều chạy thành công trên code đã nộp.
- [x] Hai bảng benchmark có đủ 6 chỉ số; chạy lại với state sạch cho kết quả lặp lại.
- [x] `python lab/tools/check_frozen.py` báo OK; không sửa manifest để hợp thức hóa thay đổi.
- [x] Log thật, gắn với commit; không dùng số liệu ví dụ làm kết quả của mình.
- [x] Không commit `.env`, API key, `.venv`, cache hoặc hồ sơ runtime.
- [x] Đã push và tự nộp link trên LMS trước hạn.
