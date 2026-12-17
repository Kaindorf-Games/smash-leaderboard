"""Serve the generated Nuxt app (single-page mode) from the same process as the API."""

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse

IMMUTABLE = {"Cache-Control": "public, max-age=31536000, immutable"}
NO_CACHE = {"Cache-Control": "no-cache"}


def mount_frontend(app: FastAPI, directory: str) -> None:
    root = Path(directory).resolve()
    shell = root / "200.html" if (root / "200.html").is_file() else root / "index.html"
    if not shell.is_file():
        raise RuntimeError(f"FRONTEND_DIR {root} contains no index.html")

    # Registered last, so every API route wins.
    @app.api_route("/{path:path}", methods=["GET", "HEAD"], include_in_schema=False)
    def frontend(path: str) -> FileResponse:
        if path == "api" or path.startswith("api/"):
            raise HTTPException(404)
        file = (root / path).resolve()
        if path and file.is_relative_to(root) and file.is_file():
            # Hashed build assets never change; everything else is revalidated.
            return FileResponse(file, headers=IMMUTABLE if path.startswith("_nuxt/") else NO_CACHE)
        if path.startswith("_nuxt/"):
            raise HTTPException(404)
        # Client-side route such as /tournament/3: the app shell routes it.
        return FileResponse(shell, headers=NO_CACHE)
