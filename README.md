<div align="center">

# 🔮 NexusQuery AI
### Enterprise Knowledge Discovery Platform

**An intelligent, AI-powered knowledge operating system for modern organizations.**  
Built with FastAPI · React · FAISS · RAG · HuggingFace Transformers

[![Build](https://img.shields.io/badge/build-passing-brightgreen?style=flat-square)](.)
[![Backend](https://img.shields.io/badge/backend-FastAPI%201.0-009688?style=flat-square)](.)
[![Frontend](https://img.shields.io/badge/frontend-React%2019%20%2B%20Vite-61DAFB?style=flat-square)](.)
[![License](https://img.shields.io/badge/license-MIT-blue?style=flat-square)](.)
[![Python](https://img.shields.io/badge/python-3.12-3776AB?style=flat-square)](.)
[![TypeScript](https://img.shields.io/badge/typescript-5.2-3178C6?style=flat-square)](.)

</div>

---

## 📖 Table of Contents

1. [Project Overview](#-project-overview)
2. [Key Features](#-key-features)
3. [Tech Stack](#-tech-stack)
4. [System Architecture](#-system-architecture)
5. [Project Structure](#-project-structure)
6. [Database Schema](#-database-schema)
7. [API Reference](#-api-reference)
8. [Prerequisites](#-prerequisites)
9. [Installation & Setup](#-installation--setup)
   - [Option A — Local Development](#option-a--local-development)
   - [Option B — Docker (Full Stack)](#option-b--docker-full-stack)
10. [Environment Variables](#-environment-variables)
11. [Running the Application](#-running-the-application)
12. [Default Credentials](#-default-credentials)
13. [Pages & Routes](#-pages--routes)
14. [AI Pipeline Deep Dive](#-ai-pipeline-deep-dive)
15. [Role-Based Access Control](#-role-based-access-control)
16. [Troubleshooting](#-troubleshooting)
17. [Contributing](#-contributing)

---

## 🌐 Project Overview

**NexusQuery AI** is a production-grade **Enterprise Knowledge Operating System** that enables organizations to centralize, index, and query knowledge from multiple sources — documents, GitHub repositories, Confluence wikis, and web pages — using state-of-the-art **Retrieval-Augmented Generation (RAG)**, **Hybrid Search (FAISS + BM25)**, and **Large Language Models**.

Think of NexusQuery AI as your organization's **intelligent search brain** — instead of employees digging through SharePoint folders, Slack history, or GitHub PRs, they ask a question in plain English and get a cited, accurate answer in seconds.

> Inspired by enterprise products like **Glean**, **Microsoft Copilot**, **Atlassian Intelligence**, and **Notion AI**.

---

## ✨ Key Features

| Feature | Description |
|---------|-------------|
| 🤖 **RAG-Powered AI Chat** | Streaming AI answers with cited sources from your knowledge base |
| 🔍 **Hybrid Search** | FAISS vector search + BM25 lexical search with rank fusion |
| 📄 **Multi-Format Ingestion** | PDF, DOCX, PPTX, TXT, Web URLs |
| 🐙 **GitHub Integration** | Clone and index entire Git repositories with code-aware chunking |
| 📚 **Wiki/Confluence Query** | Scrape and index Confluence, Notion, or any HTML wiki page |
| 🛡️ **JWT Authentication** | Secure login, registration, refresh token rotation |
| 👥 **Role-Based Access Control** | Three-tier RBAC: Employee → Team Lead → Admin |
| 📊 **Analytics Dashboard** | Query trends, search coverage gaps, department breakdown |
| 🗞️ **Community Feed** | Internal knowledge posts with upvoting, bookmarking, comments |
| 📥 **Contribution Review** | Document contribution pipeline with Admin approval workflow |
| 🔔 **Notifications** | Real-time system and knowledge event notifications |
| 🌙 **Dark Mode UI** | Premium enterprise dark UI built with Tailwind CSS |

---

## 🛠️ Tech Stack

### Backend

| Technology | Version | Purpose |
|------------|---------|---------|
| **FastAPI** | ≥ 0.110 | REST API framework with OpenAPI docs |
| **SQLAlchemy** | ≥ 2.0 | ORM for database management |
| **PyMySQL** | ≥ 1.1 | MySQL driver (production) |
| **SQLite** | built-in | Database fallback for development |
| **PyJWT** | ≥ 2.8 | JWT access & refresh tokens (HS256) |
| **Passlib + bcrypt** | ≥ 1.7 | Password hashing |
| **FAISS-CPU** | ≥ 1.8 | High-performance vector similarity search |
| **rank_bm25** | ≥ 0.2 | BM25 sparse lexical retrieval |
| **sentence-transformers** | ≥ 2.5 | `all-MiniLM-L6-v2` text embeddings |
| **PyPDF** | ≥ 4.1 | PDF text extraction |
| **python-docx** | ≥ 1.1 | DOCX text extraction |
| **python-pptx** | ≥ 0.6 | PPTX text extraction |
| **BeautifulSoup4** | ≥ 4.12 | HTML scraping for wiki/web pages |
| **Uvicorn** | ≥ 0.28 | ASGI server |
| **OpenAI** | ≥ 1.14 | Optional LLM synthesis via GPT |

### Frontend

| Technology | Version | Purpose |
|------------|---------|---------|
| **React** | 19 | UI component framework |
| **TypeScript** | 5.2 | Type-safe JavaScript |
| **Vite** | 5.2 | Ultra-fast build tool and dev server |
| **Tailwind CSS** | 3.4 | Utility-first CSS framework |
| **React Router DOM** | 6.22 | Client-side routing with protected routes |
| **Axios** | 1.6 | HTTP client with `httpOnly` cookie & single-flight refresh |
| **Recharts** | 2.15 | Analytics charts and graphs |
| **Lucide React** | 1.81 | Consistent icon library |

### Infrastructure / DevOps

| Technology | Purpose |
|------------|---------|
| **Docker** | Container images for backend and frontend |
| **Docker Compose** | Multi-service orchestration (DB + Backend + Frontend) |
| **MySQL 8.0** | Production-grade relational database |
| **FAISS Index** | Persistent vector index stored on disk |

---

## 🏗️ System Architecture

```
┌────────────────────────────────────────────────────────────┐
│                     BROWSER (React SPA)                     │
│  Login · Dashboard · KnowledgeHub · GitQuery · WikiQuery   │
│  AIAssistant · Feed · Contribute · Analytics · Admin       │
└────────────────┬───────────────────────────────────────────┘
                 │  REST API / SSE Streaming
                 ▼
┌────────────────────────────────────────────────────────────┐
│              FastAPI Backend  (port 8000)                   │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────────┐  │
│  │   Auth   │ │Knowledge │ │   Git    │ │    Wiki      │  │
│  │  Router  │ │  Router  │ │  Router  │ │   Router     │  │
│  └──────────┘ └──────────┘ └──────────┘ └──────────────┘  │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────────┐  │
│  │   Chat   │ │   Feed   │ │Analytics │ │    Admin     │  │
│  │  Router  │ │  Router  │ │  Router  │ │   Router     │  │
│  └──────────┘ └──────────┘ └──────────┘ └──────────────┘  │
│                                                             │
│  ┌─────────────────────────────────────────────────────┐   │
│  │              AI Processing Pipeline                  │   │
│  │  Document  →  Chunk  →  Embed  →  FAISS + BM25     │   │
│  │  Ingestion    (500t)    (MiniLM)   Hybrid Search    │   │
│  └─────────────────────────────────────────────────────┘   │
└──────┬──────────────────────────┬──────────────────────────┘
       │                          │
       ▼                          ▼
┌─────────────┐        ┌──────────────────────┐
│  MySQL/     │        │  FAISS Vector Index  │
│  SQLite DB  │        │  (disk: /data/)      │
│             │        │  + BM25 (in-memory)  │
└─────────────┘        └──────────────────────┘
```

### RAG Pipeline Flow

```
User Query
    │
    ▼
Embed Query (MiniLM-L6-v2, dim=384)
    │
    ├──► FAISS Similarity Search  ──┐
    │                               ├──► Reciprocal Rank Fusion
    └──► BM25 Lexical Search  ──────┘
                                    │
                                    ▼
                         Top-K Chunks Retrieved
                                    │
                                    ▼
                    Prompt Assembly (Query + Context)
                                    │
                                    ▼
                     LLM Synthesis (Streaming SSE)
                                    │
                                    ▼
                     Answer + Citations + Confidence
```

---

## 📁 Project Structure

```
NexusQuery/
├── .env.example                # Environment variable template
├── .gitignore                  # Excludes runtime DB, FAISS index, cache, node_modules
├── docker-compose.yml          # Full stack orchestration (MySQL + Backend + Nginx Frontend)
│
├── backend/
│   ├── Dockerfile              # Non-root Python 3.12 slim image
│   ├── .dockerignore
│   ├── requirements.txt        # Production Python dependencies
│   ├── requirements-dev.txt    # Dev & pytest test dependencies
│   ├── verify_backend.py       # Live API validation script
│   ├── tests/
│   │   └── test_api.py         # Automated pytest API & RBAC test suite
│   └── app/
│       ├── main.py             # FastAPI app, lifespan init, CORS, /health, router registration
│       ├── config.py           # Typed environment settings (JWT, DB, AI model, uploads)
│       ├── database.py         # SQLAlchemy engine, MySQL/SQLite config, schema migrations
│       ├── models.py           # SQLAlchemy ORM models (13 tables)
│       ├── schemas.py          # Pydantic v2 request/response schemas
│       ├── auth.py             # bcrypt hashing, PyJWT token creation & RBAC dependencies
│       ├── pipeline.py         # Thread-safe FAISS index, URL validation, chunking & DataBloom
│       ├── search.py           # Permission-aware hybrid search: FAISS + BM25 + RRF + RAG
│       ├── gitquery.py         # Git cloning and code-aware indexing
│       ├── wikiquery.py        # Wiki/Confluence HTML scraping and indexing
│       └── routers/
│           ├── auth.py         # POST /register, /login, /refresh, /change-password, GET /me
│           ├── dashboard.py    # GET /metrics, /system-status
│           ├── knowledge.py    # POST /upload, /index-url; GET /list, /{id}/chunks; DELETE /{id}
│           ├── git.py          # POST /connect, /{id}/sync; GET /list, /{id}/tree, /{id}/file
│           ├── wiki.py         # POST /connect, /{id}/sync; GET /list
│           ├── chat.py         # POST /query, /stream (SSE streaming RAG)
│           ├── contribute.py   # POST /submit, /{id}/review; GET /list
│           ├── feed.py         # Posts, votes, persisted bookmarks, comments
│           ├── notifications.py# GET /list; POST /{id}/read, /read-all
│           ├── analytics.py    # GET /summary, /searches-over-time
│           └── admin.py        # Users, roles, status, password reset, audit logs, reindex
│
└── frontend/
    ├── Dockerfile              # Multi-stage Node 22 build + Nginx 1.27 static/proxy server
    ├── nginx.conf              # SPA routing & /api reverse proxy (SSE-ready)
    ├── .dockerignore
    ├── package.json            # NPM dependencies and scripts
    ├── vite.config.ts          # Vite bundler & dev proxy config
    ├── tailwind.config.js      # Tailwind design tokens
    ├── tsconfig.app.json       # Strict TypeScript compiler options
    ├── index.html              # HTML entry point
    └── src/
        ├── main.tsx            # React DOM root
        ├── App.tsx             # Router, ErrorBoundary, ProtectedRoute, layout wrapper
        ├── index.css           # Global styles & Tailwind utilities
        ├── types/
        │   └── api.ts          # Shared API TypeScript interfaces & error extractor
        ├── context/
        │   └── AuthContext.tsx # JWT auth state, Axios instance, token refresh
        ├── components/
        │   ├── ErrorBoundary.tsx # Global UI error fallback
        │   ├── Sidebar.tsx     # Responsive navigation drawer with route links
        │   └── Header.tsx      # Top header with Ctrl+K quick search and notifications
        └── pages/
            ├── Login.tsx       # Login form with JWT auth
            ├── Register.tsx    # Employee registration with department selection
            ├── Dashboard.tsx   # Live metrics, AI search, trending posts
            ├── KnowledgeHub.tsx# Document upload, URL indexing, DataBloom chunk inspector
            ├── GitQuery.tsx    # Git repo management, code browser, and search
            ├── WikiQuery.tsx   # Confluence/wiki indexing and query
            ├── AIAssistant.tsx # Full SSE streaming chat with citations
            ├── Contribute.tsx  # Contribution submission & Team Lead/Admin review
            ├── Feed.tsx        # Community posts, upvotes, persisted bookmarks, comments
            ├── Analytics.tsx   # Charts: query trends, coverage gaps, dept breakdown
            ├── AdminConsole.tsx# User management, RBAC, password resets, audit logs, reindex
            └── Settings.tsx    # Profile, server AI engine status, change password
```

---

## 🗄️ Database Schema

NexusQuery uses **10 relational tables** managed by SQLAlchemy ORM:

```
users
├── id, username, email, hashed_password
├── role (Employee | Team Lead | Admin)
├── department, is_active, created_at
│
knowledge_items          ← Indexed documents / URLs
├── id, title, type (file | git | wiki | web)
├── file_path, source_url, department, tags
├── status (Pending | Approved | Rejected)
├── permission (Public | Department | Admin)
└── owner_id → users.id
│
document_chunks          ← RAG chunked text with vector IDs
├── id, document_id → knowledge_items.id
├── content, summary, keywords, topic
├── named_entities, faiss_id
│
git_repositories         ← Indexed GitHub repos
├── id, name, clone_url, status, last_synced
│
wiki_sources             ← Indexed wiki/confluence URLs
├── id, title, type, source_url, status, last_synced
│
contributions            ← Community submission queue
├── id, title, item_type, contributor_id, reviewer_id
├── status (Pending | Approved | Rejected)
│
feed_posts               ← Community knowledge posts
├── id, title, content, type (Post | Announcement | Question)
├── author_id, upvotes, bookmarks, tags
│
comments                 ← Post comment threads
│
feed_votes               ← Upvote/downvote tracking (dedup)
│
audit_logs               ← Full action audit trail
├── user_id, action, target_type, target_id, details, timestamp
│
search_logs              ← Query history for analytics
├── user_id, query, answer, response_time_ms, confidence_score, failed_search
│
notifications            ← Per-user notification inbox
└── user_id, title, message, type, is_read
```

---

## 📡 API Reference

All API endpoints are available at **`http://localhost:8000`**  
Interactive Swagger UI: **`http://localhost:8000/docs`**  
ReDoc: **`http://localhost:8000/redoc`**

### 🔐 Authentication — `/api/auth`

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| `POST` | `/api/auth/register` | None | Register a new Employee account |
| `POST` | `/api/auth/login` | None | Login, set httpOnly auth cookies + return JWT tokens |
| `POST` | `/api/auth/refresh` | Cookie / Body | Rotate access & refresh tokens |
| `POST` | `/api/auth/logout` | None | Clear httpOnly auth cookies |
| `POST` | `/api/auth/change-password` | Cookie / Bearer | Change current authenticated user's password |
| `GET` | `/api/auth/me` | Cookie / Bearer | Get current authenticated user profile |

**Login Request Body:**
```json
{
  "username_or_email": "admin@nexusquery.ai",
  "password": "admin123"
}
```

**Login Response:**
```json
{
  "access_token": "eyJ...",
  "refresh_token": "eyJ...",
  "token_type": "bearer"
}
```

---

### 📊 Dashboard & Health — `/api/dashboard` & `/health`

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| `GET` | `/health` | None | Service, database, and vector index health status |
| `GET` | `/api/dashboard/metrics` | Bearer | Live platform metrics, activities, and trending items |
| `GET` | `/api/dashboard/system-status` | Bearer | Embedding model, vector count, and LLM mode |

---

### 📄 Knowledge Hub — `/api/knowledge`

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| `POST` | `/api/knowledge/upload` | Bearer | Upload PDF/DOCX/PPTX/TXT/MD/HTML file (max 20 MB) |
| `POST` | `/api/knowledge/index-url` | Bearer | Scrape and index a public web URL |
| `GET` | `/api/knowledge/list` | Bearer | List permitted indexed knowledge items |
| `GET` | `/api/knowledge/{doc_id}/chunks` | Bearer | Inspect DataBloom chunks for a document |
| `DELETE` | `/api/knowledge/{doc_id}` | Bearer | Delete a document and its chunks (owner or Admin) |

**Upload Request:** `multipart/form-data` with fields: `file`, `department`, `tags`, `permission`

---

### 🐙 Git Query — `/api/git`

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| `POST` | `/api/git/connect` | Bearer | Connect, clone, and index a Git repository (`https://`, `ssh://`, or `demo://`) |
| `GET` | `/api/git/list` | Bearer | List all connected repositories |
| `POST` | `/api/git/{repo_id}/sync` | Bearer | Re-clone and re-index a repository |
| `GET` | `/api/git/{repo_id}/tree` | Bearer | Retrieve directory tree for a ready repository |
| `GET` | `/api/git/{repo_id}/file` | Bearer | Read file contents (`?path=...`) |

**Connect Repo Body:**
```json
{
  "name": "my-backend",
  "clone_url": "https://github.com/username/repo.git"
}
```

---

### 📚 Wiki Query — `/api/wiki`

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| `POST` | `/api/wiki/connect` | Bearer | Scrape and index a wiki/Confluence URL (or `demo://wiki`) |
| `GET` | `/api/wiki/list` | Bearer | List all wiki sources |
| `POST` | `/api/wiki/{wiki_id}/sync` | Bearer | Re-crawl and re-index a wiki source |

---

### 🤖 AI Chat — `/api/chat`

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| `POST` | `/api/chat/query` | Bearer | Permission-aware hybrid RAG query returning JSON |
| `POST` | `/api/chat/stream` | Bearer | Permission-aware hybrid RAG query streaming via SSE |

**Request Body:**
```json
{
  "query": "How do I deploy the application?"
}
```

**SSE Response Events:**
```
data: {"token": "From "}
data: {"done": true, "confidence_score": 0.87, "citations": [...], "related_questions": [...]}
```

---

### 📥 Contributions — `/api/contribute`

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| `POST` | `/api/contribute/submit` | Bearer | Submit a resource for Team Lead / Admin review |
| `GET` | `/api/contribute/list` | Bearer | List contributions (all for Team Lead/Admin, own for Employee) |
| `POST` | `/api/contribute/{contrib_id}/review` | Team Lead / Admin | Approve, reject, or request changes |

---

### 🗞️ Feed — `/api/feed`

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| `POST` | `/api/feed/post` | Bearer | Create a new community post |
| `GET` | `/api/feed/posts` | Bearer | List posts with comments, vote state, and bookmark state |
| `POST` | `/api/feed/posts/{post_id}/vote` | Bearer | Toggle upvote/downvote (`?vote_type=upvote\|downvote`) |
| `POST` | `/api/feed/posts/{post_id}/bookmark` | Bearer | Toggle persistent bookmark on a post |
| `POST` | `/api/feed/posts/{post_id}/comment` | Bearer | Add a comment |

---

### 📈 Analytics — `/api/analytics`

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| `GET` | `/api/analytics/summary` | Bearer | Total queries, success rate, avg latency, coverage gaps |
| `GET` | `/api/analytics/searches-over-time` | Bearer | Daily search volume (last 7 days) |

---

### 🛡️ Admin Console — `/api/admin`

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| `GET` | `/api/admin/users` | Admin | List all users |
| `PUT` | `/api/admin/users/{user_id}/status` | Admin | Activate/deactivate a user (`?is_active=true\|false`) |
| `PUT` | `/api/admin/users/{user_id}/role` | Admin | Update user role (`?role=...`) |
| `POST` | `/api/admin/users/{user_id}/reset-password` | Admin | Reset a user's password |
| `GET` | `/api/admin/audit-logs` | Admin | Full audit trail |
| `POST` | `/api/admin/reindex` | Admin | Rebuild FAISS index from live database chunks |

---

## ✅ Prerequisites

Before running NexusQuery AI, ensure you have:

| Requirement | Minimum Version | Notes |
|-------------|----------------|-------|
| **Python** | 3.10+ | 3.12 recommended |
| **Node.js** | 18+ | 22 LTS recommended |
| **npm** | 9+ | Included with Node.js |
| **Git** | 2.x | Required for GitQuery feature |
| **Docker** *(optional)* | 24+ | For Docker deployment |
| **Docker Compose** *(optional)* | 2.x | For full-stack container setup |
| **MySQL** *(optional)* | 8.0 | SQLite is used as fallback |

---

## ⚙️ Installation & Setup

### Option A — Local Development

#### Step 1 — Clone & Configure Environment

```bash
git clone https://github.com/ShifanaRajamohamed/NexusQuery.git
cd NexusQuery
cp .env.example .env
# Edit .env and set strong values for JWT_SECRET_KEY, MYSQL_PASSWORD, and DEFAULT_ADMIN_PASSWORD
```

#### Step 2 — Backend Setup

```bash
cd backend

# Create and activate a virtual environment
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate

# Install all dependencies
pip install -r requirements.txt
```

> **Note:** The first run will download the `all-MiniLM-L6-v2` embedding model (~90MB). This is automatic and happens once.

#### Step 3 — Frontend Setup

```bash
cd frontend
npm ci
```

---

### Option B — Docker (Full Stack)

```bash
# From the project root
cp .env.example .env
# Edit .env with your secrets before starting containers
docker compose up --build
```

This will spin up **3 containers**:

| Container | Image | Port | Service |
|-----------|-------|------|---------|
| `nexus_db` | `mysql:8.0` | `3306` | MySQL database |
| `nexus_backend` | Built from `./backend/Dockerfile` | `8000` | FastAPI API |
| `nexus_frontend` | Built from `./frontend/Dockerfile` | `3000` | Nginx + React production bundle |

> The backend waits for MySQL to pass a health check before starting.

---

## 🔧 Environment Variables

All secrets and environment-specific settings are read from `.env` (or container environment variables).

### Backend (`backend/app/config.py`)

See [`.env.example`](.env.example) for the full template:

| Variable | Default | Description |
|----------|---------|-------------|
| `APP_ENV` | `development` | `development`, `production`, or `test` |
| `JWT_SECRET_KEY` | Ephemeral in dev | JWT signing secret (**required >= 32 chars in production**) |
| `CORS_ORIGINS` | `http://localhost:3000,http://localhost:5173` | Comma-separated allowed CORS origins |
| `COOKIE_SECURE` | `false` (dev) / `true` (prod) | Set `Secure` flag on `httpOnly` auth cookies |
| `ALLOW_SQLITE_FALLBACK` | `true` (dev) / `false` (prod) | Allow fallback to SQLite if MySQL is unreachable |
| `DATABASE_URL` | *(empty)* | Optional explicit SQLAlchemy connection URL |
| `MYSQL_HOST` | `localhost` | MySQL host (`db` in Docker) |
| `MYSQL_PORT` | `3306` | MySQL port |
| `MYSQL_USER` | `nexus_user` | MySQL username |
| `MYSQL_PASSWORD` | *(required in prod)* | MySQL password |
| `MYSQL_DB` | `nexusquery_db` | MySQL database name |
| `EMBEDDING_MODEL_NAME` | `all-MiniLM-L6-v2` | HuggingFace embedding model |
| `CHUNK_SIZE` | `500` | Text chunk size in characters |
| `CHUNK_OVERLAP` | `100` | Overlap between consecutive chunks |
| `OPENAI_API_KEY` | *(empty)* | Optional — enables OpenAI GPT synthesis |
| `OPENAI_MODEL` | `gpt-4o-mini` | OpenAI model used when `OPENAI_API_KEY` is set |
| `BOOTSTRAP_ADMIN` | `true` (dev) / `false` (prod) | Create default admin user on first startup if missing |
| `DEFAULT_ADMIN_EMAIL` | `admin@nexusquery.ai` | Bootstrap admin email |
| `DEFAULT_ADMIN_PASSWORD` | Ephemeral in dev | Bootstrap admin password (**required if `BOOTSTRAP_ADMIN=true` in prod**) |
| `VITE_DEV_PROXY_TARGET` | `http://localhost:8000` | Vite dev server proxy target for `/api` and `/health` |

---

## 🚀 Running the Application

### Start the Backend

```bash
cd backend
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

- API is available at: **http://localhost:8000**
- Swagger UI: **http://localhost:8000/docs**
- ReDoc: **http://localhost:8000/redoc**

### Start the Frontend

```bash
cd frontend
npm run dev
```

- App is available at: **http://localhost:5173**

### Build for Production

```bash
cd frontend
npm run build
# Output is in frontend/dist/
```

### Verify Backend Health

```bash
cd backend
pytest -v
# Or against a running server:
python verify_backend.py
```

---

## 🔑 Bootstrap Admin Account

When `BOOTSTRAP_ADMIN=true`, the backend creates an initial Admin account on first launch using `DEFAULT_ADMIN_EMAIL` (`admin@nexusquery.ai`) and `DEFAULT_ADMIN_PASSWORD` from `.env`. Set a strong `DEFAULT_ADMIN_PASSWORD` in `.env` before starting in production.

---

## 🗺️ Pages & Routes

| Route | Page | Auth Required | Role |
|-------|------|---------------|------|
| `/login` | Login | No | — |
| `/register` | Register | No | — |
| `/` | Dashboard | Yes | Any |
| `/knowledge` | Knowledge Hub | Yes | Any |
| `/gitquery` | Git Query | Yes | Any |
| `/wikiquery` | Wiki Query | Yes | Any |
| `/chat` | AI Assistant | Yes | Any |
| `/contribute` | Contribute | Yes | Any |
| `/feed` | Community Feed | Yes | Any |
| `/trending` | Trending Posts | Yes | Any |
| `/bookmarks` | Saved Posts | Yes | Any |
| `/analytics` | Analytics | Yes | Any |
| `/admin` | Admin Console | Yes | **Admin only** |
| `/settings` | Settings | Yes | Any |

---

## 🧠 AI Pipeline Deep Dive

### Document Ingestion

When a document is uploaded, the following processing steps occur:

1. **Text Extraction** — format-specific extraction (PyPDF, python-docx, python-pptx, BeautifulSoup)
2. **Chunking** — text split into 500-token chunks with 100-token overlap for context continuity
3. **Embedding** — each chunk encoded into a 384-dimensional float32 vector using `all-MiniLM-L6-v2`
4. **FAISS Indexing** — vectors stored in a flat L2 FAISS index, persisted to disk at `backend/data/faiss_index`
5. **BM25 Indexing** — tokenized chunk text registered with BM25 for lexical retrieval
6. **DB Storage** — chunk content, FAISS ID, keywords, and metadata stored in `document_chunks` table

### Retrieval (Hybrid Search)

For every user query:

1. Query is embedded using the same MiniLM model
2. **FAISS** retrieves top-K semantically similar chunks
3. **BM25** retrieves top-K lexically matching chunks
4. Results merged using **Reciprocal Rank Fusion (RRF)** for balanced re-ranking
5. Final top-K chunks passed as context to the LLM

### Answer Generation

1. System prompt assembled with organization context
2. Retrieved chunks injected as numbered citations
3. LLM generates a streaming answer via **Server-Sent Events (SSE)**
4. Response includes: answer text, source citations, confidence score, related questions

### Fallback Mode

If `sentence-transformers` fails to load, the pipeline switches to a **deterministic mock embedding generator** — ensuring the system stays operational even without GPU/model access.

---

## 👥 Role-Based Access Control

NexusQuery implements a **3-tier RBAC** system enforced at both API dependencies and frontend route guards:

| Operation | Employee | Team Lead | Admin |
|-----------|:--------:|:---------:|:-----:|
| Search & Query AI Assistant | ✅ | ✅ | ✅ |
| Upload Documents & URLs | ✅ | ✅ | ✅ |
| Connect Git Repositories & Wikis | ✅ | ✅ | ✅ |
| Post, Comment, Vote & Bookmark in Feed | ✅ | ✅ | ✅ |
| Submit Content for Review | ✅ | ✅ | ✅ |
| Review & Approve Contributions | ❌ | ✅ | ✅ |
| View System Audit Logs | ❌ | ❌ | ✅ |
| Modify User Roles, Status & Reset Passwords | ❌ | ❌ | ✅ |
| Trigger System-Wide FAISS Reindex | ❌ | ❌ | ✅ |

Document-level permissions (`Public`, `Department`, `Admin`) are enforced on both Knowledge Hub listing and hybrid RAG search retrieval.

---

## 🔧 Troubleshooting

### Backend fails to start in production
Ensure `.env` defines `JWT_SECRET_KEY` (≥ 32 chars), `MYSQL_PASSWORD` (unless `DATABASE_URL` is set), and `DEFAULT_ADMIN_PASSWORD` when `BOOTSTRAP_ADMIN=true`. In `APP_ENV=development`, the backend automatically falls back to SQLite at `backend/data/nexusquery.db` if MySQL is unavailable.

### `sentence-transformers` or `faiss-cpu` unavailable
The pipeline automatically falls back to deterministic hash embeddings (`zlib.crc32`) and a pure-NumPy L2-normalized cosine vector index so the system remains operational on restricted hosts or offline environments.

### FAISS `libgomp` error on Linux
```bash
apt-get install libgomp1
```

### Frontend TypeScript & Production Build
Strict TypeScript (`strict`, `noUnusedLocals`, `noUnusedParameters`) is enabled in `frontend/tsconfig.app.json`. Run:
```bash
cd frontend
npm run build
```

### Docker — backend cannot connect to MySQL
The `depends_on` with `service_healthy` condition ensures MySQL is ready before the backend starts. If issues persist, increase the healthcheck `retries` in `docker-compose.yml`.

### Viewing API logs
```bash
# Local
cd backend
python -m uvicorn app.main:app --reload --log-level debug

# Docker
docker logs nexus_backend -f
```

---

## 🤝 Contributing

1. Fork the repository
2. Create your feature branch: `git checkout -b feature/amazing-feature`
3. Commit your changes: `git commit -m 'feat: add amazing feature'`
4. Push to the branch: `git push origin feature/amazing-feature`
5. Open a Pull Request

All contributions go through the **Contribution Review** pipeline built into NexusQuery AI itself!

---

## 📄 License

This project is licensed under the **MIT License**.

---

<div align="center">

Built with ❤️ for enterprise teams who deserve better knowledge tools.

**NexusQuery AI** · Enterprise Knowledge Discovery Platform · v1.0.0

</div>
