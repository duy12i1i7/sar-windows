# SAR Windows

Phiên bản độc lập cho Windows 10/11 x64, dựa trên giao diện và chế độ tìm người của [SAR System](https://github.com/duy12i1i7/sar-system). Chạy ngoại tuyến. Không cần GPU, Python cài sẵn, điện thoại hay máy chủ.

## Sử dụng

1. Giải nén toàn bộ ZIP vào thư mục ngắn như C:\SAR. Giữ SAR.exe cùng thư mục runtime, các tệp .py và yolo26n.onnx.
2. Mở SAR.exe. Nhấn **Mở 3 video** và giữ Ctrl khi chọn tệp, hoặc dùng **Chọn video** để gán đúng video cho từng ô. Nên dùng MP4 H.264. Windows N có thể cần Media Feature Pack.
3. Space để dừng hoặc tiếp tục cả ba. **Phát lại** đưa cả ba về đầu. **Lặp lại** cho từng video tự quay về đầu khi kết thúc. F11 chuyển toàn màn hình, Esc thoát toàn màn hình.

Khung xanh hiển thị người có độ tin cậy từ 35%. Số người tính riêng từng khung, không theo dõi danh tính. Dấu gạch ngang là chưa có kết quả gần thời điểm đang phát. Mỗi video chạy theo FPS riêng, không đồng bộ chính xác từng khung và không phát tiếng. Ứng dụng dùng một phiên ONNX Runtime CPU, lấy mẫu khung mới nhất tối đa khoảng 6,7 lần/giây mỗi ô, bỏ kết quả cũ hơn 0,6 giây. Máy yếu hoặc video 4K có thể chậm. Thử video 720p nếu cần. Người nhỏ hay bị che khuất có thể bị bỏ sót. Hãy kiểm tra video gốc trước khi kết luận.

Bản này không điều khiển DJI, truyền hình trực tiếp, giả lập GPS hoặc nhận diện cháy, khói.

## Phát triển

Python 3.12 x64. Chạy `python -m pip install -r requirements.txt` rồi `python app.py`.
Kiểm thử bằng `python test_station.py bus.jpg` với [ảnh thử của Ultralytics](https://raw.githubusercontent.com/ultralytics/ultralytics/main/ultralytics/assets/bus.jpg). Bài thử tạo 3 video MP4 tạm, kiểm tra nhận diện, tạm dừng, lặp, phát lại và tệp lỗi.

Mô hình là [YOLO26n COCO](https://github.com/ultralytics/assets/releases/download/v8.4.0/yolo26n.pt), xuất bằng ultralytics 8.4.50, torch 2.8.0 CPU và onnx 1.20.1 với `YOLO("yolo26n.pt").export(format="onnx", imgsz=512, simplify=False, opset=17, device="cpu")`. Mã ứng dụng và mô hình theo GNU AGPL-3.0. Các thư viện đi kèm giữ giấy phép riêng.

## Đóng gói lại

Đặt các tệp trong source cạnh app.py, engine.py, LICENSE, README.md và yolo26n.onnx nếu dùng bản đã giải nén. Chạy build.ps1 trong PowerShell từ bản mã nguồn, với Python 3.12 x64 và kết nối Internet. Script tạo thư mục tạm riêng, tải CPython nhúng và các wheel Windows, biên dịch launcher.c bằng Zig và đóng gói SAR-Windows-x64.zip. Bản phân phối đi kèm mã nguồn trong thư mục source.
