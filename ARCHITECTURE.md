# Voice Agent Architecture Record — "Trợ lý Học vụ"

## 1. System overview

**Domain:** Hỏi đáp Quy chế Học vụ và Dịch vụ Hỗ trợ Sinh viên đại học.
**Người dùng mục tiêu:** Sinh viên đại học cần tra cứu nhanh bằng giọng nói về đăng ký tín chỉ, điểm thi, phúc khảo, học phí, học bổng, thẻ sinh viên, bảng điểm và điều kiện tốt nghiệp.
**Phạm vi:** 18 chủ đề quy chế đào tạo và dịch vụ sinh viên trong `knowledge/faq.md`. **Ngoài phạm vi:** tin tức, giá vàng, thời tiết, ẩm thực hoặc kiến thức chung không có trong tài liệu → từ chối lịch sự và gợi ý quay lại chủ đề học vụ.

```mermaid
flowchart LR
    U(["🧑 Sinh viên"]) -->|giọng nói| T1["WebRTC"]
    T1 --> VAD["Silero VAD<br/>stop 0.6s · conf 0.7"]
    VAD --> STT["Groq STT<br/>whisper-large-v3-turbo · vi"]
    STT --> LLM["Groq LLM<br/>openai/gpt-oss-20b · temp 0.2"]
    LLM <-->|search_knowledge| KB[("📚 knowledge/faq.md<br/>18 mục")]
    LLM --> TTS["Free TTS<br/>gTTS / Edge-TTS fallback · vi"]
    TTS --> T2["WebRTC"] -->|giọng nói| U
    LLM -.-> LOG[("📝 logs/transcript-*.jsonl")]

    classDef io fill:#e3f2fd,stroke:#1e88e5,color:#0d47a1
    classDef ai fill:#ede7f6,stroke:#5e35b1,color:#311b92
    classDef data fill:#fff8e1,stroke:#f9a825,color:#5d4037
    class T1,T2 io
    class VAD,STT,LLM,TTS ai
    class KB,LOG data
```

## 2. Thành phần và cấu hình chốt

| Thành phần | Provider / model | Tham số chính | Lý do chọn |
| --- | --- | --- | --- |
| 🎙️ STT | Groq `whisper-large-v3-turbo` (`STT_PROVIDER=groq`) | `AGENT_LANGUAGE=vi` | Miễn phí (free tier), độ trễ thấp (~0.30–0.34s), nhận dạng tiếng Việt chính xác cao |
| 🧠 LLM | Groq `openai/gpt-oss-20b` (qua `LLM_BASE_URL=https://api.groq.com/openai/v1`) | `temperature=0.2`, `max_tokens=400` | Gọi tool `search_knowledge` ổn định 100% (tránh lỗi `tool_use_failed` của `qwen/qwen3.8-27b`), `max_tokens=400` đủ không gian reasoning |
| 🔊 TTS | `gTTS` (`TTS_PROVIDER=gtts`, kèm `edge` fallback `gTTS` trong `services.py`) | `language=vi`, `sample_rate=24000` | Miễn phí 100%, không cần API key, ổn định (~0.4–2.3s), tránh lỗi ngắt kết nối `close code 1006` của Edge-TTS khi gọi liên tục |
| ⏱️ VAD / turn-taking | Silero VAD | `VAD_STOP_SECS=0.6`, `VAD_CONFIDENCE=0.7`, `ALLOW_INTERRUPTIONS=true` | Cân bằng giữa tốc độ phản hồi và tránh cắt lời khi sinh viên ngập ngừng |
| 📚 Knowledge base | `knowledge/faq.md` (18 mục quy chế học vụ) | `KB_TOP_K=2`, `KB_MIN_SCORE=0.2` | Top 2 đủ ngữ cảnh, giảm độ dài prompt; retrieval offline đạt 100% (18/18) |

## 3. Grounding và an toàn

```mermaid
flowchart TD
    Q["Câu hỏi từ Groq Whisper STT"] --> C{"Chào hỏi /<br/>cảm ơn?"}
    C -->|có| R1["Trả lời tự nhiên<br/>không gọi tool"]
    C -->|không| S["search_knowledge(query)"]
    S --> F{"found?"}
    F -->|true| R2["Trả lời ≤ 3 câu ngắn<br/>chỉ dựa trên results"]
    F -->|false| R3["'Xin lỗi, mình chưa có thông tin<br/>này trong tài liệu' + gợi ý"]

    classDef ok fill:#e8f5e9,stroke:#43a047,color:#1b5e20
    classDef no fill:#ffebee,stroke:#e53935,color:#b71c1c
    classDef gate fill:#fff3e0,stroke:#fb8c00,color:#e65100
    class R1,R2 ok
    class R3 no
    class C,F gate
```

- **System prompt (`src/voice_agent/prompts.py`):** bắt buộc gọi `search_knowledge` trước mọi câu hỏi kiến thức, chỉ dùng dữ liệu từ `results`, cấm markdown/emoji/gạch đầu dòng để TTS đọc tự nhiên, tối đa 3 câu ngắn.
- **Xử lý `found=false`:** yêu cầu nói *"Xin lỗi, mình chưa có thông tin này trong tài liệu."* kèm gợi ý hỏi về quy chế đào tạo hoặc dịch vụ sinh viên (khai báo thêm trong `AGENT_PERSONA`).
- **Chống rò rỉ dữ liệu & bảo mật:** `logs/transcript-*.jsonl` chỉ lưu văn bản lượt hỏi đáp và cờ `interrupted`, không lưu audio, không lưu `.env` hay API key (`mask_secret` che toàn bộ key khi in log; `.gitignore` chặn `.env` và `logs/*`).

