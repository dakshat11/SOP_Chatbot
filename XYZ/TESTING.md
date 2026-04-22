# Professional Testing Guide — SOP Chatbot
> Uses pytest properly with fixtures, mocking, markers, and real project examples.

---

# CHAPTER 1 — Testing Techniques Overview

There are multiple testing approaches. Here is what exists and when to use each:

```
TECHNIQUE           TOOL USED           WHAT IT IS
─────────────────────────────────────────────────────────────────────
Plain Python        if __name__         Run a file directly, see print output.
                                        Good for quick one-off checks while coding.
                                        NOT a professional test suite.

unittest            built-in Python     OOP-based test framework. Verbose.
                                        Still used in older codebases.

pytest              pip install pytest  Industry standard. Simpler syntax,
                                        powerful fixtures, plugins, auto-discovery.
                                        THIS is what you should use.

Mocking             unittest.mock       Technique (not a framework) to replace
                    (built into Python) real dependencies with fakes.
                                        Used INSIDE pytest tests.

pytest-mock         pip install         A pytest plugin that makes mocking
                    pytest-mock         cleaner inside pytest tests.
```

**This guide uses: pytest + unittest.mock (standard combination in industry)**

---

# CHAPTER 2 — How pytest Works

## Auto-Discovery Rules

pytest finds your tests automatically using these rules:

```
Files:      must be named  test_*.py  or  *_test.py
Functions:  must start with  test_
Classes:    must start with  Test  (optional, for grouping)
```

```python
# pytest WILL find and run this:
def test_ingest_pdf():
    ...

# pytest will NOT find this (wrong name):
def check_ingest_pdf():
    ...
def verify_upload():
    ...
```

## Running pytest

```bash
# Run all tests
pytest

# Run all tests with verbose output (shows each test name)
pytest -v

# Run a specific file
pytest tests/test_sops_service.py -v

# Run a specific function
pytest tests/test_sops_service.py::test_ingest_pdf_unit -v

# Run tests matching a keyword
pytest -k "ingest" -v

# Run with print output visible (useful for debugging)
pytest -v -s

# Stop after first failure
pytest -x

# Show which lines are NOT covered by tests
pytest --cov=services -v          # needs:  pip install pytest-cov
```

## What pytest Output Looks Like

```
# PASSING
tests/test_sops_service.py::test_ingest_pdf_unit         PASSED  [ 25%]
tests/test_sops_service.py::test_ingest_many_errors      PASSED  [ 50%]
tests/test_agent_service.py::test_retriever_node         PASSED  [ 75%]
tests/test_agent_service.py::test_chat_history_order     PASSED  [100%]
4 passed in 0.43s

# FAILING
tests/test_sops_service.py::test_ingest_pdf_unit         FAILED
  AssertionError: assert 0 > 0
  where 0 = PdfUploadResponse(chunks=0, ...).chunks
```

pytest tells you exactly which test failed, which line, and what the actual vs expected values were.

---

# CHAPTER 3 — Fixtures (The Most Important pytest Concept)

## What is a Fixture?

A fixture is a **reusable setup function** that provides data or objects to tests.
Instead of repeating setup code in every test, define it once and inject it.

```python
# WITHOUT fixtures — repeated setup in every test (bad)
def test_one():
    mock_page = MagicMock()
    mock_page.page_content = "SOP content"
    mock_page.metadata = {}
    # test uses mock_page

def test_two():
    mock_page = MagicMock()            # same setup again
    mock_page.page_content = "SOP content"
    mock_page.metadata = {}
    # test uses mock_page


# WITH fixtures — defined once, injected automatically (good)
@pytest.fixture
def mock_page():
    page = MagicMock()
    page.page_content = "SOP content about leave policy."
    page.metadata = {}
    return page

def test_one(mock_page):               # pytest injects it by matching the name
    assert "leave" in mock_page.page_content

def test_two(mock_page):               # same fixture, no repeated setup
    assert mock_page.metadata == {}
```

## Fixture Scope — How Long Does a Fixture Live?

```python
@pytest.fixture(scope="function")   # default — new copy for every test function
@pytest.fixture(scope="module")     # shared across all tests in one file
@pytest.fixture(scope="session")    # shared across the entire test run
```

