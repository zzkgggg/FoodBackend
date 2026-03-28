from fastapi import FastAPI
from .core.config import settings

# HTTP is disabled. This FastAPI app is a placeholder; gRPC is the only public interface.

def create_app() -> FastAPI:
    app = FastAPI(title=settings.app_name, debug=settings.debug)
    # No HTTP routes registered.
    return app


app = create_app()
