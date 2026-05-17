RBAC with RAG Project
A full-stack Role-Based Access Control (RBAC) system integrated with a Retrieval-Augmented Generation (RAG) chatbot. Users can upload documents, and the AI assistant answers questions based only on documents the user is authorized to access.

Project Structure
RBAC with RAG Project/
├── .env                          # Environment variables (secrets, API keys)
├── requriments.txt               # Python dependencies
├── rbac_rag.db                   # SQLite database (users, roles, permissions)
├── chat_history.json             # Persisted chat history
├── documents/                    # Uploaded document storage
├── vector_store/                 # ChromaDB vector embeddings
│   └── chroma.sqlite3
│
├── backend/                      # FastAPI backend
│   ├── main.py                   # App entry point, router registration
│   ├── config.py                 # App configuration & settings
│   ├── auth/
│   │   ├── dependencies.py       # Auth dependency injection (get_current_user)
│   │   ├── jwt_handler.py        # JWT token creation & verification
│   │   └── password.py           # Password hashing (bcrypt)
│   ├── database/
│   │   ├── db.py                 # SQLAlchemy engine & session setup
│   │   └── seed.py               # Database seeding (default roles/admin)
│   ├── models/
│   │   ├── database_models.py    # SQLAlchemy ORM models (User, Role, Document)
│   │   └── schemas.py            # Pydantic request/response schemas
│   ├── routes/
│   │   ├── auth_routes.py        # /login, /register endpoints
│   │   ├── admin_routes.py       # /admin/* — user & role management
│   │   ├── document_routes.py    # /documents — upload, list, delete
│   │   └── query_routes.py       # /query — RAG question answering
│   ├── services/
│   │   ├── rag_service.py        # LangChain RAG pipeline (LLM + retriever)
│   │   ├── rbac_service.py       # Role & permission enforcement logic
│   │   ├── document_service.py   # Document CRUD & metadata management
│   │   └── vector_service.py     # ChromaDB embedding & retrieval
│   └── utils/
│       └── file_utils.py         # File handling helpers
│
└── frontend/                     # Streamlit frontend
    ├── app.py                    # Main Streamlit app, page routing
    ├── components/
    │   ├── login.py              # Login page UI
    │   ├── chatbot.py            # RAG chat interface
    │   ├── upload_documents.py   # Document upload UI
    │   ├── admin_dashboard.py    # Admin panel (user/role management)
    │   └── create_user.py        # User creation form
    └── utils/
        ├── api_client.py         # HTTP client to call backend API
        ├── auth.py               # Frontend auth state management
        ├── chat_store.py         # Chat history state
        └── helpers.py            # UI helper utilities

Tech Stack
LayerTechnologyBackendFastAPI (Python)FrontendStreamlitDatabaseSQLite via SQLAlchemyVector StoreChromaDBLLM / RAGLangChain + OpenAIAuthJWT (JSON Web Tokens) + bcryptEmbeddingsOpenAI Embeddings (via LangChain)

Architecture Overview
User (Browser)
     │
     ▼
Streamlit Frontend (frontend/app.py)
     │  HTTP requests via api_client.py
     ▼
FastAPI Backend (backend/main.py)
     │
     ├── Auth Layer (JWT verification)
     │       └── auth/dependencies.py → jwt_handler.py
     │
     ├── RBAC Layer (role/permission check)
     │       └── services/rbac_service.py
     │
     ├── Document Service
     │       └── services/document_service.py → utils/file_utils.py
     │
     └── RAG Pipeline
             ├── services/vector_service.py  → ChromaDB (vector_store/)
             └── services/rag_service.py     → LangChain + OpenAI LLM

Key Features
Role-Based Access Control (RBAC)

Users are assigned roles (e.g., admin, user, viewer)
Each role controls which documents can be accessed
Admin panel for managing users and role assignments
Protected API routes enforce permissions server-side

RAG Chatbot

Documents are uploaded and chunked into embeddings stored in ChromaDB
On each query, relevant chunks are retrieved based on the user's role
LangChain passes retrieved context to the LLM for grounded answers
Chat history is persisted in chat_history.json

Authentication

JWT-based stateless authentication
Passwords hashed with bcrypt
Tokens passed as Bearer headers on all protected routes


Setup & Installation
Prerequisites

Python 3.10+
OpenAI API key

Steps
1. Clone / extract the project:
bashcd "RBAC with RAG Project"
2. Create and activate a virtual environment:
bashpython -m venv env
env\Scripts\activate        # Windows
source env/bin/activate     # Mac/Linux
3. Install dependencies:
bashpip install -r requriments.txt
4. Configure environment variables — edit .env:
envOPENAI_API_KEY=your_openai_api_key_here
SECRET_KEY=your_jwt_secret_key_here
DATABASE_URL=sqlite:///./rbac_rag.db
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
5. Seed the database (creates default admin user and roles):
bashcd backend
python -m database.seed
6. Start the backend:
bashcd backend
uvicorn main:app --reload --port 8000
7. Start the frontend (new terminal):
bashcd frontend
streamlit run app.py
8. Open your browser:

Frontend: http://localhost:8501
Backend API docs: http://localhost:8000/docs


API Endpoints
MethodEndpointDescriptionAuth RequiredPOST/auth/loginLogin, returns JWT tokenNoPOST/auth/registerRegister new userNoGET/documentsList accessible documentsYesPOST/documents/uploadUpload a documentYesDELETE/documents/{id}Delete a documentYes (Admin)POST/queryAsk a RAG questionYesGET/admin/usersList all usersYes (Admin)POST/admin/usersCreate a userYes (Admin)PUT/admin/users/{id}/roleAssign role to userYes (Admin)

Default Roles
RolePermissionsadminFull access — manage users, roles, all documentsuserUpload documents, query assigned documentsviewerRead-only — query assigned documents only

Data Flow — RAG Query
1. User submits question via Streamlit chatbot
2. Frontend sends POST /query with JWT token
3. Backend verifies JWT → gets current user + role
4. rbac_service filters documents user is allowed to access
5. vector_service queries ChromaDB for relevant chunks (filtered by allowed docs)
6. rag_service builds LangChain prompt: context chunks + question
7. OpenAI LLM generates answer grounded in retrieved context
8. Answer returned to frontend and displayed in chat

Notes

The vector_store/ folder contains ChromaDB data — do not delete it unless you want to re-embed all documents
rbac_rag.db is the SQLite database — back it up before making schema changes
The .env file contains secrets — never commit it to version control
chat_history.json stores conversation history locally per session