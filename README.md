# SAR Windows · 2 CAM / 3 CAM

Bản phát lại video ngoại tuyến cho Windows 10/11 x64. Giữ hai giao diện React từ [sar-system](https://github.com/duy12i1i7/sar-system) và dùng duy nhất YOLO26n COCO trên CPU.

## Chạy bản đóng gói

Tải **SAR-Windows-React** trong [Actions](https://github.com/duy12i1i7/sar-windows/actions/workflows/windows.yml). Giải nén cả ZIP bên ngoài và SAR-Windows-x64.zip bên trong. Mở **win/SAR.exe**, giữ các tệp đi kèm cùng thư mục. Cần Microsoft Edge hoặc Google Chrome. Không cần cài Python, Node.js hay GPU để sử dụng. Ứng dụng chưa ký số.

- **3 CAM** mặc định, theo [bố cục ban đầu](https://github.com/duy12i1i7/sar-system/blob/1b176278/ground-station/dashboard/src/App.jsx). Mở 3 video cùng lúc hoặc chọn riêng từng ô. D1, D2, D3 có khung AI riêng bên phải. GROUND STATION CAM hiển thị lại một trong ba nguồn, không cần video thứ tư.
- **2 CAM** theo [bản hai drone](https://github.com/duy12i1i7/sar-system/blob/1e46bac2/ground-station/dashboard/src/App.jsx). Hai video và một khung AI lớn. Chọn D1/D2 trên radar hoặc khung AI để đổi nguồn xem. Cả hai video vẫn được nhận diện. Khi đổi chế độ, D1/D2 giữ vị trí và D3 tạm dừng trong chế độ hai camera.
- **Space** phát hoặc tạm dừng. **Phát lại** đưa các video đang hiển thị về đầu. **Lặp** áp dụng riêng từng video. Dùng biểu tượng góc phải để xem toàn màn hình.
- Ưu tiên MP4 H.264 hoặc WebM. Codec phụ thuộc trình duyệt. Video tắt tiếng, không đồng bộ chính xác theo từng khung. Có thể gán nguồn bằng nút Đổi tệp nếu thứ tự chọn khác mong muốn.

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

Quy trình Windows khởi động SAR.exe và kiểm tra cửa sổ, sau đó dùng Playwright với Edge và thư mục đã giải nén để kiểm tra cả hai bố cục, radar, kết quả YOLO, đổi tệp, phát lại và phục hồi sau lỗi. test_station.py tạo ba video WebM thử từ ảnh bus.jpg của Ultralytics, không phân phối kèm video.

[YOLO26n](https://github.com/ultralytics/assets/releases/download/v8.4.0/yolo26n.pt) được xuất bằng ultralytics 8.4.50, torch 2.8.0 CPU, onnx 1.20.1 với YOLO("yolo26n.pt").export(format="onnx", imgsz=512, simplify=False, opset=17, device="cpu"). Mã ứng dụng và mô hình theo GNU AGPL-3.0. Thư viện và phông chữ giữ giấy phép riêng, xem dashboard/dist/NOTICE.txt.
