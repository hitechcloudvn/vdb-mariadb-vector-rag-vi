"""Command line: ``vdb-rag init|ingest|search|ask|models|serve``."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from vdb_rag.app import services
from vdb_rag.gateway import ConfigError, GatewayError, GatewaySettings, HiTechCloudGateway
from vdb_rag.ingest import ingest, iter_documents
from vdb_rag.store import UnsupportedServerError


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="vdb-rag", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    init = sub.add_parser("init", help="create the vector table")
    init.add_argument("--m", type=int, default=8, help="VECTOR INDEX M (graph degree)")
    ing = sub.add_parser("ingest", help="ingest .md/.txt/.pdf files or directories")
    ing.add_argument("paths", nargs="+", type=Path)
    ing.add_argument("--max-chars", type=int, default=800)
    srch = sub.add_parser("search", help="hybrid search")
    srch.add_argument("query")
    srch.add_argument("-k", type=int, default=5)
    ask = sub.add_parser("ask", help="answer with citations")
    ask.add_argument("question")
    ask.add_argument("-k", type=int, default=4)
    sub.add_parser("models", help="list models of the HiTechCloud AI gateway")
    serve = sub.add_parser("serve", help="run the FastAPI demo")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8000)
    return parser


def _run(args: argparse.Namespace) -> None:
    if args.command == "models":
        for model in HiTechCloudGateway(GatewaySettings.from_env()).models():
            print(model)
        return
    if args.command == "serve":
        import uvicorn

        uvicorn.run("vdb_rag.api:app", host=args.host, port=args.port)
        return
    with services() as svc:
        if args.command == "init":
            svc.store.create_schema(m=args.m)
            print(f"table {svc.store.table} ready (VECTOR({svc.store.dimensions}))")
        elif args.command == "ingest":
            svc.store.create_schema()
            stored = ingest(svc.store, svc.embedder, iter_documents(args.paths), args.max_chars)
            print(f"stored {stored} chunks")
        elif args.command == "search":
            for hit in svc.searcher.search(args.query, k=args.k):
                print(f"{hit.score:.4f}  {hit.doc_id}#{hit.chunk_no}  {hit.content[:120]}")
        elif args.command == "ask":
            answer = svc.answerer.ask(args.question, k=args.k)
            print(answer.text)
            for c in answer.citations:
                print(f"  [{c.number}] {c.title} ({c.doc_id}#{c.chunk_no})")


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        _run(args)
    except (ConfigError, GatewayError, UnsupportedServerError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
