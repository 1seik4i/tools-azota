import tkinter as tk
from tkinter import ttk, messagebox
import threading
import traceback
import requests
import re
import time
import sys
import os
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

try:
    import keyring
    KEYRING_AVAILABLE = True
except ImportError:
    KEYRING_AVAILABLE = False

KEYRING_SERVICE = "AzotaScraperGroq"

GROQ_MODELS = {
    "Llama 3.3 70B (Mạnh nhất)": "llama-3.3-70b-versatile",
    "Llama 3.1 8B (Nhanh nhất)": "llama-3.1-8b-instant",
    "Gemma 2 9B":                 "gemma2-9b-it",
}

# ─────────────── JavaScript cào câu hỏi ──────────────────────────────────
JS_SCRAPER = """
var results = [];
var labels  = document.querySelectorAll('.question-standalone-label');
var qboxes  = document.querySelectorAll('.question-standalone-content-box');
var answers = document.querySelectorAll('.list-answer');
var total   = Math.min(labels.length, answers.length);

function cleanText(el) {
    if (!el) return '';
    var html = el.innerHTML.replace(/<br\\s*\\/?>/gi, ' ');
    var tmp  = document.createElement('div');
    tmp.innerHTML = html;
    return (tmp.textContent || tmp.innerText || '')
        .replace(/[\\r\\n\\t]+/g, ' ')
        .replace(/\\s{2,}/g, ' ')
        .trim();
}

for (var i = 0; i < total; i++) {
    var label  = labels[i] ? labels[i].textContent.replace(/\\s+/g, ' ').trim() : '';
    var qbox   = qboxes[i*2] || qboxes[i] || null;
    var q_text = qbox ? cleanText(qbox) : '';
    var aBlock = answers[i];

    var subItems    = aBlock.querySelectorAll('.item-answer');
    var isTrueFalse = subItems.length > 0 &&
                      (aBlock.innerText||'').includes('Đúng') &&
                      (aBlock.innerText||'').includes('Sai');

    if (isTrueFalse) {
        var subs = [];
        for (var j = 0; j < subItems.length; j++) {
            var ce = subItems[j].querySelector('.answer-content');
            subs.push(ce ? cleanText(ce) : '');
        }
        results.push({ type: 'true_false', label: label, q_text: q_text, sub_questions: subs });
    } else {
        var opts    = [];
        var letters = ['A','B','C','D','E'];
        var itemEls = aBlock.querySelectorAll('.item-answer');
        for (var k = 0; k < itemEls.length; k++) {
            var btn = itemEls[k].querySelector('button');
            var cnt = itemEls[k].querySelector('.answer-content');
            opts.push((btn ? btn.textContent.trim() : letters[k]) + '. ' + (cnt ? cleanText(cnt) : ''));
        }
        results.push({ type: 'multiple_choice', label: label, q_text: q_text, options: opts });
    }
}
return results;
"""


def get_output_dir():
    """Lưu file đáp án vào thư mục DapAn/ cạnh file exe."""
    if getattr(sys, "frozen", False):
        base = os.path.dirname(sys.executable)
    else:
        base = os.path.dirname(os.path.abspath(__file__))
    folder = os.path.join(base, "DapAn")
    os.makedirs(folder, exist_ok=True)
    return folder