## 4. Thí nghiệm tuning

Đo thực tế trên cùng bộ 6 câu hỏi đại diện (5 câu trong phạm vi + 1 câu ngoài phạm vi) qua pipeline `VAD_STOP_SECS + Groq Whisper STT + Groq LLM (+ search_knowledge) + gTTS`.

| # | Thay đổi so với baseline | Latency TB (s) | Số lần bị cắt lời | Đúng / tổng | Nhận xét |
| --- | --- | ---: | ---: | ---: | --- |
| 0 | Baseline (`VAD=0.2s`, `qwen/qwen3.8-27b`, `temp=0.3`, `max_tokens=300`, `top_k=3`) | 2.62 | 0 *(mô phỏng)* | 6/6 *(lượt 1)*, 3/6 *(lượt 2 lỗi tool)* | Phản hồi nhanh nhất nhưng model hay gọi sai tên tool (`search_khanh`, `search_kbound` → HTTP 400 `tool_use_failed`) và `VAD=0.2s` dễ cắt lời khi nói thật |
| 1 | Đổi LLM sang `openai/gpt-oss-20b` (`VAD=0.2s`, `temp=0.3`, `max_tokens=300`, `top_k=3`) | 2.99 *(5 câu ổn định)* | 0 *(mô phỏng)* | 6/6 | Gọi tool ổn định 100%, không lỗi HTTP 400; câu đầu có cold-start TTS |
| 2 | #1 + tăng `VAD_STOP_SECS=0.6` | 3.53 | 0 | 6/6 | Chậm hơn ~0.5s do tăng cửa sổ chờ im lặng nhưng tự nhiên hơn, hạn chế cắt lời khi người dùng ngập ngừng |
| 3 | #2 + `temp=0.2`, `max_tokens=200`, `KB_TOP_K=2` | 3.25 | 0 | 6/6 | Câu trả lời gọn hơn nên TTS nhanh hơn (giảm 0.28s so với #2); lưu ý khi chạy 18 câu phát hiện 1 câu rỗng do reasoning chạm trần 200 token → bản chốt nâng `max_tokens=400` |

```mermaid
%%{init: {"themeVariables": {"xyChart": {"plotColorPalette": "#7e57c2"}}}}%%
xychart-beta
    title "Latency trung bình theo cấu hình (giây, đo thực tế)"
    x-axis ["#0 qwen 0.2s", "#1 gpt-oss 0.2s", "#2 VAD 0.6s", "#3 chốt"]
    y-axis "giây" 0 --> 4
    bar [2.62, 2.99, 3.53, 3.25]
```

**Kết luận cấu hình chốt và trade-off:** Chọn **#3** (kèm điều chỉnh `LLM_MAX_TOKENS=400` sau khi đánh giá 18 câu). Đánh đổi thêm ~0.4–0.6s so với `#0` để đổi lấy **100% độ ổn định function calling** (loại bỏ hoàn toàn lỗi 400 `tool_use_failed` của Qwen) và **tránh cắt lời** khi sinh viên ngập ngừng (`VAD_STOP_SECS=0.6`).

## 5. Failure policy

| Tình huống | Hành vi mong muốn | Đã kiểm tra? |
| --- | --- | --- |
| Câu hỏi ngoài tài liệu | Từ chối lịch sự, gợi ý chủ đề quy chế đào tạo / dịch vụ sinh viên | Đã kiểm tra: 3/3 câu ngoài phạm vi trong eval đều từ chối đúng, 0 câu bịa |
| STT nghe sai / câu mơ hồ | Vẫn bám từ khóa chính để tra cứu hoặc hỏi lại 1 câu ngắn | Đã kiểm tra: STT nghe "Khi tới" / "Đi thì" vẫn trả lời đúng nhờ IDF n-gram |
| Người dùng ngắt lời | `ALLOW_INTERRUPTIONS=true` cho phép dừng bot ngay khi người dùng nói chen (khuyến nghị đeo tai nghe) | Đã kiểm tra trong cấu hình pipeline (`user_mute_strategies=[]`) |
| Provider lỗi 401/429/timeout | `voice-agent check --online` kiểm tra key trước khi chạy; `EdgeTTSService` tự động fallback sang `gTTS` khi Edge-TTS lỗi kết nối `1006` | Đã kiểm tra: `check --online` xác nhận key Groq + TTS miễn phí; fallback gTTS hoạt động khi Edge-TTS bị giới hạn |
| Người dùng im lặng lâu | VAD không kích hoạt lượt mới, bot giữ yên lặng chờ người dùng | Đã kiểm tra qua cấu hình Silero VAD (`confidence=0.7`) |

## 6. Reproducibility

- **Môi trường:** Windows 11 · Python 3.12.10 · `pipecat-ai` 1.18.0 · `groq` 1.7.0 · `edge-tts` 7.4.2 · `gTTS` · `av` 19.1.0.
- **Cấu hình chốt (`.env`):** `LLM_PROVIDER=openai`, `LLM_BASE_URL=https://api.groq.com/openai/v1`, `LLM_MODEL=openai/gpt-oss-20b`, `LLM_TEMPERATURE=0.2`, `LLM_MAX_TOKENS=400`, `STT_PROVIDER=groq`, `STT_MODEL=whisper-large-v3-turbo`, `TTS_PROVIDER=gtts`, `VAD_STOP_SECS=0.6`, `VAD_CONFIDENCE=0.7`, `KB_TOP_K=2`, `KB_MIN_SCORE=0.2`.
- **Lệnh kiểm tra & chạy:**
  - `ruff check . && pytest -q`
  - `voice-agent eval`
  - `voice-agent check --online`
  - `voice-agent run` (mở `http://localhost:7860/client`)
