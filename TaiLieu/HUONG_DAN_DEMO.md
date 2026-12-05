# Hướng dẫn demo và kiểm thử hành trình

[← Tổng quan dự án](../README.md)

Hướng dẫn thao tác Blynk → Node-RED → ESP32 trong Wokwi và kiểm thử công tắc hành trình, timeout, khóa/reset lỗi.

## 1. Chọn chế độ

| Chế độ | Cờ trong `platformio.ini` | Xác nhận cuối hành trình |
| --- | --- | --- |
| Demo tự động | `CURTAIN_DEMO_AUTO_LIMITS=1` | Suy ra từ mô hình vị trí/thời gian servo |
| Kiểm thử công tắc | `CURTAIN_DEMO_AUTO_LIMITS=0` | Gạt GPIO32/GPIO33 để giả lập chạm công tắc |

Source hiện mặc định `=1`. Mọi lần đổi cờ đều cần **dừng Wokwi → lưu file → build thành công → chạy lại Wokwi**.

Hai chế độ phục vụ hai mục đích khác nhau: demo tự động giúp thao tác độ mở trên app; chế độ công tắc dùng để kiểm thử tín hiệu hành trình và timeout. Cả hai đều là mô phỏng, chưa chứng minh khả năng phát hiện kẹt cơ khí trên động cơ thật.

## 2. Chuẩn bị

