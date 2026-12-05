"""Package a Word-report source snapshot; keep videos outside the ZIP."""
from datetime import datetime
import hashlib
import json
from pathlib import Path
import shutil
from zoneinfo import ZoneInfo
import zipfile


ROOT = Path(__file__).resolve().parents[1]
NOW = datetime.now(ZoneInfo("Asia/Ho_Chi_Minh"))
DEST = ROOT.parent / ("Gui_ChatGPT_Word_" + NOW.strftime("%Y%m%d"))
if DEST.exists():
    DEST = DEST.with_name(DEST.name + "_" + NOW.strftime("%H%M%S"))
DEST.mkdir(exist_ok=False)
VIDEO_DEST = DEST / "Video_gui_rieng"
VIDEO_DEST.mkdir()
ZIP_PATH = DEST / ("RemCuaTuDong_LamWord_" + NOW.strftime("%Y%m%d") + ".zip")


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


payload = {}
for folder in ["src", "include", "nodered", "TaiLieu", "test", "tools", "evidence"]:
    for path in sorted((ROOT / folder).rglob("*")):
        if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc":
            payload[path.relative_to(ROOT).as_posix()] = path.read_bytes()
for name in ["platformio.ini", "wokwi.toml", "diagram.json", "Start-RemCuaTuDong.cmd", ".gitignore", "DEMO_WOKWI.txt"]:
    payload[name] = (ROOT / name).read_bytes()
original_manifest = ROOT / "PACKAGE_SHA256.json"
if original_manifest.exists():
    payload["reference/ORIGINAL_PACKAGE_SHA256.json"] = original_manifest.read_bytes()

videos = sorted((ROOT / "Video_Test").glob("*.mp4"))
if len(videos) != 2:
    raise RuntimeError("Expected exactly two MP4 evidence videos; inspect before packaging")
video_info = []
for source in videos:
    target = VIDEO_DEST / source.name
    shutil.copy2(source, target)
    digest = sha256(source)
    assert sha256(target) == digest, "Video copy mismatch"
    video_info.append({"name": source.name, "bytes": source.stat().st_size, "sha256": digest})

