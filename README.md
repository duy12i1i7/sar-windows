# SAR Windows · 3 CAM

1. Tải **SAR-3CAM** từ [GitHub Actions](https://github.com/duy12i1i7/sar-windows/actions/workflows/windows.yml) và giải nén một lần.
2. Chép ba video vào thư mục **videos** cạnh **SAR.exe**, đặt tên **1.mp4**, **2.mp4**, **3.mp4** lần lượt cho D1, D2, D3.
3. Nhấp đúp **SAR.exe**. Ứng dụng tự phát, nhận diện người bằng YOLO26n và tự lặp từng video.

Dùng MP4 H.264 hoặc H.265 trên Windows 10/11 x64 có Edge hoặc Chrome. Giữ nguyên thư mục runtime. Không cần cài Python, Node.js hay GPU. Ứng dụng chưa ký số.

Nếu trình duyệt không đọc được video, ứng dụng dùng FFmpeg đi kèm để tạo bản H.264 tắt tiếng, tối đa 1280 × 720, trong `%LOCALAPPDATA%\SAR-Windows\H264`. Ô video hiển thị tiến trình và tự phát sau khi chuyển xong. Lần đầu có thể cần vài phút và dung lượng đĩa trống, nhất là với phim 4K. Tệp gốc được giữ nguyên. Có thể xóa bản lưu trong thư mục H264 khi đã đóng ứng dụng.

Nếu thiếu tệp, ô tương ứng chờ và tự thử lại sau mỗi 4 giây. Các video còn lại vẫn chạy. Đóng ứng dụng trước khi thay video đang phát. Nhấn Space để tạm dừng hoặc tiếp tục. Các video tắt tiếng và phát theo tốc độ riêng.

Giao diện React giữ [bố cục ba camera](https://github.com/duy12i1i7/sar-system/blob/1b176278/ground-station/dashboard/src/App.jsx) của sar-system. GROUND STATION CAM hiển thị lại một trong ba nguồn.

## Phạm vi dữ liệu

Radar dùng cách chiếu theo trường nhìn của bản 2 cam. Mỗi chấm là một người trong ảnh của nguồn được chọn. Đây là ước lượng theo ảnh, không phải vị trí GPS. Dấu gạch ngang ở các ô pin, GPS, góc bay, tín hiệu và độ cao biểu thị không có dữ liệu. Không mô phỏng thông số, không nhận diện cháy, khói hay tự kết luận có nạn nhân. Người ở xa có thể bị bỏ sót.

Video phát trực tiếp bằng trình duyệt trong cửa sổ ứng dụng. Mỗi lượt, React chọn một khung mới từ từng video đang hiển thị, thu về 512 × 512 và gửi cho tiến trình Python trên 127.0.0.1. Một phiên ONNX Runtime phục vụ lần lượt các nguồn. Khung AI hiển thị đúng ảnh đã nhận diện với ngưỡng 35%. Không tải video lên mạng, không cần máy chủ ngoài, MQTT, WebRTC hay DJI. Mọi font và mã giao diện đi kèm. Đóng cửa sổ để kết thúc, tiến trình nền tự dừng sau vài giây hoặc tối đa khoảng 90 giây nếu cửa sổ bị tắt đột ngột.

## Phát triển và kiểm thử

Dùng Python 3.12 x64 và Node.js 22 trên Windows. Từ thư mục repo, chạy lần lượt trong PowerShell

~~~powershell
python -m pip install -r requirements.txt
npm.cmd --prefix dashboard ci
npm.cmd --prefix dashboard run build
python app.py
~~~

Dùng ./build.ps1 để đóng gói, cần Internet khi build. CI dùng MSVC, máy cá nhân dùng Zig. Mã giao diện ở dashboard/app.jsx, bản CSS gốc ở dashboard/index.css và CSS bổ sung ở dashboard/local.css. Dashboard không cần kết nối Internet lúc chạy.

Quy trình Windows khởi động SAR.exe và kiểm tra cửa sổ, sau đó dùng Playwright với Edge và thư mục đã giải nén để kiểm tra phát tự động, radar, YOLO, lặp video và tự phục hồi khi bổ sung tệp thiếu. test_station.py tạo ba video MP4 thử từ ảnh bus.jpg của Ultralytics, không phân phối kèm video.

[YOLO26n](https://github.com/ultralytics/assets/releases/download/v8.4.0/yolo26n.pt) được xuất bằng ultralytics 8.4.50, torch 2.8.0 CPU, onnx 1.20.1 với YOLO("yolo26n.pt").export(format="onnx", imgsz=512, simplify=False, opset=17, device="cpu"). Mã ứng dụng và mô hình theo GNU AGPL-3.0. Thư viện và phông chữ giữ giấy phép riêng, xem dashboard/dist/NOTICE.txt.
