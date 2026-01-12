# RAG Chatbot với Google Drive Integration

Hệ thống chatbot RAG sử dụng Python, Google Gemini, Supabase pgvector, và Google Drive.

## Cài đặt

### 1. Clone hoặc tải project

### 2. Cài đặt dependencies

```bash
pip install -r requirements.txt
```

### 3. Cấu hình environment variables

Copy file `.env.example` thành `.env`:

```bash
cp .env.example .env
```

Sau đó điền thông tin:

- `GOOGLE_API_KEY`: API key từ [Google AI Studio](https://aistudio.google.com/apikey)
- `GOOGLE_CLIENT_SECRET`: Từ Google Cloud Console OAuth credentials
- Các thông tin khác đã được điền sẵn

### 4. Setup Google OAuth

1. Truy cập [Google Cloud Console](https://console.cloud.google.com)
2. Tạo OAuth 2.0 Client ID
3. Download file credentials JSON
4. Đổi tên thành `credentials.json` và đặt ở thư mục gốc project

### 5. Setup Supabase Database

Chạy migration SQL trong file `database/migration.sql`:

1. Mở [Supabase Dashboard](https://supabase.com/dashboard)
2. Vào SQL Editor
3. Copy nội dung file `migration.sql` và chạy

## Sử dụng

### 1. Chạy server

```bash
python main.py
```

Server sẽ chạy tại `http://localhost:8000`

### 2. Sync documents từ Google Drive

```bash
curl -X POST http://localhost:8000/sync
```

Hoặc truy cập Swagger UI tại `http://localhost:8000/docs` và test endpoint `/sync`

### 3. Chat với RAG

```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"question": "Câu hỏi của bạn?"}'
```

## API Endpoints

- `POST /chat` - Chat với RAG
- `POST /sync` - Sync documents từ Google Drive
- `GET /documents` - Liệt kê tất cả documents
- `DELETE /documents/{id}` - Xóa document
- `GET /health` - Health check

## Cấu trúc Project

```
chatbot-rag/
├── src/
│   ├── __init__.py
│   ├── document_loader.py    # Load PDF, DOCX, XLSX
│   ├── google_drive.py        # Google Drive integration
│   ├── text_chunker.py        # Text chunking
│   ├── embeddings.py          # Gemini embeddings
│   ├── vector_store.py        # Supabase vector store
│   ├── rag_chain.py           # RAG pipeline
│   └── sync_service.py        # Document sync service
├── database/
│   └── migration.sql          # Supabase schema
├── main.py                    # FastAPI server
├── config.py                  # Configuration
├── requirements.txt           # Dependencies
├── .env.example              # Environment template
└── README.md                 # This file
```

## Lưu ý

- Lần đầu chạy sync sẽ cần đăng nhập Google OAuth
- Token sẽ được lưu trong file `token.pickle` để dùng lại
- Documents đã sync sẽ không sync lại (dựa vào Drive file ID)