```python
# Use function scope for anything mutable (MagicMock, state, dicts)
# Use session scope for expensive setup (real DB connection, loading a large file)

@pytest.fixture(scope="session")
def sample_pdf_bytes():
    # Expensive file read — only done once for the whole test run
    with open("tests/sample.pdf", "rb") as f:
        return f.read()
```

## conftest.py — Share Fixtures Across All Test Files

Any fixture in `tests/conftest.py` is automatically available to all test files
with no import needed.

```python
# tests/conftest.py

import pytest
from unittest.mock import MagicMock
from langchain_core.messages import HumanMessage, AIMessage
import os


@pytest.fixture
def mock_page():
    """A fake LangChain Document (one PDF page)."""
    page = MagicMock()
    page.page_content = "Employees are entitled to 15 days of annual leave."
    page.metadata = {}
    return page


@pytest.fixture
def three_mock_pages(mock_page):
    """Three identical fake pages."""
    return [mock_page, mock_page, mock_page]


@pytest.fixture
def sample_pdf_bytes():
    """Real PDF bytes — skips the test if file is missing."""
    path = os.path.join(os.path.dirname(__file__), "sample.pdf")
    if not os.path.exists(path):
        pytest.skip("Place a sample.pdf in tests/ to run this test")
    with open(path, "rb") as f:
        return f.read()


@pytest.fixture
def two_turn_history():
    """A 2-turn conversation history as plain dicts."""
    return [
        {"role": "user",      "content": "What is the leave policy?"},
        {"role": "assistant", "content": "Employees get 15 days annual leave."},
    ]


@pytest.fixture
def empty_history():
    """Empty history — first message in a session."""
    return []


@pytest.fixture
def fake_ai_reply():
    """A fake AIMessage returned by a mocked LLM."""
    return AIMessage(content="Based on the SOPs, leave policy is 15 days per year.")
```

---

# CHAPTER 4 — Mocking in pytest

## What is a Mock?

A mock is a **fake replacement** for a real dependency.
Use it when the real thing costs money, is slow, or has side effects.

```
Real OpenAI API call  →  costs money, needs internet, 500ms–2s per call
Mock OpenAI call      →  free, instant, returns whatever you define

Real ChromaDB write   →  writes to disk, persists between tests
Mock ChromaDB write   →  does nothing, no side effects
```

## Mocking Rule

```
Unit tests        →  mock ALL external calls (DB, APIs, file system)
Integration tests →  mock only paid APIs (OpenAI), use real local DB
E2E tests         →  mock NOTHING — everything is real
```

## Three Ways to Mock

### Way 1 — patch() as context manager (recommended)

```python
from unittest.mock import patch, MagicMock

def test_ingest_pdf_unit(three_mock_pages):
    with patch("services.sops_service.PyMuPDFLoader") as mock_loader, \
         patch("services.sops_service.vectorstore") as mock_vs:

        mock_loader.return_value.load.return_value = three_mock_pages
        mock_vs.add_documents.return_value = None

        result = ingest_pdf(b"fake bytes", "test.pdf")

    assert result.chunks > 0
    # After the with block, real PyMuPDFLoader and vectorstore are restored
```

### Way 2 — @patch decorator (cleaner for simple cases)

```python
from unittest.mock import patch

@patch("services.sops_service.vectorstore")
@patch("services.sops_service.PyMuPDFLoader")
def test_ingest(mock_loader, mock_vs, three_mock_pages):
    # Note: decorators are applied bottom-up, so loader is first arg
    mock_loader.return_value.load.return_value = three_mock_pages
    mock_vs.add_documents.return_value = None
    result = ingest_pdf(b"fake", "test.pdf")
    assert result.chunks > 0
```

### Way 3 — monkeypatch (pytest built-in, simple replacements)

```python
def test_with_monkeypatch(monkeypatch):
    monkeypatch.setattr(
        "services.sops_service.vectorstore.add_documents",
        lambda docs: None
    )
    # vectorstore.add_documents now does nothing for this test only
```

**Use Way 1 (context manager) for your project.** It is explicit and handles complex cases.

## The Patch Path Rule — Most Common Mistake

The path in patch() must be **where the object is USED, not where it is defined.**

```python
# sops_service.py has this import:
from langchain_community.document_loaders import PyMuPDFLoader

# Correct — patch where it is USED:
patch("services.sops_service.PyMuPDFLoader")         # ✅

# Wrong — patch where it is defined:
patch("langchain_community.document_loaders.PyMuPDFLoader")  # ❌ will not work
```

