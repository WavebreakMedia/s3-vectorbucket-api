from typing import Any, Dict, List

import numpy as np
from fastapi import HTTPException
from botocore.exceptions import ClientError

from .config import settings
from .s3vectors_client import get_s3vectors_client
from .schemas import (
    VectorOperationRequest,
    VectorOperationResponse,
    QueryMatch,
    CreateBucketRequest,
    CreateIndexRequest,
    AdminSimpleResponse,
)


def _resolve_bucket_and_index(req: VectorOperationRequest):
    bucket = req.vector_bucket_name or settings.vector_bucket_name
    index = req.index_name or settings.index_name
    if not bucket or not index:
        raise HTTPException(
            status_code=500,
            detail="Vector bucket/index not configured; provide in env or request.",
        )
    return bucket, index


def _to_float32_list(vector: List[float]) -> List[float]:
    arr = np.array(vector, dtype=np.float32)
    return arr.tolist()


def handle_insert(req: VectorOperationRequest) -> VectorOperationResponse:
    client = get_s3vectors_client()
    bucket, index = _resolve_bucket_and_index(req)

    vector_32 = _to_float32_list(req.vector)

    if settings.enforce_dimension and settings.index_dimension:
        if len(vector_32) != settings.index_dimension:
            raise HTTPException(
                status_code=400,
                detail=(
                    f"Vector dimension {len(vector_32)} != index_dimension "
                    f"{settings.index_dimension}"
                ),
            )

    body: Dict[str, Any] = {
        "vectorBucketName": bucket,
        "indexName": index,
        "vectors": [
            {
                "key": req.id,
                "data": {"float32": vector_32},
                "metadata": req.metadata or {},
            }
        ],
    }

    try:
        client.put_vectors(**body)
    except ClientError as e:
        raise HTTPException(status_code=400, detail=f"PutVectors failed: {e}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"PutVectors failed: {e}")

    return VectorOperationResponse(
        operation="insert",
        success=True,
        message=f"Inserted/updated vector with id={req.id} into {bucket}/{index}",
    )


def _build_query_filter(req: VectorOperationRequest) -> Dict[str, Any] | None:
    """Build final metadata filter for S3 Vectors from:
    - raw req.filter (if provided)
    - helper fields: wbmType, orientation, istransparent, liveyear

    All helper conditions are AND-ed with each other and with req.filter.
    """
    conditions: List[Dict[str, Any]] = []

    # Raw filter (already S3 Vectors syntax)
    if req.filter is not None:
        conditions.append(req.filter)

    # Helper fields -> equality conditions on metadata
    if req.wbmType is not None:
        conditions.append({"wbmType": {"$eq": req.wbmType}})

    if req.orientation is not None:
        conditions.append({"orientation": {"$eq": req.orientation}})

    if req.istransparent is not None:
        conditions.append({"istransparent": {"$eq": req.istransparent}})

    if req.liveyear is not None:
        conditions.append({"liveyear": {"$eq": req.liveyear}})

    if not conditions:
        return None
    if len(conditions) == 1:
        return conditions[0]
    return {"$and": conditions}


def handle_query(req: VectorOperationRequest) -> VectorOperationResponse:
    client = get_s3vectors_client()
    bucket, index = _resolve_bucket_and_index(req)

    vector_32 = _to_float32_list(req.vector)

    query_args: Dict[str, Any] = {
        "vectorBucketName": bucket,
        "indexName": index,
        "topK": req.top_k,
        "queryVector": {"float32": vector_32},
        "returnMetadata": req.return_metadata,
        "returnDistance": req.return_distance,
    }

    # Apply combined metadata filter if present
    final_filter = _build_query_filter(req)
    if final_filter is not None:
        query_args["filter"] = final_filter

    try:
        resp = client.query_vectors(**query_args)
    except ClientError as e:
        raise HTTPException(status_code=400, detail=f"QueryVectors failed: {e}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"QueryVectors failed: {e}")

    matches_raw = resp.get("vectors", [])
    matches = [
        QueryMatch(
            key=m.get("key"),
            distance=m.get("distance"),
            metadata=m.get("metadata"),
        )
        for m in matches_raw
    ]

    return VectorOperationResponse(
        operation="query",
        success=True,
        message=f"Found {len(matches)} matches from {bucket}/{index}",
        results=matches,
    )


def handle_delete(req: VectorOperationRequest) -> VectorOperationResponse:
    client = get_s3vectors_client()
    bucket, index = _resolve_bucket_and_index(req)

    if req.delete_ids and len(req.delete_ids) > 0:
        keys = req.delete_ids
    elif req.id:
        keys = [req.id]
    else:
        raise HTTPException(
            status_code=400,
            detail="For delete, provide `delete_ids` array or `id`.",
        )

    body = {
        "vectorBucketName": bucket,
        "indexName": index,
        "keys": keys,
    }

    try:
        client.delete_vectors(**body)
    except ClientError as e:
        raise HTTPException(status_code=400, detail=f"DeleteVectors failed: {e}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"DeleteVectors failed: {e}")

    return VectorOperationResponse(
        operation="delete",
        success=True,
        message=f"Deleted {len(keys)} vector(s) from {bucket}/{index}",
    )


def handle_operation(req: VectorOperationRequest) -> VectorOperationResponse:
    if req.operation == "insert":
        return handle_insert(req)
    if req.operation == "query":
        return handle_query(req)
    if req.operation == "delete":
        return handle_delete(req)
    raise HTTPException(status_code=400, detail="Unsupported operation")


def create_vector_bucket(req: CreateBucketRequest) -> AdminSimpleResponse:
    client = get_s3vectors_client()

    params: Dict[str, Any] = {"vectorBucketName": req.bucket_name}

    if req.kms_key_arn:
        params["encryptionConfiguration"] = {
            "sseType": "aws:kms",
            "kmsKeyArn": req.kms_key_arn,
        }

    try:
        client.create_vector_bucket(**params)
        return AdminSimpleResponse(
            success=True,
            message=f"Created vector bucket '{req.bucket_name}'.",
        )
    except client.exceptions.ConflictException:
        return AdminSimpleResponse(
            success=True,
            message=f"Vector bucket '{req.bucket_name}' already exists.",
        )
    except ClientError as e:
        raise HTTPException(
            status_code=400,
            detail=f"Failed to create vector bucket: {e}",
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to create vector bucket: {e}",
        )


def create_vector_index(req: CreateIndexRequest) -> AdminSimpleResponse:
    client = get_s3vectors_client()

    metric = req.distance_metric.lower()
    if metric not in ("cosine", "euclidean"):
        raise HTTPException(
            status_code=400,
            detail="distance_metric must be 'cosine' or 'euclidean'",
        )

    params: Dict[str, Any] = {
        "vectorBucketName": req.bucket_name,
        "indexName": req.index_name,
        "dataType": "float32",
        "dimension": req.dimension,
        "distanceMetric": metric,
    }

    if req.non_filterable_metadata_keys:
        params["metadataConfiguration"] = {
            "nonFilterableMetadataKeys": req.non_filterable_metadata_keys
        }

    try:
        client.create_index(**params)
        return AdminSimpleResponse(
            success=True,
            message=(
                f"Created index '{req.index_name}' in bucket '{req.bucket_name}' "
                f"(dim={req.dimension}, metric={metric})."
            ),
        )
    except client.exceptions.ConflictException:
        return AdminSimpleResponse(
            success=True,
            message=(
                f"Index '{req.index_name}' already exists in bucket "
                f"'{req.bucket_name}'."
            ),
        )
    except client.exceptions.ResourceNotFoundException:
        raise HTTPException(
            status_code=404,
            detail=f"Vector bucket '{req.bucket_name}' not found.",
        )
    except ClientError as e:
        raise HTTPException(
            status_code=400,
            detail=f"Failed to create index: {e}",
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to create index: {e}",
        )
