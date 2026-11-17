"""Compatibility entry point for uvicorn server.main:app."""

from server.application import create_app

app = create_app()
