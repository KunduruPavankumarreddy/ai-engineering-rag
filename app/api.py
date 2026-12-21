from uuid import uuid4

from fastapi import FastAPI, UploadFile, File, Header
from fastapi import HTTPException

from app.services.health_service import check_health
from app.pipeline import ingest_pdf
from app.upload import save_uploaded_file
from app.logger import logger
from app.exceptions.handlers import global_exception_handler
from app.models.schemas import QueryRequest, QueryResponse
from app.services.rag_service import ask_question
from app.services.memory_service import add_message

app = FastAPI(
    title="AI Engineering RAG API",
    version="1.0.0"
)

app.add_exception_handler(
    Exception,
    global_exception_handler
)


@app.get("/")
def home():
    return {
        "message": "AI Engineering RAG API"
    }


@app.post(
    "/query",
    response_model=QueryResponse
)
def query(
    request: QueryRequest,
    x_conversation_id: str | None = Header(default=None)
):
    conversation_id = x_conversation_id or str(uuid4())

    try:
        stream, docs, rewrite_time, retrieval_time = ask_question(
            request.question,
            conversation_id=conversation_id
        )
    except Exception as e:
        logger.error(f"Query processing failed: {e}")
        raise HTTPException(
            status_code=500,
            detail="unable to process your request"
        ) from e

    answer = ""

    try:
        for chunk in stream:
            content = chunk.content if hasattr(chunk, "content") else chunk
            if content:
                answer += str(content)
    except Exception as e:
        logger.error(f"Answer streaming failed: {e}")
        raise HTTPException(
            status_code=500,
            detail="unable to process your request"
        ) from e

    add_message("assistant", answer, conversation_id=conversation_id)

    return QueryResponse(
        answer=answer,
        conversation_id=conversation_id
    )


@app.post("/upload")
def upload_pdf(
    file: UploadFile = File(...)
):
    pdf_path = save_uploaded_file(file)
    ingest_pdf(pdf_path)

    return {
        "message": "PDF processed successfully.",
        "file": file.filename
    }


@app.get("/health")
def health():
    return check_health()
