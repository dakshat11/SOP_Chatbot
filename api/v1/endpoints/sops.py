from typing import Annotated, List

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import JSONResponse

from schemas.pdf import PdfUploadBulkResponse
from services.sops_service import ingest_many

sops_router = APIRouter(prefix="/sops", tags=["sops"])


@sops_router.post(
    "/upload",
    response_model=PdfUploadBulkResponse,
    openapi_extra={
        "requestBody": {
            "content": {
                "multipart/form-data": {
                    "schema": {
                        "type": "object",
                        "properties": {
                            "files": {
                                "type": "array",
                                "items": {
                                    "type": "string",
                                    "format": "binary"
                                }
                            }
                        },
                        "required": ["files"]
                    }
                }
            }
        }
    }
)
async def upload_sops(files: list[UploadFile]):
    """Client uploads one or more SOP PDFs to the knowledge base."""
    file_data = []

    for file in files:
        if not file.filename.endswith(".pdf"):
            raise HTTPException(
                status_code=400,
                detail=f"{file.filename} is not a PDF. Only .pdf files are accepted."
            )
        file_bytes = await file.read()
        file_data.append((file_bytes, file.filename))

    return ingest_many(file_data)
