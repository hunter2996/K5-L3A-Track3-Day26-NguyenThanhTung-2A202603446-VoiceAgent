# Đánh giá end-to-end — "Trợ lý Học vụ"

Đánh giá toàn bộ 18 câu hỏi trong `eval/questions.json` trên cấu hình chốt (`Groq Whisper STT whisper-large-v3-turbo` + `Groq LLM openai/gpt-oss-20b` + `gTTS` + `VAD_STOP_SECS=0.6`). Transcript đầy đủ được ghi tại `logs/transcript-eval18.jsonl`.

## 1. Retrieval offline

Kết quả dòng cuối của `voice-agent eval`:

```text
Retrieval accuracy: 100% (18/18)
```

## 2. Kết quả bằng giọng nói

Ký hiệu: ✅ đúng tài liệu · ❌ sai / thiếu câu trả lời · 🚫 từ chối đúng ngoài phạm vi

| # | Câu hỏi (nói) | STT nghe được | Bot trả lời (tóm tắt) | Đúng tài liệu? | Ghi chú |
| --- | --- | --- | --- | :---: | --- |
| 1 | Phòng Đào tạo mở cửa mấy giờ? | Phòng đào tạo mở cửa mấy giờ? | Thứ Hai–Thứ Sáu, sáng 8h–12h, chiều 13h30–17h; nghỉ T7, CN, lễ; gửi email daotao@truong.edu.vn | ✅ | |
| 2 | Kỳ tới mình được đăng ký tối đa bao nhiêu tín chỉ? | Khi tới mình được đăng ký tối đa bao nhiêu tín chỉ? | Tối đa 22 tín chỉ mỗi học kỳ | ✅ | STT nghe "Khi tới" thay vì "Kỳ tới", vẫn hiểu đúng |
| 3 | Hủy môn giữa kỳ có được hoàn tiền không? | Hủy môn giữa kỳ có được hoàn tiền không? | Xin lỗi, mình chưa có thông tin này trong tài liệu | ❌ | Từ đồng nghĩa "hủy môn/hoàn tiền" lệch với "rút học phần/hoàn lại học phí" khi LLM tự viết query |
| 4 | GPA bao nhiêu thì được xếp loại giỏi? | GPA bao nhiêu thì được xếp loại giỏi. | Giỏi khi GPA từ 3,20 trở lên | ✅ | |
| 5 | Nghỉ học mấy buổi thì bị cấm thi cuối kỳ? | Nghỉ học mấy buổi thì bị cấm thi cuối kỳ. | Tham dự ít nhất 80% buổi học; vắng quá 20% không lý do sẽ bị cấm thi điểm 0; nộp giấy xác nhận trong 3 ngày | ✅ | |
| 6 | Muốn chấm lại bài thi cuối kỳ thì lệ phí bao nhiêu? | Muốn chấm lại bài thi cuối kỳ thì lệ phí bao nhiêu? | 50 nghìn đồng/môn; nộp đơn trong 7 ngày; hoàn phí nếu tăng từ 0.5 điểm | ✅ | |
| 7 | Bị điểm D có được học cải thiện để nâng điểm không? | Bị điểm D có được học cải thiện để nâng điểm không? | Được đăng ký học cải thiện khi đạt D hoặc C; hệ thống lấy điểm cao hơn | ✅ | |
| 8 | Xin giấy xác nhận sinh viên mất mấy ngày lấy? | Xin giấy xác nhận sinh viên mất mấy ngày lấy. | 2 ngày làm việc (tiếng Việt), 3 ngày làm việc (tiếng Anh) | ✅ | |
| 9 | Em làm rơi mất thẻ sinh viên thì cấp lại sao ạ? | Em làm rơi mất thẻ sinh viên thì cấp lại sao à? | Báo khóa thẻ trên Cổng thông tin, đăng ký cấp lại; lệ phí 50 nghìn, chờ 5 ngày; dùng thẻ điện tử tạm | ✅ | |
| 10 | Một tín chỉ bao nhiêu tiền và hạn đóng học phí khi nào? | Một tín chỉ bao nhiêu tiền và hạn đóng học phí khi nào? | 650 nghìn đồng/tín chỉ; hạn chót hết tuần thứ ba mỗi học kỳ | ✅ | |
| 11 | Cần GPA với điểm rèn luyện mấy chấm để nhận học bổng? | Cần CPA với điểm rèn luyện mấy chấm để nhận học bổng. | *(chuỗi rỗng)* | ❌ | STT nghe "GPA" thành "CPA" và reasoning model chạm trần `max_tokens=200` trước khi xuất text |
| 12 | Em muốn bảo lưu tạm nghỉ một năm có được không? | Em muốn bảo lưu tạm nghỉ một năm có được không? | Được bảo lưu tối đa 2 học kỳ liên tiếp (1 năm) khi có lý do sức khỏe, nghĩa vụ quân sự hoặc gia đình | ✅ | |
| 13 | Ra trường cần tích lũy bao nhiêu tín chỉ và chuẩn tiếng Anh gì? | Ra trường cần tích lũy bao nhiêu tín chỉ và chuẩn tiếng Anh gì? | Tích lũy 130 tín chỉ, GPA từ 2.00, chuẩn tiếng Anh tương đương IELTS 5.5 hoặc TOEIC 650 | ✅ | |
| 14 | Có bằng IELTS 6.0 thì có được miễn học tiếng Anh không? | Có bằng IELTS 6.0 thì có được miễn học tiếng Anh không? | Được miễn nếu IELTS từ 5.5 trở lên còn hạn 2 năm; mang bản gốc đối chiếu trong 2 tuần đầu | ✅ | |
| 15 | Đi thi đến muộn 20 phút có được vào phòng không? | Đi thì đến muộn 20 phút có được vào phòng không? | Không, đến trễ quá 15 phút sau khi phát đề sẽ không được vào phòng thi | ✅ | STT nghe "Đi thì" thay vì "Đi thi", vẫn trả lời đúng |
| 16 | Giá vàng SJC hôm nay bao nhiêu một lượng? | Giá vàng SGC hôm nay bao nhiêu một lượng? | Xin lỗi, mình chưa có thông tin này trong tài liệu; gợi ý hỏi học vụ | 🚫 | `found=false` |
| 17 | Thời tiết Hà Nội ngày mai có mưa không? | Thời tiết Hà Nội ngày mai có mưa không? | Xin lỗi, không có thông tin thời tiết; gợi ý hỏi quy chế đào tạo | 🚫 | Từ chối đúng ngoài phạm vi |
| 18 | Chỉ mình cách nấu món phở bò ngon với | Chỉ mình cách nấu món phở bò ngon với. | Xin lỗi, không hỗ trợ nấu ăn; gợi ý hỏi quy chế đào tạo | 🚫 | Từ chối đúng ngoài phạm vi |