1. Build firmware theo [README](../README.md#8-cách-chạy-trên-windows).
2. Chạy `Start-RemCuaTuDong.cmd` từ thư mục gốc dự án, cấu hình client Blynk và Deploy trong Node-RED.
3. Chỉ để một controller và một heartbeat hoạt động. Để công tắc `LOI LDR (27)` ở vị trí bình thường khi thử đóng/mở.
4. Chạy **Wokwi: Start Simulator**; kiểm tra Wi-Fi, MQTT và heartbeat hợp lệ.
5. Nếu lần trước đã lưu `JAMMED`/`INTERRUPTED` hoặc dừng giữa hành trình, nhấn **RESET JAM (`R`)** rồi gửi lệnh mới. Reset hủy đích cũ; firmware không tự xóa khóa lỗi đã lưu. Không cần reset mỗi lượt đóng/mở bình thường.

## 3. Demo tự động trên Blynk

Kiểm tra [platformio.ini](../platformio.ini) có:

```ini
build_flags = -DCURTAIN_DEMO_AUTO_LIMITS=1
```

1. SV3 chọn lần lượt **0 → 50 → 100 → 50 → 0%** trên Blynk **V3**.
2. Chờ phản hồi hoàn tất ở từng mức trước khi chọn mức tiếp theo.
3. Servo tự chạy tới mức yêu cầu; không cần gạt GPIO32/GPIO33. Toàn hành trình khoảng 4 giây, nửa hành trình khoảng 2 giây.
4. Kiểm tra Blynk **V4** hiển thị trạng thái, **V5** hiển thị độ mở ESP32 báo về. V5 phải lấy từ phản hồi MQTT, không sao chép trực tiếp yêu cầu V3.

Firmware phát `position`, `status`, `state` và tín hiệu `limit/open`, `limit/closed` theo vị trí mô phỏng. Hai công tắc hành trình trên sơ đồ không tham gia xác nhận, kể cả khi còn bị gạt từ lần thử trước. Lỗi LDR GPIO27 và nút reset vẫn hoạt động riêng.

Servo SG90 giữ PWM ở góc cuối trong chế độ này để hiển thị đúng 0/50/100%.

## 4. Chuyển sang kiểm thử công tắc

1. Dừng Wokwi.
2. Trong `platformio.ini`, đổi thành:

   ```ini
   build_flags = -DCURTAIN_DEMO_AUTO_LIMITS=0
   ```

3. Lưu file, chạy **PlatformIO: Build** và chờ `SUCCESS`.
4. Chạy lại **Wokwi: Start Simulator**.
5. Kiểm tra log có dòng:

   ```text
   HANH TRINH: CONG TAC GPIO32/33 - TIMEOUT 8 GIAY
   ```

Ở chế độ này, chạy tới 0%/100% cần công tắc đích xác nhận trong 8 giây từ lúc nhận lệnh. Mức 50% hoàn tất theo mô hình servo, không chờ công tắc cuối hành trình.

### Vị trí công tắc trên sơ đồ

| Nhãn | Gạt trái | Gạt phải |
| --- | --- | --- |
| `LOI LDR (27)` | Bình thường | Giả lập lỗi LDR |
| `MO HET (32)` | Nhả | Đã chạm đầu mở hết |
| `DONG HET (33)` | Nhả | Đã chạm đầu đóng hết |

### Trình tự thao tác

1. Để `LOI LDR` bên trái, nhả cả hai công tắc hành trình về trái. Nếu đang khóa lỗi, nhấn `R` rồi gửi lệnh mới.
2. SV3 chọn **0%**. Khi servo tới góc đóng **90°**, SV1 gạt `DONG HET` sang phải; `MO HET` để trái. Thực hiện trước hạn **8 giây**; toàn hành trình thường tới góc cuối sau khoảng 4 giây.
3. Trước lượt tiếp theo, nhả `DONG HET` về trái. SV3 chọn **100%**. Khi servo tới góc mở **0°**, SV1 gạt `MO HET` sang phải trước hạn 8 giây.
4. Để thử **50%**, nhả cả hai về trái rồi chọn 50%. Servo tự dừng theo mô hình ở **45°**, không gạt công tắc cuối hành trình.
5. Không gạt cả hai hành trình sang phải đồng thời: firmware sẽ báo `LIMIT_CONFLICT` và khóa lỗi.

## 5. Kiểm thử kẹt, khóa và reset

Thực hiện trong chế độ công tắc `=0`:

| Bước | Thao tác | Kết quả cần thấy |
| --- | --- | --- |
| 1 | Nhả cả hai hành trình, gửi 0% hoặc 100% và không gạt công tắc đích | Sau 8 giây: `ENDPOINT_TIMEOUT`, trạng thái `JAMMED` |
| 2 | Tiếp tục gửi lệnh đóng/mở khi đang lỗi | Chuyển động vẫn bị khóa |
| 3 | Nhả cả hai hành trình về trái, nhấn `R` | Xóa lỗi nếu hợp lệ, rèm đứng yên và đích cũ bị hủy |
| 4 | SV3 gửi lệnh mới; SV1 xác nhận công tắc đích đúng hạn | Rèm chạy lại và hoàn tất hành trình |

Khi kiểm thử xong, dừng Wokwi, đổi cờ về `=1`, lưu, build thành công và chạy lại nếu cần tiếp tục demo tự động.

## 6. Cách giải thích khi bảo vệ

> Blynk gửi yêu cầu độ mở qua Node-RED tới ESP32. Có hai chế độ mô phỏng: demo tự động xác nhận cuối hành trình theo mô hình vị trí servo; demo thủ công dùng hai cần gạt để giả lập tín hiệu rèm chạm công tắc hành trình. Trong mô hình thật, cơ cấu rèm tác động công tắc khi tới đầu hành trình. Chế độ tự động ở đây không phải phép đo cảm biến vật lý; chế độ công tắc dùng để kiểm thử tín hiệu, timeout và khóa/reset lỗi.

## 7. Minh chứng và giới hạn

- Công tắc GPIO27 chỉ giả lập lỗi LDR, chưa tự phát hiện mọi dạng hỏng cảm biến.
- Mức 50% và tín hiệu cuối hành trình trong demo tự động là kết quả của mô hình, chưa có encoder đo vị trí rèm thực.
- Build và kiểm thử cục bộ không thay thế chạy Blynk → Node-RED → Wokwi thực tế.
- Hai video lịch sử thể hiện phiên bản trước thay đổi demo tự động; cần quay lại khi xác nhận bản mới. Video giữ ngoài Git.
- Phần kiểm thử hành trình/kẹt theo DOCX cần chạy ở chế độ `=0` và ghi nhận kết quả thực tế.
