from fastapi import APIRouter

from api.v1.endpoints.chat import chat_router
from api.v1.endpoints.sops import sops_router

api_router = APIRouter()

api_router.include_router(chat_router)
api_router.include_router(sops_router)
