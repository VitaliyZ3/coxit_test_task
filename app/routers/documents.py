import logging
import os
import uuid as uuid_pkg

from fastapi import APIRouter, Depends, HTTPException, Path, UploadFile
from openai import AsyncOpenAI
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db, get_openai_client
from app.models import Document
from app.schemas import DocumentDetailResponse, DocumentResponse
from app.services.pdf_parser import extract_images, extract_text_as_markdown, get_page_count
from app.services.summarizer import generate_summary

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/documents", tags=["documents"])


@router.post("", response_model=DocumentResponse, status_code=201)
async def upload_document(
    file: UploadFile,
    db: AsyncSession = Depends(get_db),
    openai_client: AsyncOpenAI = Depends(get_openai_client),
) -> DocumentResponse:
    """Upload a PDF file and generate an AI summary."""
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are accepted.")

    content = await file.read()
    if len(content) > settings.max_file_size_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"File exceeds maximum size of {settings.max_file_size_mb}MB.",
        )

    file_id = str(uuid_pkg.uuid4())
    file_path = os.path.join(settings.upload_dir, f"{file_id}.pdf")
    with open(file_path, "wb") as f:
        f.write(content)

    doc = Document(
        id=file_id,
        filename=file.filename,
        file_size=len(content),
        status="processing",
    )
    db.add(doc)
    await db.commit()

    try:
        page_count = get_page_count(file_path)
        doc.page_count = page_count

        markdown_text = extract_text_as_markdown(file_path)
        images = extract_images(file_path)

        summary = await generate_summary(markdown_text, images, openai_client)

        doc.summary = summary
        doc.status = "completed"
    except Exception as e:
        logger.exception("Failed to process document %s", file_id)
        doc.status = "failed"
        doc.error_message = str(e)
    finally:
        try:
            os.remove(file_path)
        except OSError:
            pass

    await db.commit()

    if doc.status == "failed":
        raise HTTPException(
            status_code=500,
            detail="Document processing failed. Please try again or use a different file.",
        )

    return DocumentResponse.model_validate(doc)


@router.get("", response_model=list[DocumentResponse])
async def list_documents(
    db: AsyncSession = Depends(get_db),
) -> list[DocumentResponse]:
    """Return the last 5 processed documents."""
    stmt = (
        select(Document)
        .where(Document.status == "completed")
        .order_by(Document.created_at.desc())
        .limit(5)
    )
    result = await db.execute(stmt)
    docs = result.scalars().all()
    return [DocumentResponse.model_validate(d) for d in docs]


@router.get("/{document_id}", response_model=DocumentDetailResponse)
async def get_document(
    document_id: str = Path(..., pattern=r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$"),
    db: AsyncSession = Depends(get_db),
) -> DocumentDetailResponse:
    """Get a single document by ID."""
    doc = await db.get(Document, document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    return DocumentDetailResponse.model_validate(doc)