## What to Mock in Your Project

```
Function              What to Mock                      Patch Path
─────────────────────────────────────────────────────────────────────────────
ingest_pdf()          PyMuPDFLoader                     services.sops_service.PyMuPDFLoader
                      vectorstore                       services.sops_service.vectorstore
                      _splitter            ← NO MOCK    pure Python, no side effects

ingest_many()         ingest_pdf itself                 services.sops_service.ingest_pdf
                      OR mock its dependencies          same as above

retriever_node()      shared_retriever                  services.agent_service.shared_retriever

answers_node()        _llm                              services.agent_service._llm

chat()                agent (the compiled graph)        services.agent_service.agent
```

---

# CHAPTER 5 — Markers (Categorize Your Tests)

Markers label tests so you can run only the category you need.

## Setup — pytest.ini in project root

```ini
[pytest]
markers =
    unit: Fast tests — no external calls, runs instantly, free
    integration: Real ChromaDB, mocked OpenAI — runs in seconds, free
    e2e: Everything real — costs API money, run before releases only
testpaths = tests
```

## Using Markers on Tests

```python
import pytest

@pytest.mark.unit
def test_ingest_pdf_unit():
    ...

@pytest.mark.integration
def test_ingest_pdf_real_pdf():
    ...

@pytest.mark.e2e
def test_full_pipeline():
    ...
```

## Running by Marker

```bash
# During development — instant, free
pytest -m unit -v

# Before committing — still free
pytest -m "unit or integration" -v

# Before a release — spends API credits
pytest -v

# Everything except E2E
pytest -m "not e2e" -v
```

---

# CHAPTER 6 — The Dependency Problem in Your Project

## Your Function Dependency Tree

```
chat()
  └── agent.invoke()
        └── retriever_node()
              └── shared_retriever   (ChromaDB — external)
        └── answers_node()
              └── _llm               (OpenAI — external, paid)

ingest_pdf()
  └── PyMuPDFLoader                  (file system — external)
  └── _splitter                      (pure Python — no dependency)
  └── vectorstore.add_documents()    (ChromaDB — external)

ingest_many()
  └── ingest_pdf()                   (your own function)
```

## The Rule: Test Bottom-Up

Always verify the deepest level first before testing levels above it.

```
Level 1 (deepest):  _splitter logic            no dependencies — test directly
Level 2:            ingest_pdf()               mock vectorstore + loader
Level 3:            ingest_many()              mock ingest_pdf OR its dependencies
Level 4:            retriever_node()           mock shared_retriever
Level 5:            answers_node()             mock _llm
Level 6:            chat()                     mock agent.invoke()
Level 7 (top):      full pipeline E2E          nothing mocked
```

If Level 2 fails, fix it before testing Level 3.
A failing lower level makes all higher-level tests meaningless.

## Will Tests Work When Functions Depend on Each Other?

Yes — because you mock the dependency. The test for `ingest_many()` does not
actually call `ingest_pdf()`. It either mocks it or mocks its dependencies.

```python
# Option A — mock ingest_pdf itself inside ingest_many test
@pytest.mark.unit
def test_ingest_many_all_succeed():
    mock_result = PdfUploadResponse(
        sop_id="x", filename="a.pdf", documents=3, chunks=10, message="ok"
    )
    with patch("services.sops_service.ingest_pdf", return_value=mock_result):
        result = ingest_many([(b"pdf1", "a.pdf"), (b"pdf2", "b.pdf")])

    assert result.successful == 2
    assert result.failed == 0


# Option B — mock ingest_pdf's dependencies so ingest_pdf runs for real
# (integration-style unit test — tests both functions together)
@pytest.mark.unit
def test_ingest_many_via_dependencies(three_mock_pages):
    with patch("services.sops_service.PyMuPDFLoader") as mock_loader, \
         patch("services.sops_service.vectorstore") as mock_vs:

        mock_loader.return_value.load.return_value = three_mock_pages
        mock_vs.add_documents.return_value = None

        result = ingest_many([(b"pdf1", "a.pdf"), (b"pdf2", "b.pdf")])

    assert result.successful == 2
```

---

