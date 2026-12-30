<p align="center"><img src="docs/presentation/images/banner-vi.png" alt="RAG tiếng Việt trên MariaDB Vector: Tìm kiếm và hỏi đáp trên tài liệu tiếng Việt, văn bản và vector cùng một bảng MariaDB"></p>

# RAG tiếng Việt trên MariaDB Vector

[English](README.md) · **Tiếng Việt**

Bộ khởi tạo cho lập trình viên xây RAG (truy xuất tăng cường sinh) trên tài liệu tiếng Việt. Văn bản, chỉ mục toàn văn và vector nằm chung một bảng MariaDB 11.8, không cần chạy thêm cơ sở dữ liệu vector. Embedding, chat và rerank dùng cổng AI HiTechCloud tương thích OpenAI, hoặc dùng embedder offline khi phát triển. Có sẵn gói Python, CLI và demo FastAPI. Cần Python 3.10 trở lên.

> Dự án độc lập của HiTechCloud. Không phải sản phẩm chính thức của, và không được MariaDB Foundation hay MariaDB plc bảo trợ. MariaDB là nhãn hiệu của MariaDB plc / MariaDB Foundation.

**Showcase**: [tính năng, luồng xử lý, thành phần](docs/presentation/SHOWCASE.vi.md) · **Bài giới thiệu**: [PowerPoint](docs/presentation/vdb-mariadb-vector-rag-vi-vi.pptx), [PDF](docs/presentation/vdb-mariadb-vector-rag-vi-vi.pdf)

<p align="center"><img src="docs/presentation/images/features-vi.png" alt="Bộ này xử lý giúp bạn những gì: Xử lý tiếng Việt; Một bảng duy nhất; Tìm kiếm lai; Trả lời có trích dẫn; Chạy được offline; CLI, API và thư viện"></p>

<p align="center">
<img src="docs/presentation/images/shot-docs.png" width="98%" alt="Demo FastAPI: nạp tài liệu, tìm kiếm và hỏi, chạy trên máy">
</p>

## Cách hoạt động

<p align="center"><img src="docs/presentation/images/flow-vi.png" alt="Nạp tài liệu → Tạo embedding → Lưu → Tìm kiếm → Trả lời"></p>

## Phiên bản MariaDB

> [!IMPORTANT]
> **Phiên bản MariaDB.** MariaDB Vector cần MariaDB 11.8 trở lên. vDB MariaDB có bản 11.8 LTS (cùng
> 11.4 LTS và 10.11 LTS), vì vậy hãy tạo instance vDB bản 11.8 cho môi trường thật; khi phát triển dùng
> container MariaDB 11.8 cục bộ đi kèm. Giữa hai môi trường chỉ khác DSN.

## Có gì trong bộ này

| Thành phần | Chi tiết |
|---|---|
| Xử lý tiếng Việt | Chuẩn hoá NFC (đầu vào lẫn NFC/NFD), bỏ dấu để so khớp, tách câu giữ nguyên chữ viết tắt như `TP.`/`PGS.`, chia đoạn theo câu có chồng lấn |
| Nạp tài liệu | Markdown, văn bản thuần, PDF (gói tuỳ chọn `[pdf]`) |
| Lưu trữ | Một bảng InnoDB: cột `VECTOR(n)`, `VECTOR INDEX (embedding) M=8 DISTANCE=cosine`, `FULLTEXT (title, content)`, collation `utf8mb4_uca1400_ai_ci` |
| Truy xuất | Lai: láng giềng gần nhất theo vector + FULLTEXT (không phân biệt dấu: `pho bo` tìm ra `phở bò`), hợp nhất bằng Reciprocal Rank Fusion, tuỳ chọn `/rerank` |
| Trả lời | Trích dẫn đánh số `[1]`; dùng mô hình chat qua cổng AI, hoặc trả lời trích xuất khi chạy offline |
| Embedder | `HiTechCloudEmbedder` (cổng `/embeddings`) và `HashEmbedder` tất định cho kiểm thử/offline |
| Giao diện | Gói Python, CLI `vdb-rag`, bản demo FastAPI |

