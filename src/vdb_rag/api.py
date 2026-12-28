"""FastAPI demo: ingest text, hybrid search and grounded answers with citations.

Run: ``uvicorn vdb_rag.api:app`` (settings from environment variables).
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query
from pydantic import BaseModel, Field

from vdb_rag.app import Services, services
from vdb_rag.ingest import Document, ingest
from vdb_rag.text import normalize

app = FastAPI(title="vDB MariaDB Vector RAG (Vietnamese)", version="0.1.1")


def get_services() -> Iterator[Services]:
    with services() as svc:
        yield svc


ServicesDep = Annotated[Services, Depends(get_services)]


class DocumentIn(BaseModel):
    doc_id: str = Field(min_length=1, max_length=255)
    title: str = Field(min_length=1, max_length=500)
    text: str = Field(min_length=1)


class HitOut(BaseModel):
    doc_id: str
    chunk_no: int
    title: str
    content: str
    score: float


class AskIn(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    k: int = Field(default=4, ge=1, le=20)


class CitationOut(BaseModel):
    number: int
    doc_id: str
    chunk_no: int
    title: str


class AnswerOut(BaseModel):
    answer: str
    citations: list[CitationOut]


@app.get("/healthz")
def healthz(svc: ServicesDep) -> dict[str, str | int]:
    return {"status": "ok", "server": svc.store.check_server(), "chunks": svc.store.count()}


@app.post("/documents", status_code=201)
def add_document(doc: DocumentIn, svc: ServicesDep) -> dict[str, int]:
    svc.store.create_schema()
    stored = ingest(svc.store, svc.embedder, [Document(doc.doc_id, doc.title, normalize(doc.text))])
    return {"chunks": stored}


@app.get("/search")
def search(
    svc: ServicesDep,
    q: Annotated[str, Query(min_length=1, max_length=500)],
    k: Annotated[int, Query(ge=1, le=50)] = 5,
) -> list[HitOut]:
    return [
        HitOut(
            doc_id=h.doc_id, chunk_no=h.chunk_no, title=h.title, content=h.content, score=h.score
        )
        for h in svc.searcher.search(q, k=k)
    ]


@app.post("/ask")
def ask(body: AskIn, svc: ServicesDep) -> AnswerOut:
    answer = svc.answerer.ask(body.question, k=body.k)
    if not answer.citations and not answer.text:
        raise HTTPException(status_code=404, detail="no answer")
    return AnswerOut(
        answer=answer.text,
        citations=[CitationOut(**c.__dict__) for c in answer.citations],
    )
