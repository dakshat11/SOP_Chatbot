
# 🏗️ Developer Build Workflow — Universal Guide
> *Build from the inside out. Data → Logic → Interface.*  
> Never touch endpoints until services work. Never touch services until data is defined.


---

## 🧠 Core Principle

> **Always ask — "What does this depend on?" Build that first.**

Think of it like a house:
- You don't install windows before the walls
- You don't build walls before the foundation

---

## 🗺️ The Universal Build Order

```
Phase 1 → Foundation        (Config, DB, Constants)
Phase 2 → Data Shape        (Models, Schemas)
Phase 3 → Data Access       (Repositories / DB Queries)
Phase 4 → Core Services     (Business Logic)
Phase 5 → API Layer         (Endpoints / Routes)
Phase 6 → Integration       (Wire + E2E Test)
Phase 7 → Cross-cutting     (Auth, Middleware, Error Handling)
```

---

## ✅ Phase 1 — Foundation
*"Set up everything the whole app depends on"*

### What to build:
| File | Purpose |
|---|---|
| `config.py` | Env vars, model names, DB URL, API keys |
| `database.py` | DB connection, session factory |
| `constants.py` | Chunk size, overlap, top_k, max history |
| `logger.py` | App-wide logging setup |

### Stop Condition:
- [ ] App boots without errors
- [ ] DB connection is verified
- [ ] All env vars are loaded and validated
- [ ] Nothing else built yet

---

## ✅ Phase 2 — Data Shape (Models + Schemas)
*"Define what your data looks like before touching any logic"*

### What to build:
```
models/
  user.py           → User table
  session.py        → ChatSession table
  message.py        → ChatMessage table
  document.py       → SOP document metadata table

schemas/
  auth.py           → LoginRequest, TokenResponse
  document.py       → SOPUploadResponse, SOPListItem
  chat.py           → ChatQueryRequest, ChatQueryResponse
```

### Stop Condition:
- [ ] All DB tables created and migrated
- [ ] All Pydantic schemas written
- [ ] No TODO comments in model/schema files
- [ ] No business logic in this phase

---

## ✅ Phase 3 — Data Access (Repository Layer)
*"Write all DB queries in one place before any service uses them"*

### What to build:
```
repositories/
  user_repo.py        → get_user_by_email(), create_user()
  session_repo.py     → create_session(), get_session_by_thread()
  message_repo.py     → save_message(), get_messages_by_thread()
  document_repo.py    → save_document_metadata(), list_documents()
```

### Pattern to follow:
```python
# Every repo function takes a db session and returns a model or None
def get_session_by_thread(db: Session, thread_id: str) -> ChatSession | None:
    return db.query(ChatSession).filter(
        ChatSession.thread_id == thread_id
    ).first()
```

### Stop Condition:
- [ ] Every DB operation the app needs is written
- [ ] Each function tested in isolation (plain script)
- [ ] No service or endpoint logic here

---

## ✅ Phase 4 — Core Services
*"Now build the actual brain of the app"*

### Build in this sub-order:

```
services/
  1. embedding_service.py   → chunk text, generate embeddings, store in vectorDB
  2. retriever_service.py   → query vectorDB, return relevant chunks
  3. llm_service.py         → send prompt to LLM, get response
  4. document_service.py    → PDF parse → embed → store flow
  5. chat_service.py        → history + context + query → answer
  6. agent_service.py       → voice/text routing, tool use
```

### Why this sub-order?
```
embedding_service  ←  retriever depends on this
retriever_service  ←  chat depends on this
llm_service        ←  chat depends on this
document_service   ←  uses embedding_service
chat_service       ←  uses retriever + llm + repos
agent_service      ←  uses chat_service
```

### Stop Condition:
- [ ] `chat_service.query(thread_id, question)` works in a plain Python script
- [ ] `document_service.upload(file)` parses, embeds, and stores correctly
- [ ] Voice and text routing works in isolation
- [ ] No HTTP / endpoint code yet

### Test script pattern:
```python
# test_phase4.py — run this before moving to Phase 5
from services.chat_service import query

result = query(
    thread_id="test-123",
    question="What is the leave policy?"
)
print(result)  # Must work before touching any endpoint
```

