from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field, validator

OperationType = Literal["insert", "query", "delete"]


class VectorOperationRequest(BaseModel):
    operation: OperationType = Field(..., description="insert | query | delete")

    # Allow overriding defaults from env
    vector_bucket_name: Optional[str] = Field(
        None, description="Override default bucket (optional)"
    )
    index_name: Optional[str] = Field(
        None, description="Override default index (optional)"
    )

    # Common fields
    vector: Optional[List[float]] = Field(
        None, description="Embedding vector; required for insert and query"
    )

    # Insert
    id: Optional[str] = Field(
        None, description="Key for the vector (required for insert)"
    )
    metadata: Optional[Dict[str, Any]] = Field(
        default=None, description="Arbitrary metadata for the vector"
    )

    # Query core
    top_k: int = Field(10, description="Top K neighbors for query")
    filter: Optional[Dict[str, Any]] = Field(
        None,
        description=(
            "Raw metadata filter expression for S3 Vectors. "
            "If provided, it is AND-ed with any helper metadata filters."
        ),
    )
    return_metadata: bool = True
    return_distance: bool = True

    # Query helper fields mapped to metadata filters.
    # These become metadata constraints AND-ed into the final filter.
    wbmType: Optional[str] = Field(
        None,
        description="Filter by metadata.wbmType (e.g. 'image', 'video', 'template').",
    )
    orientation: Optional[str] = Field(
        None,
        description="Filter by metadata.orientation (e.g. 'landscape', 'portrait', 'square').",
    )
    istransparent: Optional[bool] = Field(
        None,
        description="Filter by metadata.istransparent (true/false).",
    )
    liveyear: Optional[int] = Field(
        None,
        description="Filter by metadata.liveyear (e.g. 2024).",
    )

    # Delete
    delete_ids: Optional[List[str]] = Field(
        None,
        description="Vector keys to delete. If not set, uses `id` for single delete.",
    )

    @validator("top_k")
    def validate_top_k(cls, v, values):
        if values.get("operation") == "query" and v < 1:
            raise ValueError("top_k must be >= 1 for query")
        return v

    @validator("id", always=True)
    def validate_insert_id(cls, v, values):
        if values.get("operation") == "insert" and not v:
            raise ValueError("`id` is required for insert")
        return v

    @validator("vector", always=True)
    def validate_vector_for_ops(cls, v, values):
        op = values.get("operation")
        if op in ("insert", "query") and v is None:
            raise ValueError("`vector` is required for insert and query")
        return v

    @validator("delete_ids", always=True)
    def validate_delete_ids(cls, v, values):
        if values.get("operation") == "delete":
            if (not v or len(v) == 0) and not values.get("id"):
                raise ValueError("For delete, provide `delete_ids` or `id`.")
        return v


class QueryMatch(BaseModel):
    key: str
    distance: Optional[float] = None
    metadata: Optional[Dict[str, Any]] = None


class VectorOperationResponse(BaseModel):
    operation: OperationType
    success: bool
    message: str
    results: Optional[List[QueryMatch]] = None


class CreateBucketRequest(BaseModel):
    bucket_name: str = Field(..., description="Vector bucket name")
    kms_key_arn: Optional[str] = Field(
        None,
        description="Optional KMS key ARN. If omitted, SSE-S3 is used.",
    )


class CreateIndexRequest(BaseModel):
    bucket_name: str = Field(..., description="Existing vector bucket name")
    index_name: str = Field(..., description="New index name (unique within bucket)")
    dimension: int = Field(..., description="Embedding dimension")
    distance_metric: str = Field(
        "cosine",
        description="cosine or euclidean",
    )
    non_filterable_metadata_keys: Optional[List[str]] = Field(
        None,
        description="Metadata keys that must NOT be filterable",
    )


class AdminSimpleResponse(BaseModel):
    success: bool
    message: str