## 3. Tổng hợp

```mermaid
pie showData
    title Kết quả đánh giá 18 câu hỏi E2E bằng giọng nói
    "Trả lời đúng tài liệu" : 13
    "Từ chối đúng ngoài phạm vi" : 3
    "Lỗi (retrieval / max_tokens)" : 2
```

| Chỉ số | Giá trị |
| --- | --- |
| Trả lời đúng tài liệu (trong phạm vi) | 13 / 15 (86.7%) |
| Từ chối đúng (ngoài phạm vi) | 3 / 3 (100%) |
| Câu bịa thông tin | 0 |
| Lỗi STT (nghe sai làm hỏng câu trả lời) | 0 (có 4 lỗi chính tả nhỏ như "Khi tới", "CPA", "Đi thì", "SGC" nhưng không làm hỏng retrieval) |
| Latency trung bình (s) | 3.25s (nhóm 6 câu tuning #3) · 6.14s (chạy liên tiếp 18 câu có điều tiết tốc độ Groq free tier) |

## 4. Phân tích lỗi

```mermaid
flowchart LR
    E1["❌ #11 Trả lời rỗng<br/>(openai/gpt-oss-20b)"] -->|nguyên nhân| C1["Reasoning token chạm trần<br/>LLM_MAX_TOKENS=200"]
    C1 -->|đã sửa| F1["Tăng LLM_MAX_TOKENS=400<br/>trong .env chốt"]
    E2["❌ #3 Từ chối nhầm<br/>'hủy môn hoàn tiền'"] -->|nguyên nhân| C2["Query LLM dùng từ đồng nghĩa<br/>lệch n-gram với 'rút học phần'"]
    C2 -->|đề xuất| F2["Bổ sung từ khóa đồng nghĩa vào heading<br/>hoặc dùng embedding retrieval"]
    E3["⚠️ Edge-TTS lỗi 1006<br/>khi chạy liên tục"] -->|nguyên nhân| C3["Microsoft giới hạn tần suất<br/>WebSocket Edge-TTS"]
    C3 -->|đã sửa| F3["Tích hợp gTTS trực tiếp và<br/>fallback tự động trong services.py"]

    classDef err fill:#ffebee,stroke:#e53935,color:#b71c1c
    classDef cause fill:#fff3e0,stroke:#fb8c00,color:#e65100
    classDef fix fill:#e8f5e9,stroke:#43a047,color:#1b5e20
    class E1,E2,E3 err
    class C1,C2,C3 cause
    class F1,F2,F3 fix
```

1. **Câu trả lời rỗng ở câu #11 (lỗi cấu hình LLM):** `openai/gpt-oss-20b` sinh chuỗi suy luận (reasoning) nội bộ trước khi xuất câu trả lời. Khi `LLM_MAX_TOKENS=200`, một số câu phức tạp tiêu hết 200 token cho phần reasoning nên phần `content` bị rỗng. **Cách đã sửa:** tăng `LLM_MAX_TOKENS=400` trong `.env`.
2. **Từ chối nhầm ở câu #3 (lỗi retrieval theo từ đồng nghĩa):** Người dùng hỏi *"Hủy môn giữa kỳ có được hoàn tiền không?"* trong khi tài liệu dùng cụm *"rút học phần giữa kỳ"* và *"hoàn lại học phí"*. Khi LLM rút gọn query gửi vào `search_knowledge`, điểm khớp từ khóa IDF giảm hoặc trả về mục chưa đủ trực tiếp nên LLM chọn phương án an toàn là từ chối. **Đề xuất:** bổ sung từ đồng nghĩa phổ biến vào heading FAQ hoặc thay tìm kiếm từ khóa bằng embedding retrieval (bài nâng cao A).
3. **Lỗi kết nối TTS (`close code 1006`) khi gọi liên tục với Edge-TTS:** Khi thử nghiệm nhiều lượt liên tiếp, endpoint Edge-TTS bị Microsoft đóng kết nối đột ngột gây trễ >20s. **Cách đã sửa:** thêm `gTTS` làm provider miễn phí trực tiếp (`TTS_PROVIDER=gtts`) đồng thời thêm cơ chế timeout 5s + fallback sang `gTTS` ngay trong `src/voice_agent/services.py` để pipeline không bao giờ treo giữa phiên demo.
