from pydantic import BaseModel
from typing import List


class PdfUploadResponse(BaseModel):
    sop_id: str
    filename: str
    documents: int  # number of pdf pages loaded
    chunks: int  # number of chunks after splitting
    message: str


# New — wraps results for bulk upload
class PdfUploadBulkResponse(BaseModel):
    total: int
    successful: int
    failed: int
    results: List[PdfUploadResponse]  # successful ones
    errors: List[dict]  # failed ones with reason