# CHAPTER 7 — Full Test Suite for Your Project

## Folder Structure

```
E:\Sop_based_chatbot\
  pytest.ini
  tests\
    __init__.py
    conftest.py
    sample.pdf           ← put a real small PDF here
    test_config.py
    test_schemas.py
    test_sops_service.py
    test_agent_service.py
    test_pipeline.py
```

---

## tests/test_config.py

```python
import pytest
from pathlib import Path
from core.config import settings


@pytest.mark.unit
def test_api_key_loaded():
    assert settings.openai_api_key is not None
    assert len(settings.openai_api_key) > 10


@pytest.mark.unit
def test_default_model_names():
    assert settings.model_name == "gpt-4o-mini"
    assert settings.embedding_model == "text-embedding-3-small"


@pytest.mark.unit
def test_chroma_dir_is_absolute():
    assert Path(settings.chroma_dir).is_absolute()


@pytest.mark.unit
def test_chroma_dir_contains_project_root():
    project_root = str(Path(__file__).resolve().parent.parent)
    assert settings.chroma_dir.startswith(project_root)
```

---

## tests/test_schemas.py

```python
import pytest
from pydantic import ValidationError
from schemas.pdf import PdfUploadResponse, PdfUploadBulkResponse
from schemas.chat import ChatRequest, ChatResponse


@pytest.mark.unit
def test_pdf_upload_response_valid():
    r = PdfUploadResponse(
        sop_id="abc-123", filename="manual.pdf",
        documents=5, chunks=23, message="Ingested successfully"
    )
    assert r.sop_id == "abc-123"
    assert r.documents == 5
    assert r.chunks == 23


@pytest.mark.unit
def test_pdf_upload_response_missing_field_raises():
    with pytest.raises(ValidationError):
        PdfUploadResponse(
            filename="manual.pdf", documents=5, chunks=23, message="ok"
            # sop_id intentionally missing
        )


@pytest.mark.unit
def test_bulk_response_structure():
    r = PdfUploadBulkResponse(
        total=3, successful=2, failed=1,
        results=[
            PdfUploadResponse(sop_id="x", filename="a.pdf", documents=3, chunks=10, message="ok"),
            PdfUploadResponse(sop_id="y", filename="b.pdf", documents=2, chunks=8,  message="ok"),
        ],
        errors=[{"filename": "c.pdf", "reason": "corrupted"}]
    )
    assert r.total == 3
    assert len(r.results) == 2
    assert r.errors[0]["filename"] == "c.pdf"


@pytest.mark.unit
def test_chat_request_valid():
    r = ChatRequest(thread_id="t-001", message="What is leave policy?")
    assert r.thread_id == "t-001"


@pytest.mark.unit
def test_chat_response_valid():
    r = ChatResponse(thread_id="t-001", reply="Leave is 15 days.")
    assert r.reply == "Leave is 15 days."
```

---

## tests/test_sops_service.py