## Bắt đầu nhanh (offline, 5 phút)

Yêu cầu: Python 3.10+, Docker có Compose.

```bash
git clone https://github.com/hitechcloudvn/vdb-mariadb-vector-rag-vi.git
cd vdb-mariadb-vector-rag-vi
cp .env.example .env            # sửa RAG_DB_PASSWORD và mật khẩu trong DSN
docker compose up -d --wait     # MariaDB 11.8
python -m venv .venv && . .venv/bin/activate
pip install -e '.[pdf]'
set -a; . ./.env; set +a
export VDB_RAG_EMBEDDER=hash    # embedder offline, không cần khoá API
vdb-rag ingest corpus/vi
vdb-rag search "pho bo ha noi"
vdb-rag ask "Fansipan cao bao nhiêu mét?"
```

Hash embedder chỉ đo mức trùng từ. Muốn tìm kiếm theo ngữ nghĩa thật, hãy chuyển sang cổng AI.

## Dùng cổng AI HiTechCloud

Cổng AI tương thích OpenAI và đang được triển khai dần. Tạo khoá tại
<https://ai-hub.hitechcloud.vn> (tài liệu: <https://developers.hitechcloud.vn/ai-hub>).
Tên mô hình **không** được viết cứng trong mã: hãy liệt kê rồi chọn:

```bash
export HITECHCLOUD_AI_KEY=...          # không bao giờ commit khoá
vdb-rag models                          # GET /models
export HITECHCLOUD_AI_EMBED_MODEL=<id mô hình embedding>
export HITECHCLOUD_AI_CHAT_MODEL=<id mô hình chat>
export HITECHCLOUD_AI_RERANK_MODEL=<id mô hình rerank>   # tuỳ chọn
export VDB_RAG_EMBEDDER=hitechcloud
export VDB_RAG_TABLE=rag_chunks_gateway  # số chiều vector phụ thuộc mô hình
vdb-rag ingest corpus/vi
vdb-rag ask "Nước dùng phở bò được nấu như thế nào?"
```

| Biến | Ý nghĩa |
|---|---|
| `VDB_RAG_DSN` | `mariadb://user:password@host:3306/db?ssl_ca=/duong-dan/ca.pem` (bật xác minh TLS khi có `ssl_ca`) |
| `VDB_RAG_TABLE` | tên bảng (mặc định `rag_chunks`) |
| `VDB_RAG_EMBEDDER` | `hitechcloud` (mặc định) hoặc `hash` |
| `HITECHCLOUD_AI_URL` | mặc định `https://ai-hub.hitechcloud.vn/gateway/v1` |
| `HITECHCLOUD_AI_KEY` | khoá API |
| `HITECHCLOUD_AI_EMBED_MODEL` / `_CHAT_MODEL` / `_RERANK_MODEL` | id mô hình lấy từ `/models` |
| `HITECHCLOUD_AI_EMBED_DIM` | tuỳ chọn; nếu bỏ trống sẽ gửi một yêu cầu thử để biết số chiều |

Với các ngôn ngữ khác có SDK chính thức: <https://github.com/hitechcloudvn/hitechcloud-ai-sdk>.

## Demo FastAPI

```bash
vdb-rag serve --port 8000
curl -X POST localhost:8000/documents -H 'content-type: application/json' \
  -d '{"doc_id":"bun-cha.md","title":"Bún chả","text":"Bún chả là món ăn của Hà Nội."}'
curl 'localhost:8000/search?q=bun%20cha'
curl -X POST localhost:8000/ask -H 'content-type: application/json' -d '{"question":"Bún chả là món của đâu?"}'
```

Tài liệu tương tác tại `http://localhost:8000/docs`.

## Dùng như thư viện

