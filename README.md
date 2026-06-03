# 🎯 Azota Quiz Scraper

> Tool tự động cào câu hỏi từ bài thi **Azota** và dùng AI (Groq Llama) để giải, xuất ra file đáp án.  
> **Hoàn toàn miễn phí** — không cần thẻ tín dụng.

![Platform](https://img.shields.io/badge/platform-Windows-blue)
![AI](https://img.shields.io/badge/AI-Groq%20Llama%203.3-orange)
![License](https://img.shields.io/badge/license-MIT-green)

---

## 📥 Tải về

Vào tab **[Releases](../../releases)** → Tải `Azota_Scraper.exe`

> Không cần cài Python. Yêu cầu duy nhất: máy đã cài **Google Chrome**.

---

## 🚀 Hướng dẫn sử dụng

### Bước 1 — Lấy Groq API Key (miễn phí, ~2 phút)

1. Vào **[console.groq.com](https://console.groq.com)** → Đăng nhập bằng Gmail
2. Chọn **API Keys** → **Create API Key**
3. Copy key (bắt đầu bằng `gsk_...`)

> 💡 Groq cấp **14.400 request/ngày miễn phí** — đủ dùng hàng ngày mà không lo hết quota.

---

### Bước 2 — Mở app và nhập thông tin

Chạy `Azota_Scraper.exe`:

```
┌─ Azota Quiz Scraper ──────────────────────────────┐
│  URL bài thi Azota:                                │
│  [________________________________________________]│
│                                                    │
│  Model AI: [ Llama 3.3 70B (Mạnh nhất)         ▼] │
│                                                    │
│  Groq API Key (console.groq.com — Miễn phí):      │
│  [************************************************]│
│  🔒 Key đã được lưu bảo mật        [🗑 Xóa key]   │
│                                                    │
│              [▶  Start Scraping]                   │
│  Sẵn sàng.                                         │
└────────────────────────────────────────────────────┘
```

| Trường | Nội dung |
|--------|---------|
| **URL bài thi** | Link bài thi Azota (vd: `https://azota.vn/vi/test/take-test/...`) |
| **Model AI** | Chọn model (mặc định Llama 3.3 70B là tốt nhất) |
| **Groq API Key** | Dán key vào — **key được lưu tự động**, lần sau không cần nhập lại |

---

### Bước 3 — Nhấn Start Scraping

Tool tự động:
1. Mở Chrome điều hướng đến bài thi
2. **Chờ bạn đăng nhập Azota** (nếu chưa đăng nhập)
3. Khi đề thi hiện ra → cào toàn bộ câu hỏi
4. Gửi lên Groq AI (1 request duy nhất)
5. Lưu file đáp án

---

### Bước 4 — Xem file đáp án

File lưu tự động vào thư mục **`DapAn\`** cạnh file exe:

```
Azota_Scraper.exe
DapAn\
├── Kiem_tra_Lich_su_Chuong_3.txt
└── Bai_thi_Dia_ly.txt
```

**Ví dụ nội dung file:**
```
=== Kiểm tra Lịch sử Chương 3 ===
Tổng: 28 câu | Model: Llama 3.3 70B
═══════════════════════════════════════════════════════

Câu 1: B — Cuộc kháng chiến chống Pháp kết thúc năm 1954...
Câu 2: A — Vì...
Câu 3: a-Đúng, b-Sai, c-Đúng, d-Sai — Vì...
```

---

## 📊 So sánh Model AI

| Model | Tốc độ | Độ chính xác | Khuyến nghị |
|-------|--------|-------------|------------|
| **Llama 3.3 70B** | ~5-10s | ⭐⭐⭐⭐⭐ | ✅ Mặc định |
| Llama 3.1 8B | ~1-2s | ⭐⭐⭐ | Khi cần nhanh |
| Gemma 2 9B | ~3-5s | ⭐⭐⭐ | Dự phòng |

---

## ❓ FAQ

**Q: API Key có bị lộ không?**  
A: Không. Key được lưu trong **Windows Credential Manager** (bảo mật hệ thống), không lưu vào file text. Nhấn 🗑 để xóa bất kỳ lúc nào.

**Q: Có bị rate limit không?**  
A: Không. Tool gửi **1 API call duy nhất** cho toàn bộ bài thi. Groq cho phép 14.400 request/ngày miễn phí.

**Q: Chrome không mở được?**  
A: Cập nhật Chrome lên phiên bản mới nhất. Tool tự nhận diện ChromeDriver tương thích.

**Q: Không cào được câu hỏi?**  
A: Azota có thể đã cập nhật giao diện. Vui lòng mở [Issues](../../issues) để báo cáo.

**Q: Tool có tự điền đáp án vào Azota không?**  
A: Không. Tool chỉ xuất file đáp án để tham khảo.

---

## 🛠️ Build từ source

```bash
# Clone repo
git clone https://github.com/your-username/tools-azota.git
cd tools-azota

# Cài dependencies
pip install selenium requests keyring pyinstaller

# Build exe
python -m PyInstaller --clean Azota_Scraper.spec
```

File exe xuất hiện tại `dist\Azota_Scraper.exe`.

---

## 📝 License

MIT © 2024
