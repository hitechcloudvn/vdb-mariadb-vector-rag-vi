<p align="center"><img src="images/banner-vi.png" alt="RAG tiếng Việt trên MariaDB Vector"></p>

# Showcase: RAG tiếng Việt trên MariaDB Vector

[English](SHOWCASE.md) · **Tiếng Việt** · [Về README](../../README.vi.md)

Tìm kiếm và hỏi đáp trên tài liệu tiếng Việt, văn bản và vector cùng một bảng MariaDB.

Tải về: [PowerPoint](vdb-mariadb-vector-rag-vi-vi.pptx) · [PDF](vdb-mariadb-vector-rag-vi-vi.pdf)

## Tiếng Việt hay làm hỏng tìm kiếm ở đâu

| Trước đây | Với dự án này |
| --- | --- |
| Gõ pho bo không ra vì trong bài viết phở bò | Tìm toàn văn không phân biệt dấu, kết hợp với tìm theo vector |
| Câu bị cắt sai ở TP. và PGS. | Bộ tách câu nhận ra các chữ viết tắt tiếng Việt thường gặp |
| Câu trả lời không biết lấy từ đâu | Câu trả lời có số trích dẫn tới đúng đoạn tài liệu |

## Bộ này xử lý giúp bạn những gì

<img src="images/features-vi.png" alt="Xử lý tiếng Việt; Một bảng duy nhất; Tìm kiếm lai; Trả lời có trích dẫn; Chạy được offline; CLI, API và thư viện">

## Hình ảnh thực tế

**Demo FastAPI: nạp tài liệu, tìm kiếm và hỏi, chạy trên máy**

<img src="../../docs/presentation/images/shot-docs.png" alt="Demo FastAPI: nạp tài liệu, tìm kiếm và hỏi, chạy trên máy">

## Từ tài liệu đến câu trả lời có trích dẫn

<img src="images/flow-vi.png" alt="Nạp tài liệu → Tạo embedding → Lưu → Tìm kiếm → Trả lời">

## Bên trong gói

| Thành phần | Nhiệm vụ |
| --- | --- |
| text.py | Chuẩn hoá, bỏ dấu, tách câu và chia đoạn |
| ingest.py | Đọc tệp Markdown, văn bản và PDF |
| embedders.py, gateway.py | Embedder offline và client cổng AI HiTechCloud |
| store.py, search.py | Bảng MariaDB, tìm kiếm lai và rerank |
| answer.py | Prompt, trích dẫn và trả lời offline |
| cli.py, api.py | Lệnh vdb-rag và demo FastAPI |
| corpus/vi | Bảy bài viết tiếng Việt ngắn để thử |

## Chạy thử offline trong vài phút

1. Chép .env.example, đổi mật khẩu và bật MariaDB 11.8
2. Đặt VDB_RAG_EMBEDDER=hash rồi nạp corpus/vi
3. Đặt câu hỏi, sau đó chuyển sang cổng AI để tìm theo ngữ nghĩa

```bash
cp .env.example .env           # change the passwords
docker compose up -d --wait    # MariaDB 11.8
python -m venv .venv && . .venv/bin/activate
pip install -e '.[pdf]'
set -a; . ./.env; set +a
export VDB_RAG_EMBEDDER=hash   # offline, no API key

vdb-rag ingest corpus/vi
vdb-rag search "pho bo ha noi"
vdb-rag ask "Fansipan cao bao nhiêu mét?"
vdb-rag serve --port 8000
```

## Giới hạn cần tính trước

- **Bắt buộc MariaDB 11.8.** Bản 11.4 và 10.11 không có MariaDB Vector. Hãy chọn 11.8 khi tạo dịch vụ vDB
- **Embedder băm không hiểu nghĩa.** Nó chỉ đo số từ trùng nhau. Muốn tìm tốt hãy dùng cổng AI
- **Cổng AI đang triển khai dần.** Bạn cần khoá và id mô hình của mình. Mã không ghi sẵn tên mô hình nào
- **Mỗi mô hình một bảng.** Độ rộng vector tuỳ mô hình embedding. Đổi mô hình thì đặt VDB_RAG_TABLE khác

## Xem trước bài giới thiệu

[<img src="images/deck-vi.png" alt="Xem trước bài giới thiệu">](vdb-mariadb-vector-rag-vi-vi.pdf)