```python
from vdb_rag.db import connect
from vdb_rag.embedders import HashEmbedder
from vdb_rag.ingest import ingest, iter_documents
from vdb_rag.search import HybridSearcher
from vdb_rag.store import VectorStore
from pathlib import Path

emb = HashEmbedder(384)
store = VectorStore(connect("mariadb://rag:...@127.0.0.1:3306/rag"), emb.dimensions)
store.create_schema()
ingest(store, emb, iter_documents([Path("corpus/vi")]))
for hit in HybridSearcher(store, emb).search("vịnh Hạ Long", k=3):
    print(hit.score, hit.doc_id, hit.content[:80])
```

## Cách hoạt động

```sql
CREATE TABLE rag_chunks (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  doc_id VARCHAR(255) NOT NULL, chunk_no INT UNSIGNED NOT NULL,
  title VARCHAR(500) NOT NULL, content TEXT NOT NULL,
  embedding VECTOR(384) NOT NULL,
  UNIQUE KEY uq_doc_chunk (doc_id, chunk_no),
  FULLTEXT KEY ft_text (title, content),
  VECTOR INDEX vx_embedding (embedding) M=8 DISTANCE=cosine
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_uca1400_ai_ci;

-- láng giềng gần nhất (dùng chỉ mục vector)
SELECT doc_id, content FROM rag_chunks
ORDER BY VEC_DISTANCE_COSINE(embedding, VEC_FromText('[...]')) LIMIT 20;
```

Lưu ý:

* **Từ tiếng Việt ngắn.** InnoDB FULLTEXT bỏ qua từ ngắn hơn `innodb_ft_min_token_size` (mặc định 3),
  làm mất các âm tiết như `bò`, `Hà`. File compose đặt giá trị 2. Trên máy chủ được quản lý, hãy đề
  nghị cấu hình này hoặc dựa vào phần vector của tìm kiếm lai.
* **Dấu tiếng Việt.** `utf8mb4_uca1400_ai_ci` (không phân biệt dấu và hoa thường) giúp `pho bo` khớp
  `phở bò` và `da lat` khớp `Đà Lạt`. Collation tiếng Việt `utf8mb4_uca1400_vietnamese_ai_ci` thì không:
  nó chỉ bỏ qua dấu thanh và coi `ă â đ ê ô ơ ư` là chữ cái riêng (đúng cho sắp xếp tên, không hợp
  với tìm kiếm không dấu).
* **Số chiều.** Mỗi bảng ứng với một độ rộng vector; mỗi mô hình embedding nên dùng một `VDB_RAG_TABLE` riêng.

## Phát triển

[![CI](https://github.com/hitechcloudvn/vdb-mariadb-vector-rag-vi/actions/workflows/ci.yml/badge.svg)](https://github.com/hitechcloudvn/vdb-mariadb-vector-rag-vi/actions/workflows/ci.yml)

```bash
pip install -e '.[dev]'
ruff check . && ruff format --check . && mypy
pytest -m "not integration"                    # kiểm thử đơn vị
export VDB_RAG_TEST_DSN=mariadb://rag:<mật-khẩu>@127.0.0.1:3306/rag
pytest -m integration                          # cần MariaDB 11.8 với --innodb-ft-min-token-size=2
```

CI chạy lint, kiểm tra kiểu, kiểm thử đơn vị và kiểm thử tích hợp trên `mariadb:11.8`.

## Liên quan

* vDB MariaDB (MariaDB được quản lý bởi HiTechCloud): <https://hitechcloud.vn/vdb-mariadb/>; xem giá hiện hành trên trang sản phẩm; đặt mua trong cổng khách hàng <https://my.hitechcloud.vn>.
* Plugin AI và máy chủ MCP chính thức của MariaDB: <https://github.com/mariadb/ai-plugins>.

## Giấy phép

Apache-2.0, xem [LICENSE](LICENSE). Bộ văn bản mẫu trong `corpus/` là nội dung tự viết cho dự án này.

## Tài liệu dự án

[Giấy phép](LICENSE) · [Chính sách bảo mật](SECURITY.md) · [Đóng góp](CONTRIBUTING.md) · [Quy tắc ứng xử](CODE_OF_CONDUCT.md) · [Hỗ trợ](SUPPORT.md) · [Nhật ký thay đổi](CHANGELOG.md)
