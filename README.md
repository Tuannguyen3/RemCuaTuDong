# Rèm cửa tự động theo ánh sáng và lịch trình

**ESP32 · Wokwi · MQTT · Node-RED · Blynk**

Đồ án IoT sử dụng ESP32 trong Wokwi để mô phỏng rèm cửa có thể điều khiển độ mở từ 0–100%. Node-RED nhận dữ liệu cảm biến, xử lý lịch và phân xử các yêu cầu; Blynk cung cấp giao diện theo dõi và điều khiển. Dự án có mô phỏng công tắc hành trình, lỗi kẹt, khóa chuyển động và reset lỗi.

[Cách chạy](#8-cách-chạy-trên-windows) · [Hướng dẫn demo](TaiLieu/HUONG_DAN_DEMO.md) · [Giao tiếp MQTT](#6-mqtt) · [Kiểm thử](#9-kiểm-thử-và-giới-hạn-minh-chứng)

## 1. Kiến trúc

```mermaid
flowchart LR
    App[Blynk app] <--> Cloud[Blynk Cloud]
    Cloud <--> NR[Node-RED]
    Voice[Trang voice trên localhost] --> NR
    NR <--> Broker[MQTT broker]
    Broker <--> ESP[ESP32 trong Wokwi]
    LDR[LDR] --> ESP
    DHT[DHT22] --> ESP
    Limits[Công tắc hành trình và reset] --> ESP
    ESP --> Servo[Servo mô phỏng rèm]
    NR <--> Telegram[Telegram - tùy chọn]
```

- **ESP32:** đọc cảm biến, nhận lệnh MQTT, điều khiển servo, quản lý chuyển động và khóa lỗi, lưu trạng thái trong NVS.
- **Node-RED:** xử lý ánh sáng, nhiệt độ, lịch, lệnh tay; theo dõi phản hồi từ ESP32 và chuyển dữ liệu lên Blynk.
- **Blynk:** gửi yêu cầu độ mở, hiển thị cảm biến và trạng thái thiết bị báo về. Firmware không kết nối Blynk trực tiếp.
- **Voice:** trình duyệt nhận dạng giọng nói tiếng Việt; Node-RED đối chiếu câu mẫu để tạo yêu cầu đóng hết, mở nửa hoặc mở hết.
- **Telegram:** nhánh truy vấn trạng thái và cảnh báo kẹt; tab mặc định tắt, cần cấu hình riêng.

## 2. Phân công

| Thành viên | Phần phụ trách |
| --- | --- |
| Tuân — SV1 | Firmware, Wokwi, servo, hành trình, mô phỏng kẹt, khóa/reset và phản hồi MQTT |
| Thương — SV2 | Node-RED, cảm biến, lịch, bộ phân xử và ghép firmware |
| Uyên — SV3 | Blynk, voice, Telegram và tổng hợp minh chứng/báo cáo |

Cả nhóm phối hợp kiểm thử Blynk/Voice → Node-RED → ESP32 → servo → phản hồi. Yêu cầu chi tiết nằm trong file phân công `TaiLieu/IOT_DTGK_*.docx`.

## 3. Phần cứng mô phỏng và bảng chân

| Thành phần | Chân ESP32 | Chức năng |
| --- | --- | --- |
| LDR | GPIO34 | Đọc ADC ánh sáng |
| Servo | GPIO18 | PWM điều khiển góc |
| DHT22 | GPIO21 | Nhiệt độ và độ ẩm |
| Công tắc lỗi LDR | GPIO27 | LOW để giả lập lỗi đọc LDR |
| Hành trình mở hết | GPIO32 | LOW khi tác động, dùng trong chế độ công tắc |
| Hành trình đóng hết | GPIO33 | LOW khi tác động, dùng trong chế độ công tắc |
| Nút RESET JAM | GPIO25 | Nhấn để xóa lỗi; phím tắt Wokwi: `R` |
| UART2 | RX16 / TX17 | Log 115200 baud |

Sơ đồ nối dây: `diagram.json`. Wokwi lấy firmware từ `.pio/build/esp32dev/` theo `wokwi.toml`.

| Độ mở | Góc servo | Trạng thái khi hoàn tất |
| --- | --- | --- |
| 0% | 90° | `CLOSED` |
| 50% | 45° | `PARTIAL` |
| 100% | 0° | `OPEN` |

Vị trí được mô hình hóa theo bước 1 điểm phần trăm mỗi 40 ms; toàn hành trình khoảng 4 giây. Các mức giữa hoàn tất theo mô hình góc/thời gian, chưa có encoder đo vị trí rèm thực.

## 4. Luật điều khiển

Thứ tự phân xử tại Node-RED: **khóa kẹt → lệnh tay → lịch còn hiệu lực → nhiệt độ → ánh sáng**.

- **Ánh sáng:** ADC ≤1400 yêu cầu đóng, ADC ≥2200 yêu cầu mở; khoảng giữa không tạo yêu cầu đổi trạng thái. Điều kiện cần ổn định khoảng 3 giây. Trong mô hình LDR này, ánh sáng mạnh làm ADC giảm. Đây là ngưỡng ADC, không phải giá trị lux.
- **Dữ liệu ADC cũ:** Node-RED hủy thời gian chờ khi quá 5 giây không có ADC. Dữ liệu trở lại cần được xét ổn định lại.
- **Nhiệt độ:** ≥30°C bật trạng thái nóng và yêu cầu đóng; ≤28°C bỏ trạng thái nóng; khoảng 28–30°C giữ trạng thái trước. Độ ẩm dùng để theo dõi.
- **Lệnh tay Blynk/Voice:** giữ ưu tiên trong 30 giây. Hết hạn, bộ điều khiển xét lại các nguồn còn hiệu lực.
- **Lịch:** mặc định mở 06:00, đóng 18:00 theo `Asia/Ho_Chi_Minh`; yêu cầu có hiệu lực 60 giây. Lịch có sổ ghi nhận để hạn chế phát lặp và không chạy bù mốc đã qua khi bộ lịch khởi động. Việc lưu qua khởi động lại phụ thuộc context storage của Node-RED.
- **Heartbeat:** Node-RED gửi `ALIVE` mỗi 2 giây. Khi mất MQTT hoặc quá 7 giây không nhận heartbeat hợp lệ, ESP32 chuyển sang xét ánh sáng cục bộ, nếu không đang chạy hoặc bị khóa/chờ lệnh.
- **Phản hồi:** Node-RED dùng JSON trạng thái hợp lệ và mới để xác nhận hoàn tất. Hết thời gian đợi ACK mặc định 30 giây thì chặn phát lệnh tiếp; kiểm tra thiết bị rồi dùng `Resync` và gửi yêu cầu mới. Không tự thử lại chuyển động.

## 5. Hai chế độ hành trình

Trong `platformio.ini`, source hiện đặt:

```ini
build_flags = -DCURTAIN_DEMO_AUTO_LIMITS=1
```

### Demo tự động — `=1`

Servo hoàn tất 0/100% theo mô hình vị trí/thời gian, không cần gạt GPIO32/33. Tín hiệu hành trình gửi MQTT cũng được suy ra từ mô hình. Hai công tắc hành trình trên sơ đồ không tham gia xác nhận trong chế độ này.

**Chế độ này không đo công tắc vật lý và không chứng minh phát hiện kẹt cơ khí.** Lỗi LDR giả lập và nút reset vẫn có chức năng riêng.

### Kiểm thử công tắc — `=0`

Dừng Wokwi, đổi cờ thành `=0`, build thành công rồi chạy lại Wokwi:

- Mở hết cần công tắc GPIO32 xác nhận; đóng hết cần GPIO33 xác nhận.
- Quá 8 giây chưa có xác nhận đầu hành trình tương ứng: `ENDPOINT_TIMEOUT`, khóa `JAMMED`.
- Cả hai công tắc cùng tác động: `LIMIT_CONFLICT`.
- Mức 50% vẫn hoàn tất theo mô hình, không chờ công tắc cuối hành trình.
- Khi lỗi, ngừng phát PWM, hủy đích cũ và chặn chuyển động mới.
- Reset chỉ xóa lỗi nếu điều kiện cho phép và đưa thiết bị về trạng thái chờ; phải gửi lệnh MQTT mới để chạy tiếp.

NVS lưu trạng thái chuyển động trước khi áp dụng PWM. Nếu khởi động lại sau khi bị gián đoạn lúc đang chạy hoặc còn khóa lỗi, firmware vào `INTERRUPTED`. Lỗi lưu trạng thái có thể gây khóa `STORAGE`.

Thao tác demo và kiểm thử công tắc: [Hướng dẫn demo](TaiLieu/HUONG_DAN_DEMO.md).

## 6. MQTT

Broker mặc định: **`broker.hivemq.com:1883`**. ESP32 và Node-RED phải dùng cùng broker và đúng topic; với cấu hình Internet này, hai bên không bắt buộc cùng Wi-Fi.

| Topic | Chiều truyền | Payload |
| --- | --- | --- |
| `remcuatudong/command` | Node-RED → ESP32 | `OPEN`, `CLOSE`, `SET:0` … `SET:100`; cũng nhận JSON gọn `{"position":50}` |
| `remcuatudong/command/reset` | Node-RED/công cụ → ESP32 | `RESET_JAM`, cần heartbeat hợp lệ |
| `remcuatudong/controller/heartbeat` | Node-RED → ESP32 | `ALIVE` |
| `remcuatudong/sensor/light` | ESP32 → Node-RED | ADC nguyên 0–4095 |
| `remcuatudong/sensor/temperature` | ESP32 → Node-RED | Nhiệt độ °C |
| `remcuatudong/sensor/humidity` | ESP32 → Node-RED | Độ ẩm % |
| `remcuatudong/position` | ESP32 → Node-RED | Độ mở 0–100 theo mô hình |
| `remcuatudong/status` | ESP32 → Node-RED | `OPEN`, `CLOSED`, `PARTIAL`, `MOVING_OPEN`, `MOVING_CLOSE`, `STOPPED`, `JAMMED` |
| `remcuatudong/state` | ESP32 → Node-RED | JSON trạng thái chuyển động và lỗi |
| `remcuatudong/limit/open` | ESP32 → Node-RED | `0` / `1` |
| `remcuatudong/limit/closed` | ESP32 → Node-RED | `0` / `1` |
| `remcuatudong/availability` | ESP32 → Node-RED | `ONLINE` / `OFFLINE` |
| `remcuatudong/event/jam` | ESP32 → Node-RED | `JAMMED` / `CLEARED` |
| `remcuatudong/event/fault` | ESP32 → Node-RED | `LDR_SIM_FAULT_ON` / `LDR_SIM_FAULT_OFF` |

Ví dụ trạng thái hoàn tất 50%:

```json
{"position":50,"target":50,"status":"PARTIAL","moving":false,"jammed":false,"awaiting_command":false,"limit_open":false,"limit_closed":false,"fault":"NONE"}
```

`remcuatudong/request/manual` và `remcuatudong/request/schedule` là nhãn topic của message bên trong flow đưa vào bộ phân xử; lệnh MQTT thực sự xuống ESP32 dùng `remcuatudong/command`. Lệnh chuyển động không được retain để tránh broker phát lại lệnh cũ khi kết nối lại.

Broker công cộng, topic dùng chung và kết nối MQTT cổng 1883 là cấu hình demo, chưa phải cấu hình triển khai thực tế có xác thực/TLS và namespace riêng cho từng thiết bị.

## 7. Blynk và ví dụ điều khiển

| Virtual pin | Dữ liệu | Chiều nhìn từ app |
| --- | --- | --- |
| V0 | Ánh sáng ADC | Theo dõi |
| V1 | Nhiệt độ | Theo dõi |
| V2 | Độ ẩm | Theo dõi |
| V3 | Yêu cầu độ mở 0–100% | Điều khiển |
| V4 | Trạng thái rèm | Phản hồi |
| V5 | Độ mở báo về | Phản hồi |

Virtual pin là kênh dữ liệu Blynk, không phải GPIO. Khi V3 nhận `50`, Node-RED tạo `SET:50`, đưa qua bộ phân xử rồi phát MQTT. ESP32 chạy servo và gửi trạng thái/vị trí về; Node-RED cập nhật V4/V5 từ dữ liệu thiết bị. Không sao chép trực tiếp V3 sang V5 để giả lập hoàn tất.

Flow xuất trong repo để trống token Blynk, client Blynk chưa bật; tab Telegram mặc định tắt và chưa có cấu hình tài khoản. Cần nhập thông tin thiết bị/tài khoản trên máy chạy, không commit token.

## 8. Cách chạy trên Windows

Cần VS Code với PlatformIO IDE, Wokwi for VS Code, Node.js/npm và Python 3 nếu chạy các công cụ Python. Node-RED launcher hiện hướng dẫn phiên bản `5.0.7`; palette khóa theo `nodered/package-lock.json` gồm Blynk IoT `1.0.2` và Telegram bot `19.0.3`.

1. Build firmware trong thư mục repo:

   ```powershell
   pio run -e esp32dev
   ```

   Nếu `pio` chưa có trong PATH, dùng nút **PlatformIO: Build** trong VS Code. Build tạo `firmware.bin` và `firmware.elf` cho Wokwi.

2. Cài Node-RED nếu máy chưa có:

   ```powershell
   npm install -g node-red@5.0.7
   ```

3. Chạy `Start-RemCuaTuDong.cmd`. Launcher tạo profile riêng `.node-red-remcua`, cài palette và sao chép flow lần đầu. Giữ cửa sổ terminal mở.
4. Mở editor `http://127.0.0.1:1880`. Nếu cổng 1880 đang được dùng, dừng phiên cũ trước. Chỉ để một bộ điều khiển rèm hoạt động.
5. Mở cấu hình client Blynk trong flow, nhập thông tin thiết bị của bạn, bật client và Deploy. Tạo datastream/widget V0–V5 tương ứng. Nếu dùng Telegram, cấu hình bot token cùng danh sách người/chat được phép rồi bật tab.
6. Trong VS Code chạy **Wokwi: Start Simulator**. Kiểm tra Wi-Fi/MQTT và heartbeat. Thử V3: `0 → 50 → 100 → 50 → 0`, chờ phản hồi từng mức.
7. Voice nằm ở `http://127.0.0.1:1880/smartcurtain-voice`, mở trên cùng máy Node-RED bằng trình duyệt hỗ trợ nhận dạng giọng nói, cho phép micro. Thử “đóng rèm”, “mở nửa rèm”, “mở hết rèm”. Đường nhận dạng phụ thuộc trình duyệt/dịch vụ, không chạy trên ESP32.

Launcher giữ flow đang chỉnh trong profile cục bộ. Sau khi thay source flow, dùng Import trong editor để nạp bản `nodered/RemCuaTuDong.json`; tránh tạo thêm controller/heartbeat trùng. Mọi thay đổi cờ firmware cần build và khởi động lại Wokwi.

## 9. Kiểm thử và giới hạn minh chứng

```powershell
python test/run_host_tests.py
node test/team_regression.cjs
```

- Host tests biên dịch mô hình C++ và fixture callback trên máy tính, kiểm tra parser/vị trí, chuyển động, hai chế độ hành trình, khóa/reset và cấu trúc sơ đồ/flow. Cần compiler C++: MSVC Build Tools, g++ hoặc clang++.
- Regression tests kiểm tra logic flow và tích hợp bằng harness JavaScript: cấu trúc, ưu tiên, lịch, dữ liệu cũ, phản hồi và các nhánh ứng dụng.
- `node test/team_nodered_runtime.cjs` là kiểm thử bổ sung dùng Node-RED thực trên loopback với broker/thiết bị mô phỏng; cần Node-RED đã cài. Kết quả sinh vào `test/NODE_RED_RUNTIME_RESULT.json`.
- Các kiểm thử cục bộ không thay thế chạy Blynk/Voice/Telegram → Node-RED → Wokwi, kiểm thử phần cứng hoặc clip minh chứng. Log/video lịch sử không xác nhận hành vi của bản firmware mới.

Kiểm tra cục bộ ngày 05/12/2026: bộ host tests chạy thành công và 27 regression checks của flow đều đạt. Lần chuẩn bị repo này chưa chạy lại kiểm thử Blynk/Wokwi trực tiếp.

Trước khi demo cần kiểm tra luồng 0/50/100%, công tắc/timeout trong chế độ `=0`, khóa lỗi khi vẫn gửi lệnh, reset rồi lệnh mới, mất heartbeat và kết nối lại. Nút lỗi LDR chỉ tạo lỗi mô phỏng, chưa tự chẩn đoán mọi hỏng hóc cảm biến. Servo SG90 trong mô hình không đại diện đầy đủ cho động cơ, tải và cơ cấu phanh của rèm thật.

## 10. Cấu trúc repo

```text
RemCuaTuDong/
├── src/main.cpp               Firmware ESP32, MQTT, cảm biến, NVS
├── include/                   Logic ánh sáng, vị trí, chuyển động và khóa/reset
├── nodered/                   Flow gộp Main/Telegram/Voice và cấu hình palette
├── test/                      Host tests và kiểm thử Node-RED
├── tools/                     Launcher, công cụ đóng gói và ghi log MQTT
├── TaiLieu/
│   ├── HUONG_DAN_DEMO.md       Demo Blynk, công tắc hành trình và thử kẹt
│   ├── HinhVe/                Hình và nguồn sơ đồ Mermaid tham khảo
│   └── IOT_DTGK_*.docx        Phân công và yêu cầu đồ án
├── platformio.ini             Board, thư viện và cờ demo
├── diagram.json               Sơ đồ Wokwi
├── wokwi.toml                 Đường dẫn firmware Wokwi
├── Start-RemCuaTuDong.cmd      Khởi động Node-RED trên Windows
└── README.md                  Tổng quan và cách chạy dự án
```

Repo không chứa video, profile tài khoản Node-RED, token, dependency đã cài, build outputs, backup, bản thảo báo cáo cũ hay log/kết quả kiểm thử sinh tự động. Các dữ liệu cục bộ đó được loại bằng `.gitignore`.
