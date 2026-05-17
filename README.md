# 🔐 RBAC with RAG Chatbot

A full-stack **Role-Based Access Control (RBAC)** system integrated with a **Retrieval-Augmented Generation (RAG)** chatbot.

This project allows users to upload documents and interact with an AI assistant that answers questions only from documents the user is authorized to access.

---

# 🚀 Features

## ✅ Role-Based Access Control (RBAC)
- User role management
- Permission-based document access
- Admin dashboard for managing users and roles
- Protected API endpoints

## ✅ RAG-Based AI Chatbot
- Document-aware AI responses
- LangChain-powered retrieval pipeline
- ChromaDB vector storage
- Context-aware grounded answers

## ✅ Authentication & Security
- JWT Authentication
- Password hashing with bcrypt
- Protected backend APIs
- Secure role verification

## ✅ Document Management
- Upload PDF/documents
- Store embeddings in vector database
- Semantic document retrieval

---

# 🛠️ Tech Stack

| Layer | Technology |
|------|-------------|
| Backend | FastAPI |
| Frontend | Streamlit |
| Database | SQLite + SQLAlchemy |
| Vector Store | ChromaDB |
| LLM Framework | LangChain |
| Authentication | JWT + bcrypt |
| Embeddings | OpenAI Embeddings |

---

# 📂 Project Structure

```bash
RBAC with RAG Project/
│
├── backend/
│   ├── routes/
│   ├── services/
│   ├── models/
│   ├── auth/
│   └── database/
│
├── frontend/
│   ├── components/
│   ├── utils/
│   └── app.py
│
├── documents/
├── vector_store/
├── rbac_rag.db
├── chat_history.json
├── .env
└── requirements.txt
```

---

# 🧠 Architecture Overview

```text
User
  │
  ▼
Streamlit Frontend
  │
  ▼
FastAPI Backend
  │
  ├── Authentication Layer
  ├── RBAC Authorization Layer
  ├── Document Service
  └── RAG Pipeline
          │
          ├── ChromaDB
          └── OpenAI + LangChain
```

---

# ⚙️ Setup & Installation

## 1️⃣ Clone Repository

```bash
git clone https://github.com/yourusername/RBAC-with-RAG-Project.git
cd RBAC-with-RAG-Project
```

---

## 2️⃣ Create Virtual Environment

### Windows

```bash
python -m venv env
env\Scripts\activate
```

### Linux / Mac

```bash
python3 -m venv env
source env/bin/activate
```

---

## 3️⃣ Install Dependencies

```bash
pip install -r requirements.txt
```

---

## 4️⃣ Configure Environment Variables

Create `.env` file:

```env
OPENAI_API_KEY=your_openai_api_key
SECRET_KEY=your_secret_key
DATABASE_URL=sqlite:///./rbac_rag.db
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
```

---

## 5️⃣ Seed Database

```bash
cd backend
python -m database.seed
```

---

## 6️⃣ Start Backend Server

```bash
cd backend
uvicorn main:app --reload --port 8000
```

Backend runs on:

```text
http://localhost:8000
```

Swagger Docs:

```text
http://localhost:8000/docs
```

---

## 7️⃣ Start Frontend

Open new terminal:

```bash
cd frontend
streamlit run app.py
```

Frontend runs on:

```text
http://localhost:8501
```

---

# 🔄 RAG Query Flow

1. User asks question in Streamlit UI  
2. Frontend sends request to FastAPI backend  
3. JWT token verifies user identity  
4. RBAC filters accessible documents  
5. ChromaDB retrieves relevant chunks  
6. LangChain builds prompt with context  
7. OpenAI LLM generates grounded response  
8. Response displayed in chatbot UI  

---

# 🔑 Default Roles

| Role | Permissions |
|------|-------------|
| Admin | Full access |
| User | Upload & query documents |
| Viewer | Read-only document access |

---

# 📡 API Endpoints

| Method | Endpoint | Description |
|------|------------|-------------|
| POST | `/auth/login` | User login |
| POST | `/auth/register` | Register user |
| GET | `/documents` | List documents |
| POST | `/documents/upload` | Upload document |
| POST | `/query` | Ask AI question |
| GET | `/admin/users` | List users |

---

# 📌 Notes

- `vector_store/` contains ChromaDB embeddings
- `.env` contains sensitive credentials
- `rbac_rag.db` stores application data
- `chat_history.json` stores local chat history

---

# 📷 Project Screenshots

Add your UI screenshots here.

---

# 👨‍💻 Author

**Naveen Dali**  
Python Developer | Generative AI Engineer

---

# ⭐ Future Improvements

- Multi-file upload support
- Role-based analytics dashboard
- Redis caching
- Docker deployment
- Kubernetes support
- Azure/OpenAI integration

---
