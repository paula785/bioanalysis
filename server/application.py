"""FastAPI composition root. Importing this module does not initialize models."""

import logging
import time
from contextlib import asynccontextmanager
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from server.config import ROOT, VERSION, LIMITS, ORIGINS
from server.errors import ApiError
from server.registry import ModelRegistry
from server.schemas import ErrorResponse
from server.routes import analysis, chat, metadata, external
from src.rag import GenomicsKnowledgeBase

log = logging.getLogger("genomelens")


def create_app(registry=None, initialize_models=True):
    registry = registry or ModelRegistry()

    @asynccontextmanager
    async def lifespan(app):
        if initialize_models:
            registry.initialize_baselines()
        yield
        registry.models.clear()

    app = FastAPI(
        title="GenomeLens research API",
        version=VERSION,
        lifespan=lifespan,
        docs_url="/api/docs",
        redoc_url="/api/redoc",
        responses={
            code: {"model": ErrorResponse} for code in (400, 404, 413, 422, 429, 500, 502, 503)
        },
    )
    app.state.registry = registry
    app.state.rag = GenomicsKnowledgeBase()
    app.add_middleware(
        CORSMiddleware,
        allow_origins=ORIGINS,
        allow_credentials=False,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type", "Accept"],
    )

    def error(request, code, message, status, fields=None):
        return JSONResponse(
            status_code=status,
            content={
                "code": code,
                "message": message,
                "detail": message,
                "fields": fields,
                "request_id": getattr(request.state, "request_id", str(uuid4())),
            },
        )

    @app.exception_handler(HTTPException)
    async def http_error(request: Request, exc):
        return error(
            request,
            getattr(exc, "code", "http_error"),
            str(exc.detail),
            exc.status_code,
            getattr(exc, "fields", None),
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc):
        fields = [
            {"field": ".".join(map(str, item["loc"])), "message": item["msg"]}
            for item in exc.errors()
        ]
        return error(
            request, "validation_error", "Review the highlighted input fields.", 422, fields
        )

    @app.exception_handler(ValueError)
    async def value_error(request: Request, exc):
        return error(request, "invalid_input", str(exc), 400)

    @app.middleware("http")
    async def request_boundary(request: Request, call_next):
        request.state.request_id = str(uuid4())
        started = time.perf_counter()
        if request.method == "POST":
            # Read bounded chunks, including chunked requests without Content-Length.
            body = bytearray()
            async for chunk in request.stream():
                if len(body) + len(chunk) > LIMITS["body_bytes"]:
                    response = error(request, "body_too_large", "Request exceeds 2 MiB.", 413)
                    break
                body.extend(chunk)
            else:
                request._body = bytes(body)
                response = None
        else:
            response = None
        if response is None:
            try:
                response = await call_next(request)
            except Exception as exc:
                log.error(
                    "request_failed error_type=%s request_id=%s",
                    type(exc).__name__,
                    request.state.request_id,
                )
                response = error(
                    request,
                    "internal_error",
                    "The analysis could not be completed. Retry or check local asset setup.",
                    500,
                )
        response.headers.update(
            {
                "X-Request-ID": request.state.request_id,
                "X-Content-Type-Options": "nosniff",
                "X-Frame-Options": "DENY",
                "Referrer-Policy": "no-referrer",
                "Permissions-Policy": "geolocation=(), microphone=(), camera=()",
            }
        )
        # Route template avoids logging supplied identifiers, sequences, or query text.
        route = request.scope.get("route")
        log.info(
            "operation=%s status=%s duration_ms=%.1f request_id=%s",
            getattr(route, "path", "unmatched"),
            response.status_code,
            1000 * (time.perf_counter() - started),
            request.state.request_id,
        )
        return response

    app.include_router(analysis.router)
    app.include_router(metadata.router)
    app.include_router(external.router)
    app.include_router(chat.router)
    build = ROOT / "frontend/dist"
    if (build / "assets").exists():
        app.mount("/assets", StaticFiles(directory=build / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def frontend(path: str):
        if path == "api" or path.startswith("api/") or path.startswith("assets/"):
            raise ApiError("not_found", "Route not found.", 404)
        if (build / "index.html").exists():
            return FileResponse(build / "index.html")
        return JSONResponse(
            status_code=503,
            content={
                "code": "frontend_not_built",
                "message": "Build the studio: cd frontend, npm ci, npm run build. API docs: /api/docs",
            },
        )

    return app