```python
import pytest
from unittest.mock import patch, MagicMock
from schemas.pdf import PdfUploadResponse, PdfUploadBulkResponse
from services.sops_service import ingest_pdf, ingest_many


@pytest.mark.unit
def test_ingest_pdf_returns_correct_schema(three_mock_pages):
    with patch("services.sops_service.PyMuPDFLoader") as mock_loader, \
         patch("services.sops_service.vectorstore") as mock_vs:

        mock_loader.return_value.load.return_value = three_mock_pages
        mock_vs.add_documents.return_value = None

        result = ingest_pdf(b"fake pdf content", "test.pdf")

    assert isinstance(result, PdfUploadResponse)
    assert result.filename == "test.pdf"
    assert result.chunks > 0
    assert result.message == "Ingested successfully"
    assert len(result.sop_id) > 0


@pytest.mark.unit
def test_ingest_pdf_generates_unique_sop_ids(three_mock_pages):
    with patch("services.sops_service.PyMuPDFLoader") as mock_loader, \
         patch("services.sops_service.vectorstore") as mock_vs:

        mock_loader.return_value.load.return_value = three_mock_pages
        mock_vs.add_documents.return_value = None

        r1 = ingest_pdf(b"content", "file1.pdf")
        r2 = ingest_pdf(b"content", "file2.pdf")

    assert r1.sop_id != r2.sop_id


@pytest.mark.unit
def test_ingest_pdf_defaults_filename_to_unknown(three_mock_pages):
    with patch("services.sops_service.PyMuPDFLoader") as mock_loader, \
         patch("services.sops_service.vectorstore") as mock_vs:

        mock_loader.return_value.load.return_value = three_mock_pages
        mock_vs.add_documents.return_value = None

        result = ingest_pdf(b"content", None)

    assert result.filename == "unknown.pdf"


@pytest.mark.unit
def test_ingest_pdf_adds_metadata_to_chunks(three_mock_pages):
    captured_docs = []

    with patch("services.sops_service.PyMuPDFLoader") as mock_loader, \
         patch("services.sops_service.vectorstore") as mock_vs:

        mock_loader.return_value.load.return_value = three_mock_pages
        mock_vs.add_documents.side_effect = lambda docs: captured_docs.extend(docs)

        result = ingest_pdf(b"content", "policy.pdf")

    for doc in captured_docs:
        assert doc.metadata.get("sop_id") == result.sop_id
        assert doc.metadata.get("file_name") == "policy.pdf"


@pytest.mark.unit
def test_ingest_pdf_raises_on_loader_failure():
    with patch("services.sops_service.PyMuPDFLoader") as mock_loader:
        mock_loader.return_value.load.side_effect = Exception("Corrupted PDF")

        with pytest.raises(Exception, match="Corrupted PDF"):
            ingest_pdf(b"bad content", "broken.pdf")


@pytest.mark.unit
def test_ingest_many_all_succeed(three_mock_pages):
    with patch("services.sops_service.PyMuPDFLoader") as mock_loader, \
         patch("services.sops_service.vectorstore") as mock_vs:

        mock_loader.return_value.load.return_value = three_mock_pages
        mock_vs.add_documents.return_value = None

        result = ingest_many([(b"pdf1", "a.pdf"), (b"pdf2", "b.pdf"), (b"pdf3", "c.pdf")])

    assert result.total == 3
    assert result.successful == 3
    assert result.failed == 0
    assert len(result.errors) == 0


@pytest.mark.unit
def test_ingest_many_bad_file_does_not_stop_others(three_mock_pages):
    call_count = 0

    def loader_side_effect(path):
        nonlocal call_count
        call_count += 1
        mock = MagicMock()
        if call_count == 2:
            mock.load.side_effect = ValueError("Corrupted")
        else:
            mock.load.return_value = three_mock_pages
        return mock

    with patch("services.sops_service.PyMuPDFLoader", side_effect=loader_side_effect), \
         patch("services.sops_service.vectorstore") as mock_vs:

        mock_vs.add_documents.return_value = None
        result = ingest_many([
            (b"good",  "good1.pdf"),
            (b"bad",   "bad.pdf"),
            (b"good",  "good2.pdf"),
        ])

    assert result.total == 3
    assert result.successful == 2
    assert result.failed == 1
    assert result.errors[0]["filename"] == "bad.pdf"
    assert "Corrupted" in result.errors[0]["reason"]


@pytest.mark.integration
def test_ingest_pdf_with_real_file(sample_pdf_bytes):
    with patch("services.sops_service._embedding_model") as mock_embed:
        mock_embed.embed_documents.return_value = [[0.1] * 1536] * 100

        result = ingest_pdf(sample_pdf_bytes, "sample.pdf")

    assert result.documents > 0
    assert result.chunks >= result.documents
    assert result.filename == "sample.pdf"
```

---

## tests/test_agent_service.py