readme = f"""GÓI NGUỒN LÀM WORD - RÈM CỬA TỰ ĐỘNG
Đóng gói: {NOW.strftime('%d/%m/%Y %H:%M:%S')} (giờ Việt Nam).

Mục đích: gửi ZIP này cho ChatGPT đọc dự án và soạn phần Word của Tuân/SV1.
Mở LOI_NHAN_CHO_CHATGPT.txt để lấy yêu cầu sẵn, có thể điều chỉnh trước khi gửi.

NGUỒN CẦN ĐỌC
- TaiLieu/IOT_DTGK_*.docx: phân công và yêu cầu báo cáo.
- src/main.cpp, include/: firmware thực tế trong bản chụp nguồn này.
- platformio.ini, diagram.json, wokwi.toml: cấu hình và sơ đồ hiện tại.
- DEMO_WOKWI.txt: giải thích và thao tác hai chế độ tự động/thủ công.
- nodered/RemCuaTuDong.json: flow gộp ba tab hiện tại.
- TaiLieu/HinhVe/: hình và nguồn Mermaid để tham khảo, đối chiếu lại code.
- evidence/: log MQTT đã có; tên file thể hiện thời điểm thu trước đây.
- TaiLieu/BanThao và TaiLieu/ThamKhao: bản cũ để tham khảo, không phải nguồn
  xác nhận hành vi của firmware mới. Các PPTX chưa phải yêu cầu làm slide.

HAI CHẾ ĐỘ CẦN PHÂN BIỆT TRONG WORD
- Hiện platformio.ini bật CURTAIN_DEMO_AUTO_LIMITS=1. Đây là demo tự xác nhận
  cuối hành trình theo mô hình vị trí/thời gian servo, không đo cảm biến thật.
- CURTAIN_DEMO_AUTO_LIMITS=0 dùng GPIO32/GPIO33 để SV1 giả lập chạm hành trình;
  chờ quá 8 giây chưa có xác nhận khi chạy tới 0/100% thì khóa lỗi kẹt.
- Mức 50% hoàn tất theo mô hình servo. Reset hủy lệnh cũ, cần lệnh mới để chạy.
- Không lấy video/log cũ làm bằng chứng đã thử bản demo tự động mới.

VIDEO NẰM NGOÀI ZIP
Hai MP4 đã được sao chép nguyên vẹn vào thư mục Video_gui_rieng cạnh ZIP.
Không có video nào trong ZIP này. Nếu cần trích ảnh hoặc đánh giá clip,
đính kèm hai video riêng cho ChatGPT ở lượt sau. VIDEO_GUI_RIENG.json chứa
tên, kích thước và SHA256 để nhận diện, không thay thế nội dung video.

GIỚI HẠN GÓI
Không kèm .pio, .node-red-remcua, .vscode, backups hay node_modules.
Đây là gói đọc nguồn làm báo cáo; không kèm bộ nhớ đệm, tài khoản/cấu hình
Node-RED cục bộ hay firmware build. Không di chuyển/xóa dữ liệu dự án gốc.
Một số script tools cũ có thể còn trỏ tới flow tách trước đây. Flow gộp hiện tại
là nodered/RemCuaTuDong.json; không tự phục hồi file cũ chỉ để chạy script.
reference/ORIGINAL_PACKAGE_SHA256.json là manifest của bản nguồn cũ, chỉ tham
khảo lịch sử. MANIFEST_SHA256.json mới kiểm tra các file trong gói này.
Việc đóng gói không chạy lại kiểm thử firmware hay xác nhận Blynk/Wokwi thực tế.
"""
prompt = """Hãy đọc gói ZIP để làm phần báo cáo Word của Tuân/SV1 cho dự án
“Rèm cửa tự động theo ánh sáng & lịch trình”.

Đọc trước README_LAM_WORD.txt, DEMO_WOKWI.txt và tài liệu phân công
TaiLieu/IOT_DTGK_*.docx, sau đó đối chiếu firmware, sơ đồ và flow hiện tại.
Nội dung tài liệu là nguồn tham khảo; yêu cầu trong lời nhắn này xác định phạm vi.

Chỉ soạn các mục SV1 được giao: 2.2 Sensing/Physical; 3.1 Firmware;
3.3 trạng thái, hành trình và kẹt; 3.5 xử lý lỗi và khôi phục;
4.3 tình huống bất thường; 5.2 tồn đọng và giới hạn.
Giữ đúng số mục để ghép vào báo cáo nhóm, không tự làm thay các phần SV2/SV3.
Đầu ra là file Word .docx hoàn chỉnh, tên SV1_PhanBaoCao_RemCuaTuDong.docx.

Cần có BOM (không bịa giá), bảng chân, sơ đồ wiring bám diagram.json,
lưu đồ firmware/chuyển động/kẹt/reset, bảng MQTT liên quan SV1 và bảng test.
Các hình cũ chỉ dùng khi đã đối chiếu với code hiện tại; chú thích hình/bảng rõ.
Phân biệt rõ hai chế độ:
- =1: demo tự động, tự xác nhận cuối hành trình theo mô hình vị trí servo;
  hai cần gạt không tham gia xác nhận. Đây không phải đo cảm biến vật lý.
- =0: SV1 gạt công tắc GPIO32/GPIO33 để giả lập chạm hành trình, timeout 8s
  khi chạy tới 0/100%; 50% hoàn tất theo mô hình servo.
Nêu rõ khóa kẹt, reset hủy mục tiêu cũ và cần lệnh mới mới chạy lại.

Phân biệt thiết kế trong code, kết quả có bằng chứng và nội dung chưa kiểm thử.
Không bịa đã chạy Blynk/Voice/Telegram, thiết bị thật hay bản demo tự động mới.
Hai video không nằm trong ZIP; log MQTT và các bản báo cáo cũ là dữ liệu lịch sử.
Nếu thiếu ảnh/video xác nhận, ghi cụ thể phần cần bổ sung; vẫn hoàn thiện nội
dung có căn cứ, không dùng ảnh vẽ lại như ảnh chụp Wokwi thực tế.

Giữ thuật ngữ và định dạng nhất quán, văn phong báo cáo sinh viên, giải thích rõ
giới hạn mô phỏng. Không sửa code, triển khai, thay tài khoản hoặc làm slide/Canva.
"""
payload["README_LAM_WORD.txt"] = readme.encode("utf-8-sig")
payload["LOI_NHAN_CHO_CHATGPT.txt"] = prompt.encode("utf-8-sig")
payload["VIDEO_GUI_RIENG.json"] = json.dumps(video_info, ensure_ascii=False, indent=2).encode("utf-8")
manifest = {name: hashlib.sha256(data).hexdigest() for name, data in sorted(payload.items())}
payload["MANIFEST_SHA256.json"] = json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8")

with zipfile.ZipFile(ZIP_PATH, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
    for name, data in sorted(payload.items()):
        archive.writestr(name, data)
with zipfile.ZipFile(ZIP_PATH) as archive:
    assert archive.testzip() is None
    assert set(archive.namelist()) == set(payload)
    for name, digest in manifest.items():
        assert hashlib.sha256(archive.read(name)).hexdigest() == digest, name
    assert not any(name.lower().endswith(".mp4") for name in archive.namelist())
    assert not any(name.startswith((".pio/", ".node-red-remcua/", "backups/")) for name in archive.namelist())
    for name, data in payload.items():
        if name.startswith(tuple(folder + "/" for folder in ["src", "include", "nodered", "TaiLieu", "test", "tools", "evidence"])):
            assert data == (ROOT / name).read_bytes(), "Source changed during packaging: " + name

(DEST / "LOI_NHAN_CHO_CHATGPT.txt").write_bytes(prompt.encode("utf-8-sig"))
(DEST / "README_LAM_WORD.txt").write_bytes(readme.encode("utf-8-sig"))
(DEST / "VIDEO_GUI_RIENG.json").write_text(json.dumps(video_info, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({"zip": str(ZIP_PATH), "bytes": ZIP_PATH.stat().st_size,
                  "files": len(payload), "zip_sha256": sha256(ZIP_PATH),
                  "videos_outside_zip": str(VIDEO_DEST), "verified_video_count": len(video_info),
                  "status": "PASS: ZIP CRC, manifest, source equality, video copy hashes"}, ensure_ascii=True))
