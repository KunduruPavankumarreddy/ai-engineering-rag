import sys
import time
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

import streamlit as st

from app.services.memory_service import add_message
from app.services.rag_service import ask_question
from app.pipeline import ingest_pdf
from app.upload import save_uploaded_file
from app.services.kb_service import increment_kb_version

if "messages" not in st.session_state:
    st.session_state.messages = []


st.set_page_config(
    page_title="AI Engineering RAG",
    page_icon="📚",
    layout="wide"
)

st.title("📚 AI Engineering RAG Assistant")

st.write("Ask questions about your uploaded PDF.")
st.header("📂 Upload PDF")

from app.services.memory_service import clear_memory
if st.button("🗑️ Clear Chat"):

    clear_memory()

    st.session_state.messages = []

    st.rerun()
uploaded_files = st.file_uploader(
    "Choose PDF files",
    type="pdf",
    accept_multiple_files=True
)
# -------------------------
# Process PDF
# -------------------------

if uploaded_files:

    if st.button("📥 Process PDF"):

        with st.spinner("Processing PDF..."):

            for uploaded_file in uploaded_files:

                pdf_path = save_uploaded_file(uploaded_file)

                ingest_pdf(pdf_path)

            new_version = increment_kb_version()

        st.success(
            f"PDF processed successfully! "
            f"Knowledge Base v{new_version}"
        )
        
# Display previous chat
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"]) 
# -------------------------
# Ask Question
# -------------------------

question = st.chat_input("Ask a question")

if question:

    # User
    st.session_state.messages.append(
        {
            "role": "user",
            "content": question
        }
    )


    with st.chat_message("user"):
        st.markdown(question)

    # AI
    with st.spinner("Searching..."):
        
        stream, docs, rewrite_time, retrieval_time = ask_question(question)

    with st.chat_message("assistant"):
        
        generation_start = time.time()

        answer = st.write_stream(stream)
        add_message("assistant", answer)
        
        generation_time = time.time() - generation_start

        st.divider()

        st.markdown("### 📚 Retrieved Sources")

        for i, doc in enumerate(docs, start=1):
           
           from pathlib import Path

           source = Path(
           doc.metadata.get("source", "Unknown PDF")
           ).name
           
           page = doc.metadata.get("page", "Unknown")
           
           with st.expander(
                f"📄 {source} • Page {page}"
            ):

                st.write(doc.page_content)
                
                
        st.divider()

        st.markdown("### ⚡ Performance")

        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric(
                "Rewrite",
                f"{rewrite_time:.2f}s"
            )
        with col2:
            st.metric(
                "Retrieval",
                f"{retrieval_time:.2f}s"
        )

        with col3:
            st.metric(
              "Generation",
              f"{generation_time:.2f}s"
          )
    st.divider()

            
        

    st.session_state.messages.append(
        {
            "role": "assistant",
            "content": answer
        }
    )