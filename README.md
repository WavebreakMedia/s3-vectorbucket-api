# S3 Vector Bucket Service

FastAPI microservice in front of Amazon S3 Vectors.

## Features

- Single `/api/vectors` endpoint
  - `operation=insert` → upsert vector
  - `operation=query` → knn search
  - `operation=delete` → delete one or many
- Admin endpoints
  - `/api/admin/vector-bucket` → create vector bucket
  - `/api/admin/vector-index` → create vector index in a bucket
- Supports multiple indexes per bucket (logical vector stores).

## Env vars

- `AWS_REGION` (required)
- `VECTOR_BUCKET_NAME` (default for data ops)
- `VECTOR_INDEX_NAME` (default for data ops)
- `ENFORCE_DIMENSION` (optional, default: true)
- `INDEX_DIMENSION` (optional, int; used if `ENFORCE_DIMENSION` is true)
- `ADMIN_TOKEN` (optional; if set, required as `X-Admin-Token` header for admin endpoints)

AWS credentials are picked up from the standard SDK chain (env vars, IAM role, etc).

## Run

```bash
pip install -r requirements.txt
uvicorn main:app --reload
```

## Notes

- One vector bucket can contain many indexes.
- Each index is effectively its own vector store (its own dimension, metric, and metadata config).
- All /api/vectors requests target a specific index: either the default from env or `index_name` in the body.