class QuizScraperApp:
    QUESTION_CSS = ".question-standalone-content-box"

    def __init__(self, root):
        self.root = root
        self.root.title("Azota Quiz Scraper")
        self.root.geometry("500x280")
        self.root.resizable(False, False)
        self._build_ui()
        self._load_key()

    # ─────────────────────── UI ───────────────────────────────────────────
    def _build_ui(self):
        f = ttk.Frame(self.root, padding=20)
        f.pack(fill=tk.BOTH, expand=True)

        # URL
        ttk.Label(f, text="URL bài thi Azota:", font=("Arial", 10, "bold")).pack(anchor=tk.W)
        self.url_var = tk.StringVar()
        ttk.Entry(f, textvariable=self.url_var, width=56).pack(fill=tk.X, pady=(2, 10))

        # Model
        mf = ttk.Frame(f)
        mf.pack(fill=tk.X, pady=(0, 8))
        ttk.Label(mf, text="Model AI:", font=("Arial", 10, "bold")).pack(side=tk.LEFT)
        self.model_var = tk.StringVar(value=list(GROQ_MODELS.keys())[0])
        ttk.Combobox(mf, textvariable=self.model_var,
                     values=list(GROQ_MODELS.keys()), state="readonly", width=36
                     ).pack(side=tk.LEFT, padx=(6, 0))

        # API Key
        ttk.Label(f, text="Groq API Key  (lấy miễn phí tại console.groq.com):",
                  font=("Arial", 10, "bold")).pack(anchor=tk.W)
        self.key_var = tk.StringVar()
        ttk.Entry(f, textvariable=self.key_var, width=56, show="*").pack(fill=tk.X, pady=(2, 4))

        # Key status row
        kr = ttk.Frame(f)
        kr.pack(fill=tk.X, pady=(0, 10))
        self.key_lbl = tk.Label(kr, text="", font=("Arial", 8, "italic"), fg="gray", anchor="w")
        self.key_lbl.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.del_btn = ttk.Button(kr, text="🗑 Xóa key", command=self._delete_key, width=12)
        self.del_btn.pack(side=tk.RIGHT)

        # Start
        self.start_btn = ttk.Button(f, text="▶  Start Scraping", command=self._start)
        self.start_btn.pack(pady=(0, 8))

        # Status
        self.status_var = tk.StringVar(value="Sẵn sàng.")
        self.status_lbl = tk.Label(f, textvariable=self.status_var,
                                   font=("Arial", 9, "italic"), fg="gray",
                                   wraplength=470, justify="left")
        self.status_lbl.pack(fill=tk.X)

    def _set_status(self, msg, color="gray"):
        self.root.after(0, lambda: [self.status_var.set(msg),
                                    self.status_lbl.config(fg=color)])

    def _set_btn(self, state):
        self.root.after(0, lambda: self.start_btn.config(state=state))

    def _alert(self, title, msg, error=False):
        fn = messagebox.showerror if error else messagebox.showinfo
        self.root.after(0, lambda: fn(title, msg))

    # ─────────────── Keyring ──────────────────────────────────────────────
    def _load_key(self):
        if not KEYRING_AVAILABLE:
            return
        k = keyring.get_password(KEYRING_SERVICE, "groq")
        if k:
            self.key_var.set(k)
            self.key_lbl.config(text="🔒 Key đã được lưu bảo mật", fg="#27ae60")
            self.del_btn.config(state=tk.NORMAL)
        else:
            self.key_lbl.config(text="Chưa có key — nhập key để bắt đầu", fg="gray")
            self.del_btn.config(state=tk.DISABLED)

    def _save_key(self, k):
        if KEYRING_AVAILABLE and k:
            keyring.set_password(KEYRING_SERVICE, "groq", k)
            self.key_lbl.config(text="🔒 Key đã được lưu bảo mật", fg="#27ae60")
            self.del_btn.config(state=tk.NORMAL)

    def _delete_key(self):
        if KEYRING_AVAILABLE:
            try:
                keyring.delete_password(KEYRING_SERVICE, "groq")
            except Exception:
                pass
        self.key_var.set("")
        self.key_lbl.config(text="Đã xóa key", fg="#e74c3c")
        self.del_btn.config(state=tk.DISABLED)

    # ─────────────── Start ────────────────────────────────────────────────
    def _start(self):
        url = self.url_var.get().strip()
        key = self.key_var.get().strip()
        if not url:
            messagebox.showwarning("Lỗi", "Vui lòng nhập URL bài thi.")
            return
        if not key:
            messagebox.showwarning("Lỗi", "Vui lòng nhập Groq API Key.\nLấy miễn phí tại: console.groq.com")
            return
        self._save_key(key)
        self._set_btn(tk.DISABLED)
        self._set_status("Đang khởi tạo trình duyệt...", "blue")
        threading.Thread(target=self._scrape, args=(url, key), daemon=True).start()

    # ─────────────── Selenium scrape ──────────────────────────────────────
    def _scrape(self, url, api_key):
        try:
            opts = Options()
            opts.add_experimental_option("detach", True)
            driver = webdriver.Chrome(options=opts)
            driver.get(url)

            title = "KetQua"
            try:
                h3 = WebDriverWait(driver, 10).until(
                    EC.presence_of_element_located((By.TAG_NAME, "h3"))
                )
                raw = h3.get_attribute("textContent").strip()
                if raw:
                    title = re.sub(r'[\\/*?:"<>|]', "", raw)[:80]
            except Exception:
                pass

            self._set_status("Chờ đề thi tải xong (tối đa 10 phút)...", "orange")
            WebDriverWait(driver, 600).until(
                EC.visibility_of_element_located((By.CSS_SELECTOR, self.QUESTION_CSS))
            )
            time.sleep(1.5)

            self._set_status("Đang cào câu hỏi...", "blue")
            data = driver.execute_script(JS_SCRAPER)
            data = [q for q in data if q.get("q_text", "").strip()]

            if not data:
                self._set_status("Không tìm thấy câu hỏi!", "red")
                self._alert("Lỗi", "Không cào được câu hỏi. Kiểm tra lại trang.", error=True)
                return

            n  = len(data)
            mc = sum(1 for q in data if q["type"] == "multiple_choice")
            tf = sum(1 for q in data if q["type"] == "true_false")
            self._set_status(
                f"Đã cào {n} câu ({mc} ABCD, {tf} Đúng/Sai). Đang gửi AI...", "blue"
            )

            model_name = self.model_var.get()
            model_id   = GROQ_MODELS.get(model_name, list(GROQ_MODELS.values())[0])
            self._solve_and_save(data, title, api_key, model_id, model_name)

        except Exception as e:
            self._set_status(f"Lỗi: {str(e)[:100]}", "red")
            self._alert("Lỗi", f"{e}\n\n{traceback.format_exc()[-400:]}", error=True)
        finally:
            self._set_btn(tk.NORMAL)

    # ─────────────── AI + Save ────────────────────────────────────────────
    def _solve_and_save(self, data, title, api_key, model_id, model_name):
        n      = len(data)
        prompt = self._build_prompt(data)
        self._set_status(f"Đang gửi {n} câu lên AI ({model_name})...", "blue")
        try:
            answer_text = self._call_groq(prompt, api_key, model_id)
        except Exception as e:
            self._set_status(f"Lỗi AI: {str(e)[:100]}", "red")
            self._alert("Lỗi AI", str(e), error=True)
            return

        filename = os.path.join(get_output_dir(), f"{title}.txt")
        with open(filename, "w", encoding="utf-8") as f:
            f.write(f"=== {title} ===\n")
            f.write(f"Tổng: {n} câu | Model: {model_name}\n")
            f.write("=" * 55 + "\n\n")
            f.write(answer_text.strip() + "\n")

        self._set_status(f"✅ Xong! Đã giải {n} câu. File: {filename}", "green")
        self._alert("Thành công", f"Đã giải xong {n} câu!\nFile đáp án:\n{filename}")

    def _build_prompt(self, data):
        lines = [
            "Bạn là chuyên gia giáo dục Việt Nam. Hãy trả lời TẤT CẢ câu hỏi dưới đây.",
            "Định dạng bắt buộc:",
            "- Câu ABCD: 'Câu X: [A/B/C/D] — lý do 1 câu'",
            "- Câu Đúng/Sai: 'Câu X: a-Đúng, b-Sai, c-Đúng, d-Sai — lý do 1 câu'",
            "Trả lời theo thứ tự, mỗi câu 1 dòng.\n",
        ]
        for i, q in enumerate(data):
            label = q.get("label", f"Câu {i+1}")
            lines.append(f"--- {label} ---")
            lines.append(q.get("q_text", ""))
            if q["type"] == "multiple_choice":
                lines.extend(q.get("options", []))
            else:
                for j, s in enumerate(q.get("sub_questions", [])):
                    lines.append(f"{chr(97+j)}) {s}")
            lines.append("")
        return "\n".join(lines)

    def _call_groq(self, prompt, api_key, model_id):
        resp = requests.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={"Authorization": f"Bearer {api_key}",
                     "Content-Type": "application/json"},
            json={
                "model": model_id,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.1,
                "max_tokens": 4096,
            },
            timeout=120,
        )
        if not resp.ok:
            raise Exception(f"HTTP {resp.status_code}: {resp.text[:300]}")
        result = resp.json()
        if "error" in result:
            raise Exception(result["error"].get("message", str(result["error"])))
        return result["choices"][0]["message"]["content"]


if __name__ == "__main__":
    root = tk.Tk()
    QuizScraperApp(root)
    root.mainloop()
