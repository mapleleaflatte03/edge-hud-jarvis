# 🎤 VOICE CONTROL - HƯỚNG DẪN SỬ DỤNG

## ⚠️ **QUAN TRỌNG**

### 1. Lần Đầu Sử Dụng
- Whisper model (484 MB) sẽ **tự động download** khi nhấn `V`
- Download mất khoảng **30 giây - 2 phút** (tùy mạng)
- Chỉ download **1 lần duy nhất**, sau đó lưu vào cache

### 2. Microphone Permissions
- Windows sẽ **hỏi quyền microphone** lần đầu
- Nhớ **Allow** để voice control hoạt động
- Settings → Privacy → Microphone → cho phép Python

## 🗣️ **CÁCH NÓI LỆNH**

### ✅ Đúng Cách
- **Nói rõ ràng, từ tốc**
- **Đúng dấu** hoặc **không dấu đều được**:
  - "bật phát hiện" ✅
  - "bat phat hien" ✅
- **Tránh background noise**

### ❌ Sai Cách
- Nói quá nhanh
- Nói nhỏ quá
- Môi trường ồn
- Microphone xa quá

## 📝 **DANH SÁCH LỆNH**

### 🟢 Detection Control
| Có Dấu | Không Dấu | Action |
|--------|-----------|--------|
| "bật phát hiện" | "bat phat hien" | Enable detection |
| "tắt phát hiện" | "tat phat hien" | Disable detection |

### ⏯️ Playback Control
| Có Dấu | Không Dấu | Action |
|--------|-----------|--------|
| "tạm dừng" | "tam dung" | Pause |
| "tiếp tục" | "tiep tuc" | Resume |

### 📸 Capture
| Có Dấu | Không Dấu | Action |
|--------|-----------|--------|
| "chụp ảnh" | "chup anh" | Screenshot |
| "lưu clip" | "luu clip" | Save 10s clip |

### 🚪 System
| Có Dấu | Không Dấu | Action |
|--------|-----------|--------|
| "thoát" | "thoat" | Quit app |

## 🔧 **TROUBLESHOOTING**

### ❓ "Tôi nói nhưng không có phản ứng"

**Kiểm tra:**

1. **Microphone có hoạt động không?**
   ```
   - Vào Settings → Sound → Input
   - Test microphone
   - Xem thanh level có nhảy không
   ```

2. **Voice control đã bật chưa?**
   ```
   - Nhấn V trong HUD
   - Xem "Voice: 🎤 ON" (màu xanh, nhấp nháy)
   - Nếu "Voice: OFF" → chưa bật
   ```

3. **Model đã download xong chưa?**
   ```
   - Lần đầu cần đợi download 484MB
   - Check logs: "Whisper model loaded successfully"
   - Hoặc xem file: C:\Users\[USER]\.cache\whisper\
   ```

4. **Microphone permission?**
   ```
   - Windows Settings → Privacy → Microphone
   - Cho phép Python access microphone
   ```

### ❓ "Detection vẫn chạy sau khi nói 'tắt phát hiện'"

**Nguyên nhân:**
- Callback chưa sync đúng state
- HUD chưa update UI

**Fix đã apply:**
- ✅ Callbacks giờ sync cả `inference_thread` và `hud`
- ✅ On-screen feedback hiện lên 3 giây
- ✅ Blink effect khi voice active

### ❓ "Làm sao biết voice đã nhận lệnh?"

**Visual Feedback:**
- **Pop-up ở giữa màn hình** (3 giây):
  - 🟢 DETECTION ENABLED
  - 🔴 DETECTION DISABLED
  - ⏸️ PAUSED
  - ▶️ RESUMED
  - 📸 SCREENSHOT
  - 🎥 RECORDING 10s

- **Voice icon nhấp nháy** (góc phải):
  - 🎤 ON (màu xanh) khi voice active
  - Voice: OFF (màu xám) khi tắt

- **Console logs**:
  ```
  2025-10-31 INFO - 🟢 Detection ENABLED (voice)
  2025-10-31 INFO - Recognized: 'bật phát hiện'
  ```

## 🧪 **TEST VOICE RIÊNG**

Nếu voice không hoạt động trong HUD, test riêng:

```powershell
cd D:\CV\edge-hud-jarvis
.\venv\Scripts\python.exe test_voice.py
```

Test script sẽ:
1. Load Whisper model
2. Start microphone
3. Print mỗi lệnh nhận được

**Nếu test_voice.py hoạt động OK** → Voice controller đúng, vấn đề ở HUD integration
**Nếu test_voice.py KHÔNG hoạt động** → Vấn đề ở microphone/model

## 💡 **TIPS**

### Tăng Độ Chính Xác
1. **Nói rõ từng tiếng**:
   - ❌ "bậtphátthiện" (nhanh, dính)
   - ✅ "bật ... phát ... hiện" (rõ, tách)

2. **Microphone gần miệng** (10-30cm)

3. **Tắt nhạc/TV** khi dùng voice

4. **Dùng headset mic** (tốt hơn laptop mic)

### Debug Logs
Check logs để xem Whisper nhận diện gì:
```
logs/edge-hud-jarvis_YYYYMMDD.log

Tìm dòng:
- "Recognized text: ..."
- "Matched command: ..."
```

## 🎯 **VÍ DỤ SỬ DỤNG**

### Scenario 1: Bật/Tắt Detection
```
Bạn: "bật phát hiện"
→ Pop-up: 🟢 DETECTION ENABLED
→ Bounding boxes xuất hiện

Bạn: "tắt phát hiện"  
→ Pop-up: 🔴 DETECTION DISABLED
→ Bounding boxes biến mất
```

### Scenario 2: Pause/Resume
```
Bạn: "tạm dừng"
→ Pop-up: ⏸️ PAUSED
→ Video freeze, không detect

Bạn: "tiếp tục"
→ Pop-up: ▶️ RESUMED  
→ Video chạy lại
```

### Scenario 3: Capture
```
Bạn: "chụp ảnh"
→ Pop-up: 📸 SCREENSHOT
→ File saved: data/screenshot_TIMESTAMP.jpg

Bạn: "lưu clip"
→ Pop-up: 🎥 RECORDING 10s
→ File saved: data/clip_TIMESTAMP.mp4
```

## 📊 **PERFORMANCE**

- **Recognition time**: 1-3 giây
- **Model**: Whisper small (484 MB)
- **Accuracy**: ~80-90% (tiếng Việt)
- **Microphone**: Any (built-in hoặc external)

## ⚙️ **SETTINGS**

Để điều chỉnh voice trong code:

```python
# hud_final.py, line ~465

VoiceController(
    model_size="small",   # tiny/base/small/medium/large
    device="cpu",         # cpu hoặc cuda
    compute_type="int8"   # int8/int16/float16/float32
)
```

**Recommendations**:
- `small`: Cân bằng speed/accuracy ✅ (recommended)
- `base`: Nhanh hơn, accuracy thấp hơn
- `medium`: Chậm hơn, accuracy cao hơn

---

**🎤 Chúc bạn sử dụng voice control hiệu quả!**

*Last updated: October 31, 2025*
