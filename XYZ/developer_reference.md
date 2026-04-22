# Developer Reference Guide
> A personal reference for building projects with clarity and discipline.
> Two topics: Mental Model Building + Code Verification Practices.

---

# PART 1 — Building a Clear Mental Model Before Coding

## The Core Rule

> **Never write code for something you haven't understood in plain English first.**

If you cannot explain a component in one sentence, you are not ready to code it.

---

## The 3 Questions to Answer for Every Component

Before touching any file, answer these three:

```
1. WHAT exists      →  what are the components and data structures
2. HOW it flows     →  how does data move between components
3. WHY each piece   →  what specific problem does this component solve
```

If any answer is unclear, stop and think — do not start coding.

---

## Step 1 — Write the System 1-Liner

Describe the entire system in one sentence before anything else.

```
Example (SOP Chatbot):
"Client uploads SOPs → stored in vectorDB →
 employee asks question → relevant chunks retrieved →
 LLM answers using only those chunks."
```

If you cannot write this sentence, you do not understand the system well enough to build it.

---

## Step 2 — Map Every Data Structure Before Writing Logic

Ask: *"What does the data look like at each stage of the pipeline?"*

Write this out explicitly before creating any class or function.

```
Example (SOP Chatbot pipeline):

PDF file bytes          →  raw input from client
PyMuPDF pages           →  List[Document]
After splitting         →  List[Document]  (smaller chunks)
After embedding         →  List[float]     (vector)
Stored in ChromaDB      →  vector + metadata (sop_id, filename)
Retrieved chunks        →  List[Document]
LLM input               →  List[BaseMessage]
LLM output              →  AIMessage
API response            →  ChatResponse (thread_id, reply)
```

When you know your data shapes, your function signatures write themselves.
You will never get midway and ask "what should this function return?"

---

## Step 3 — Draw the Full Pipeline Explicitly

Draw the complete data flow BEFORE writing services or endpoints.
This takes 10 minutes and saves hours of mid-code confusion.

```
Template:

[Actor]
  → endpoint called (input type)
  → service function
      → sub-function or external call
      → sub-function or external call
  → response returned (output type)
```

```
Example (SOP Chatbot):

[Client]
  → POST /sop/upload  (List[UploadFile])
  → ingest_many()
      → ingest_pdf()  per file
          → PyMuPDFLoader  → pages (List[Document])
          → splitter       → chunks (List[Document])
          → vectorstore    → stored in ChromaDB
  → PdfUploadBulkResponse

[Employee]
  → POST /chat/query  (thread_id, message)
  → chat()
      → convert history dicts → LangChain message objects
      → agent.invoke()
          → retriever_node  → searches vectorDB with last message
          → answer_node     → LLM answers using context + history
      → return string reply
  → ChatResponse
```

---

## Step 4 — Define Every File's Responsibility in One Sentence

For every file you are about to create, write what it owns.
If you cannot write one sentence, you do not need that file yet.

```
Template:
  filename.py  →  "owns / handles / defines ___"
```

```
Example (SOP Chatbot):

core/config.py         →  "reads env vars, exposes a single settings object"
core/constants.py      →  "hardcoded tuning values, nothing else"
core/database.py       →  "DB connection and session factory"
schemas/pdf.py         →  "defines the shape of PDF API responses"
schemas/chat.py        →  "defines the shape of chat request and response"
services/sops_service  →  "owns everything related to SOP documents"
services/agent_service →  "owns conversation logic, uses sops retriever"
main.py                →  "wires everything together, defines endpoints"
```

---

## Step 5 — Write Down Assumptions Explicitly

Before coding, list every assumption you are making.
Each assumption is a future decision point — when requirements change,
you know exactly what to revisit.

```
Template:
  ASSUMPTION: [what you are assuming]
  IMPACT IF WRONG: [what breaks if this changes]
```

```
Example (SOP Chatbot):

ASSUMPTION: All employees share the same SOPs
IMPACT IF WRONG: Need per-tenant vectorDB isolation

ASSUMPTION: Client uploads only PDFs
IMPACT IF WRONG: Need to handle DOCX, TXT, images

ASSUMPTION: Chat history lives in memory (no DB)
IMPACT IF WRONG: History lost on server restart

ASSUMPTION: Only answer from SOPs, not general knowledge
IMPACT IF WRONG: System prompt and retrieval logic must change
```

---

## Step 6 — Define Component Boundaries (Who Owns What)

Before services talk to each other, define their boundaries.
Draw a box for each service and write what it owns vs what it borrows.

```
Template:

┌─────────────────────┐      ┌─────────────────────┐
│   service_a.py      │      │   service_b.py       │
│                     │      │                      │
│  OWNS:              │      │  OWNS:               │
│    - componentX     │      │    - componentY      │
│    - componentZ     │      │                      │
│                     │      │  BORROWS:            │
│                     │──────│──▶ componentX        │
└─────────────────────┘      └─────────────────────┘
```

```
Example (SOP Chatbot):

┌──────────────────────────┐      ┌──────────────────────────┐
│    sops_service.py       │      │    agent_service.py      │
│                          │      │                          │
│  OWNS:                   │      │  OWNS:                   │
│    vectorstore            │      │    AgentState            │
│    shared_retriever  ─────│──────│──▶ (imported, not owned) │
│    ingest_pdf()           │      │    retriever_node        │
│    ingest_many()          │      │    answer_node           │
│                           │      │    build_agent()         │
│  "I manage SOPs"          │      │    chat()                │
└──────────────────────────┘      │                          │
                                   │  "I manage conversation" │
                                   └──────────────────────────┘
```

---

## The Mental Model Checklist

Use this before starting any new project or feature.

```
□ Written the system 1-liner
□ Mapped data structures at every stage of the pipeline
□ Drew the full data flow diagram
□ Defined every file's responsibility in one sentence
□ Listed all assumptions with their impact if wrong
□ Drew component boundaries — who owns what, who borrows what
□ Can explain the entire system out loud without looking at code
```

If any box is unchecked → stop, answer it, then code.

---