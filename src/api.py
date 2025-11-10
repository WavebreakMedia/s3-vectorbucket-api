import os
from fastapi import APIRouter, Header, HTTPException

from .schemas import (
    VectorOperationRequest,
    VectorOperationResponse,
    CreateBucketRequest,
    CreateIndexRequest,
    AdminSimpleResponse,
)
from . import service

router = APIRouter()


def _require_admin(x_admin_token: str | None):
    expected = os.getenv("ADMIN_TOKEN")
    if expected:
        if x_admin_token != expected:
            raise HTTPException(status_code=403, detail="Forbidden")


@router.post("/vectors", response_model=VectorOperationResponse)
def vectors_router(payload: VectorOperationRequest):
    """Single endpoint:
    - operation=insert -> PutVectors
    - operation=query  -> QueryVectors
    - operation=delete -> DeleteVectors
    """
    return service.handle_operation(payload)


@router.post(
    "/admin/vector-bucket",
    response_model=AdminSimpleResponse,
    tags=["admin"],
)
def create_vector_bucket_endpoint(
    payload: CreateBucketRequest,
    x_admin_token: str | None = Header(default=None),
):
    _require_admin(x_admin_token)
    return service.create_vector_bucket(payload)


@router.post(
    "/admin/vector-index",
    response_model=AdminSimpleResponse,
    tags=["admin"],
)
def create_vector_index_endpoint(
    payload: CreateIndexRequest,
    x_admin_token: str | None = Header(default=None),
):
    _require_admin(x_admin_token)
    return service.create_vector_index(payload)
