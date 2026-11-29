# Task 1 – N-Queens GUI

## Chạy giao diện

Từ thư mục gốc repository, kích hoạt môi trường ảo và chạy:

```powershell
python -m source.task1.nqueens.gui
```

Có thể đặt kích thước bàn cờ ban đầu:

```powershell
python -m source.task1.nqueens.gui --n 12
```

## Chức năng

- Chọn Glucose3 (SAT) hoặc Min-Conflicts.
- Điều chỉnh kích thước N bằng nút `−` / `+` hoặc phím `−` / `+`.
- Chọn chiến lược `random` hoặc `most_conflicted` cho Min-Conflicts.
- Chạy solver trên luồng nền để giao diện tiếp tục phản hồi.
- Hiển thị bàn cờ, trạng thái và số liệu tương ứng với solver.
- Hiển thị lời giải theo từng hàng, xem toàn bộ hoặc phát lại hiệu ứng.
- Xác minh độc lập lời giải trước khi vẽ bàn cờ.

## Giới hạn hiển thị

- Glucose3: N từ 4 đến 20, phù hợp phạm vi benchmark đã lưu.
- Min-Conflicts: N từ 4 đến 50, phù hợp phạm vi benchmark đã lưu.

Hiệu ứng hiển thị theo hàng chỉ là hoạt ảnh trình bày lời giải sau khi solver kết thúc; nó không giả lập hoặc tuyên bố là trace nội bộ của thuật toán.

## Phụ thuộc

Giao diện dùng Pygame CE đã có trong `source/requirement.txt`; không thêm thư viện mới.

## Kiểm thử

```powershell
python -m pytest source/task1/tests -q
```
