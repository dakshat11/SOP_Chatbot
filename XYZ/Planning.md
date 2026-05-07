# Product and scope
A platform where client (Admin) which can be any company can upload their SOP's in to the vector database
The employees (users) interact with that chatbot regarding to their SOP's
The chatbot should not answer beyond the knowledge it has.

# Architecture
We will be developing a well-structured fastapi (client-server) app with layers like api, schemas, services,
models, core.
Currently focused on a single tenant system with no external service needed (llm model hosted locally- Ollama)

# API design
First we will focus on SOP upload (client), Chat or Query (employee) then we can add auth layers on it.

# Database
Going to use PostgreSQL for storing the users/admin details, Sops will be stored in the form of vectors in the 
VectorDB and the Raw files to be stored locally.

# Auth & Security
Auth is the later stage. Going to use jwt auth (role based access control). Only clients can access the SOP's 
upload.

# Tech stack
Fastapi, Streamlit, SQLAlchemy, Langchain, Ollama

# Data flow
Client uploads SOPs -> Employee query's the Chatbot ->LLM model calls the RAG tool and does retrives relevant SOPs
-> llm generates the final output

1. i defined the core files. the config and the constants (chunks size, top k)
2. the developed the schemas (chat and pdf/sop schemas)
3. wrote ingestion pipeline for sop in sops service.
4. 



# THINGS TO FOCUS ON 
External communication 
1. LLM api call (chat / embedding for rag)  -- Ollama model [LOCAL]
2. Vector DB API call (storing SOPs) -- Chroma DB [LOCAL]
3. Hosting the App Cloud platform -- Local hosting.