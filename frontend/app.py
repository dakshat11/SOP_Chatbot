import streamlit as st
import requests
import uuid
import os

# Configuration
API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000")

st.set_page_config(
    page_title="SOP Chatbot Demo",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Initialize session state for thread ID
if "thread_id" not in st.session_state:
    st.session_state.thread_id = str(uuid.uuid4())

if "messages" not in st.session_state:
    st.session_state.messages = []

# Function to check backend health
def check_backend_health():
    try:
        response = requests.get(f"{API_BASE_URL}/health", timeout=2)
        return response.status_code == 200
    except:
        return False

is_backend_up = check_backend_health()

# Sidebar for Navigation & Info
with st.sidebar:
    st.title("Navigation")
    page = st.radio("Go to", ["Chatbot", "Upload SOPs", "Project Details"])
    
    st.markdown("---")
    
    # Backend Status Indicator
    if is_backend_up:
        st.markdown("🟢 **Backend Status:** Online")
    else:
        st.markdown("🔴 **Backend Status:** Offline")
        st.caption("Please start the FastAPI server.")
    
    st.markdown("---")
    
    if st.button("🗑️ Clear Chat History", use_container_width=True):
        try:
            res = requests.delete(f"{API_BASE_URL}/chat/history/{st.session_state.thread_id}")
            if res.status_code == 200:
                st.session_state.messages = []
                st.toast("Chat history cleared successfully!", icon="✅")
            else:
                st.toast("Failed to clear history on server.", icon="⚠️")
        except Exception as e:
            st.toast(f"Error connecting to backend.", icon="❌")

if page == "Chatbot":
    st.title("🤖 SOP AI Chatbot")
    st.markdown("Ask questions based on the context of your uploaded Standard Operating Procedures.")
    
    if not is_backend_up:
        st.error("⚠️ Cannot connect to the backend server. Please make sure FastAPI is running.")
    
    # Empty State
    if len(st.session_state.messages) == 0:
        st.info("👋 Welcome! Try asking a question like 'What is the procedure for remote work?'")
    
    # Display chat messages
    for msg in st.session_state.messages:
        avatar = "🤖" if msg["role"] == "assistant" else "👤"
        with st.chat_message(msg["role"], avatar=avatar):
            st.markdown(msg["content"])
            
    # Chat input
    if prompt := st.chat_input("What is the process for...?"):
        # Display user message
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user", avatar="👤"):
            st.markdown(prompt)
            
        # Send to API
        with st.chat_message("assistant", avatar="🤖"):
            with st.spinner("Analyzing SOPs..."):
                try:
                    response = requests.post(
                        f"{API_BASE_URL}/chat/query",
                        json={"thread_id": st.session_state.thread_id, "message": prompt}
                    )
                    if response.status_code == 200:
                        reply = response.json().get("reply", "No reply received.")
                        st.markdown(reply)
                        st.session_state.messages.append({"role": "assistant", "content": reply})
                    else:
                        st.error(f"Server Error {response.status_code}: {response.text}")
                except Exception as e:
                    st.error(f"Failed to connect to backend: {str(e)}")

elif page == "Upload SOPs":
    st.title("📄 Upload SOP Documents")
    st.markdown("Add new Standard Operating Procedures (PDFs) to the chatbot's knowledge base.")
    
    if not is_backend_up:
        st.warning("⚠️ Backend is offline. Uploads will fail.")
        
    uploaded_files = st.file_uploader(
        "Drop your PDF files here", 
        type="pdf", 
        accept_multiple_files=True,
        help="You can select multiple files at once."
    )
    
    if st.button("Upload to Knowledge Base", type="primary", disabled=not uploaded_files or not is_backend_up):
        with st.spinner("Processing documents... This may take a moment."):
            try:
                files_payload = [
                    ("files", (f.name, f.getvalue(), "application/pdf")) 
                    for f in uploaded_files
                ]
                
                response = requests.post(
                    f"{API_BASE_URL}/sops/upload",
                    files=files_payload
                )
                
                if response.status_code == 200:
                    st.success(f"🎉 Successfully ingested {len(uploaded_files)} document(s)!")
                    st.balloons()
                    with st.expander("View Processing Details"):
                        st.json(response.json())
                else:
                    st.error(f"Upload failed: {response.text}")
            except Exception as e:
                st.error(f"Connection failed: {str(e)}")

elif page == "Project Details":
    st.title("ℹ️ Project Details")
    
    st.header("Tech Stack", divider="blue")
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("🖥️ Frontend")
        st.markdown("""
        * **Framework:** Streamlit
        * **Language:** Python
        * **Features:** 
            * Interactive Multi-page layout
            * Session state management (Chat history)
            * Dynamic file uploading
            * Real-time server health checks
        """)
        
    with col2:
        st.subheader("⚙️ Backend")
        st.markdown("""
        * **Framework:** FastAPI
        * **Language:** Python
        * **Vector Store:** ChromaDB (local persistence)
        * **AI Framework:** Custom Agent / LangChain
        """)
    
    st.header("🔄 Application Flow", divider="blue")
    st.markdown("""
    The application utilizes a **Retrieval-Augmented Generation (RAG)** architecture to provide accurate answers based on your specific operational documents.
    
    #### 1. Ingestion Phase (Upload SOPs)
    * **Upload:** Users upload PDF documents via the Streamlit frontend.
    * **Processing:** The FastAPI backend receives the PDFs and extracts the text content.
    * **Chunking:** The extracted text is split into smaller, semantically meaningful chunks.
    * **Embedding:** These chunks are passed through an embedding model to create vector representations.
    * **Storage:** The vectors and metadata are stored in a vector database (ChromaDB) for fast similarity search.
    
    #### 2. Retrieval & Generation Phase (Chatbot)
    * **Query:** The user asks a question in the chat interface.
    * **Embedding Query:** The backend converts the user's question into a vector using the same embedding model.
    * **Retrieval:** A similarity search is performed in the vector database to retrieve the most relevant SOP chunks.
    * **Prompting:** An AI agent is provided with the retrieved context, the user's question, and the chat history.
    * **Response:** The LLM generates a comprehensive answer restricted to the provided SOP context.
    * **Display:** The response is returned to the user in the Streamlit frontend.
    """)