```python
import pytest
from unittest.mock import patch, MagicMock
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from services.agent_service import retriever_node, answers_node, chat, AgentState


@pytest.mark.unit
def test_retriever_node_populates_context(mock_page):
    with patch("services.agent_service.shared_retriever") as mock_ret:
        mock_ret.invoke.return_value = [mock_page, mock_page]

        state = AgentState(
            messages=[HumanMessage(content="What is leave policy?")],
            context=""
        )
        result = retriever_node(state)

    assert "context" in result
    assert len(result["context"]) > 0
    assert "annual leave" in result["context"]


@pytest.mark.unit
def test_retriever_node_uses_last_message_only(mock_page):
    with patch("services.agent_service.shared_retriever") as mock_ret:
        mock_ret.invoke.return_value = [mock_page]

        state = AgentState(
            messages=[
                HumanMessage(content="Hello"),
                AIMessage(content="Hi there"),
                HumanMessage(content="What is sick leave policy?"),
            ],
            context=""
        )
        retriever_node(state)

    mock_ret.invoke.assert_called_once_with("What is sick leave policy?")


@pytest.mark.unit
def test_answers_node_returns_ai_message(fake_ai_reply):
    with patch("services.agent_service._llm") as mock_llm:
        mock_llm.invoke.return_value = fake_ai_reply

        state = AgentState(
            messages=[HumanMessage(content="What is leave policy?")],
            context="Employees get 15 days leave."
        )
        result = answers_node(state)

    assert "messages" in result
    assert isinstance(result["messages"][0], AIMessage)
    assert "15 days" in result["messages"][0].content


@pytest.mark.unit
def test_answers_node_injects_context_into_system_message(fake_ai_reply):
    captured = {}

    def capture_invoke(messages):
        captured["messages"] = messages
        return fake_ai_reply

    with patch("services.agent_service._llm") as mock_llm:
        mock_llm.invoke.side_effect = capture_invoke

        state = AgentState(
            messages=[HumanMessage(content="Question?")],
            context="This is SOP context about leave."
        )
        answers_node(state)

    system_msg = captured["messages"][0]
    assert isinstance(system_msg, SystemMessage)
    assert "This is SOP context about leave." in system_msg.content


@pytest.mark.unit
def test_chat_builds_correct_message_order(two_turn_history, fake_ai_reply):
    captured = {}

    def fake_invoke(state):
        captured["messages"] = state["messages"]
        return {"messages": [*state["messages"], fake_ai_reply], "context": ""}

    with patch("services.agent_service.agent") as mock_agent:
        mock_agent.invoke.side_effect = fake_invoke
        chat("t-001", "What about sick leave?", two_turn_history)

    msgs = captured["messages"]
    assert len(msgs) == 3
    assert isinstance(msgs[0], HumanMessage)
    assert isinstance(msgs[1], AIMessage)
    assert isinstance(msgs[2], HumanMessage)
    assert msgs[2].content == "What about sick leave?"


@pytest.mark.unit
def test_chat_returns_last_ai_content_as_string(two_turn_history, fake_ai_reply):
    def fake_invoke(state):
        return {"messages": [*state["messages"], fake_ai_reply], "context": ""}

    with patch("services.agent_service.agent") as mock_agent:
        mock_agent.invoke.side_effect = fake_invoke
        reply = chat("t-001", "Question?", two_turn_history)

    assert reply == fake_ai_reply.content
    assert isinstance(reply, str)


@pytest.mark.unit
def test_chat_empty_history_sends_one_message(empty_history, fake_ai_reply):
    captured = {}

    def fake_invoke(state):
        captured["messages"] = state["messages"]
        return {"messages": [*state["messages"], fake_ai_reply], "context": ""}

    with patch("services.agent_service.agent") as mock_agent:
        mock_agent.invoke.side_effect = fake_invoke
        chat("t-new", "First question", empty_history)

    assert len(captured["messages"]) == 1
    assert captured["messages"][0].content == "First question"
```

---

## tests/test_pipeline.py — E2E

```python
import pytest
from services.sops_service import ingest_pdf
from services.agent_service import chat


@pytest.mark.e2e
def test_upload_then_query(sample_pdf_bytes):
    upload = ingest_pdf(sample_pdf_bytes, "sample.pdf")
    assert upload.chunks > 0

    reply = chat(
        thread_id="e2e-001",
        user_message="Give me a summary of this document.",
        history=[]
    )
    assert isinstance(reply, str) and len(reply) > 20


@pytest.mark.e2e
def test_follow_up_question_uses_history(sample_pdf_bytes):
    first = chat(
        thread_id="e2e-002",
        user_message="What is the main topic?",
        history=[]
    )
    second = chat(
        thread_id="e2e-002",
        user_message="Can you elaborate?",
        history=[
            {"role": "user",      "content": "What is the main topic?"},
            {"role": "assistant", "content": first},
        ]
    )
    assert isinstance(second, str) and len(second) > 20


@pytest.mark.e2e
def test_off_topic_question_returns_sop_not_found(sample_pdf_bytes):
    reply = chat(
        thread_id="e2e-003",
        user_message="What is the capital of France?",
        history=[]
    )
    # System prompt instructs the bot to say this when answer is not in SOPs
    assert "SOP" in reply or "Please ask" in reply or "not found" in reply.lower()
```

