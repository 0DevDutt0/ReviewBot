from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from reviewbot.indexer.codebase_indexer import CodebaseIndexer
from reviewbot.persistence import repository

router = APIRouter(tags=["codebase"])


class IndexRequest(BaseModel):
    repo_path: str


@router.post("/codebase/index")
async def index_codebase(req: IndexRequest) -> dict:
    indexer = CodebaseIndexer()
    try:
        index = indexer.index(req.repo_path)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to index: {e}") from e

    return {
        "root_path": index.root_path,
        "files_indexed": len(index.files),
        "total_findings": index.total_findings,
        "circular_dependencies": len(index.circular_dependencies),
        "core_modules": index.core_modules[:10],
        "indexed_at": index.indexed_at,
    }


@router.get("/codebase/stats")
async def get_stats() -> dict:
    return await repository.get_stats()