---

## ✅ Phase 5 — API Layer (Endpoints)
*"Now expose what already works"*

### What to build:
```
routers/
  auth.py       → POST /auth/login, POST /auth/refresh
  document.py   → POST /sop/upload, GET /sop/list   (client only)
  chat.py       → POST /chat/session, POST /chat/query
  voice.py      → POST /voice/query
```

### Golden rule — keep endpoints THIN:
```python
# ✅ Correct — thin endpoint
@router.post("/chat/query")
async def query(body: ChatQueryRequest, user=Depends(get_current_user)):
    result = await chat_service.query(user.id, body.thread_id, body.question)
    return result

# ❌ Wrong — logic leaking into route
@router.post("/chat/query")
async def query(body: ChatQueryRequest):
    docs = vectorstore.search(body.question)   # ← belongs in service
    context = "\n".join(docs)                  # ← belongs in service
    response = openai.chat(...)                # ← belongs in service
    return response
```

### Stop Condition:
- [ ] All routes defined and registered
- [ ] Each route calls exactly one service function
- [ ] No business logic inside route handlers
- [ ] Manually tested via Postman or curl

---

## ✅ Phase 6 — Wire + Test End to End
*"Connect all phases and test the happy path"*

### Test checklist:
- [ ] Upload a PDF → does it chunk, embed, store correctly?
- [ ] Ask a question → does it retrieve, answer, save history?
- [ ] Ask a follow-up → does it remember context?
- [ ] New session → does old history not bleed in?
- [ ] Client-only routes blocked for employee role?
- [ ] Voice query returns correct response?

---

## ✅ Phase 7 — Cross-cutting Concerns
*"Add these last so they don't distract from core logic"*

### What to build:
```
middleware/
  auth_middleware.py     → JWT validation on every protected route
  error_handler.py       → global exception handler
  rate_limiter.py        → per user / per client limits
  request_logger.py      → log every request and response
```

### Stop Condition:
- [ ] JWT validation works on all protected routes
- [ ] Global error handler returns clean JSON errors
- [ ] Rate limiting tested
- [ ] All requests logged with user_id and thread_id

---

## 🚦 The Rule That Stops Context Switching

> **Never move to the next phase until the current phase is complete and tested.**

### When you feel like switching mid-phase, ask:
1. Which phase am I in right now?
2. Is the stop condition for this phase met?
3. If no → finish it. If yes → move forward.

---

## 🗂️ Final Folder Structure (RAG Voice+Text Agent)

```
project/
├── config.py
├── database.py
├── constants.py
├── logger.py
│
├── models/
│   ├── user.py
│   ├── session.py
│   ├── message.py
│   └── document.py
│
├── schemas/
│   ├── auth.py
│   ├── chat.py
│   └── document.py
│
├── repositories/
│   ├── user_repo.py
│   ├── session_repo.py
│   ├── message_repo.py
│   └── document_repo.py
│
├── services/
│   ├── embedding_service.py
│   ├── retriever_service.py
│   ├── llm_service.py
│   ├── document_service.py
│   ├── chat_service.py
│   └── agent_service.py
│
├── routers/
│   ├── auth.py
│   ├── document.py
│   ├── chat.py
│   └── voice.py
│
├── middleware/
│   ├── auth_middleware.py
│   ├── error_handler.py
│   └── rate_limiter.py
│
└── main.py
```

---

## 📊 Quick Reference Table

| Phase | What | Stop Condition |
|---|---|---|
| 1 — Foundation | Config, DB, Logger | App boots, DB connects |
| 2 — Data Shape | Models, Schemas | Tables migrated, schemas typed |
| 3 — Data Access | Repositories | All DB queries work standalone |
| 4 — Services | Business logic | `chat_service.query()` works in script |
| 5 — Endpoints | Routes | Thin routes, tested via Postman |
| 6 — Integration | E2E wiring | Full happy path tested |
| 7 — Cross-cutting | Auth, errors, logs | JWT works, errors return clean JSON |

---

*Remember: A confused developer builds in circles. A disciplined developer builds in layers.*