---

# CHAPTER 8 — Bugs in Your Current Code (Found by Tests)

## Bug 1 — Wrong return type annotation
```python
# ❌ PdfUpload does not exist after renaming
def ingest_pdf(...) -> PdfUpload:
# ✅ Fix
def ingest_pdf(...) -> PdfUploadResponse:
```

## Bug 2 — ingest_many return inside the loop
```python
# ❌ Returns after first file only
for file_bytes, filename in files:
    ...
    return PdfUploadBulkResponse(...)   # inside loop

# ✅ Fix — outdent to outside the loop
for file_bytes, filename in files:
    ...

return PdfUploadBulkResponse(...)       # outside loop
```

## Bug 3 — answers_node index instead of slice
```python
# ❌ Returns a single BaseMessage object — crashes _llm.invoke()
recent_history = state["messages"][-MAX_TOKEN_COUNT]

# ✅ Fix — colon makes it a proper list slice
recent_history = state["messages"][-MAX_TOKEN_COUNT:]
```

## Bug 4 — agent.invoke typo
```python
# ❌ KeyError at runtime — AgentState has no field "message"
result = agent.invoke({"message": messages, "context": ""})

# ✅ Fix
result = agent.invoke({"messages": messages, "context": ""})
```

## Bug 5 — ingest_pdf documents field uses wrong variable
```python
# ❌ Both show chunk count — documents should be page count
return PdfUploadResponse(
    documents=len(chunks),   # wrong
    chunks=len(chunks),
    ...
)

# ✅ Fix
return PdfUploadResponse(
    documents=len(pages),    # number of PDF pages
    chunks=len(chunks),      # number of chunks after splitting
    ...
)
```

---

# CHAPTER 9 — Testing Workflow to Follow Every Day

```
Writing a new function?
  1. Write the function
  2. Write a pytest unit test for it in the matching test file
  3. Run:  pytest tests/test_that_file.py -v -s
  4. If it fails → fix the function (not the test)
  5. Only move to the next function when this one is green

Before using function A inside function B?
  Is function A already tested and green?
    YES → use it
    NO  → test it first

Before running the server?
  pytest -m unit -v            must be all green
  pytest -m integration -v     must be all green

Before a release or client demo?
  pytest -v                    all tests including E2E
```

---

# CHAPTER 10 — Quick Reference

## Assert Cheatsheet
```python
assert result == "expected value"
assert result is not None
assert isinstance(result, PdfUploadResponse)
assert len(result.results) == 2
assert result.chunks > 0
assert "leave" in reply.lower()
assert result.failed == 0

# Assert an exception is raised
with pytest.raises(ValidationError):
    ChatRequest(thread_id="x", message="")

# Assert exception message matches
with pytest.raises(Exception, match="Corrupted PDF"):
    ingest_pdf(b"bad", "broken.pdf")
```

## Mock Cheatsheet
```python
from unittest.mock import patch, MagicMock

# Replace a function/object for the duration of the with block
with patch("services.sops_service.vectorstore") as mock_vs:
    mock_vs.add_documents.return_value = None

# Create a fake object with any attributes
obj = MagicMock()
obj.page_content = "SOP text"
obj.metadata = {"sop_id": "abc"}

# Make a mock raise an error
with patch("services.sops_service.PyMuPDFLoader") as mock:
    mock.return_value.load.side_effect = Exception("Bad file")

# Verify a mock was called with specific arguments
mock_ret.invoke.assert_called_once_with("leave policy")

# Capture what arguments a mock was called with
captured = {}
def capture(arg): captured["arg"] = arg
mock_fn.side_effect = capture
```

## When a Test Fails
```
1. Read the full error output — do not skip the traceback
2. Find which assert line failed
3. Add a print(result) before the failing assert
4. Run with:  pytest tests/file.py::test_name -v -s
5. Ask: is the FUNCTION wrong, or was my EXPECTATION wrong?
6. Fix the function if logic is wrong
7. Fix the assert only if your expectation was genuinely incorrect
```

---

*Run `pytest -m unit -v` every time you finish writing a function.*
*Keep this file open while developing.*