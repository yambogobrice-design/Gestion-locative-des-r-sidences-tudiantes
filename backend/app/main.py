"""Application FastAPI : middlewares, gestionnaires d'erreurs unifiés, routers."""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.v1.router import api_router
from app.core.config import settings
from app.exceptions import BusinessError


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.APP_NAME,
        version="1.0.0",
        openapi_url="/openapi.json",
        docs_url="/docs",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(BusinessError)
    async def gestionnaire_erreur_metier(request: Request, exc: BusinessError):
        return JSONResponse(
            status_code=exc.status_code,
            content={"code": exc.code, "message": exc.message, "champs": exc.champs},
        )

    @app.exception_handler(RequestValidationError)
    async def gestionnaire_validation(request: Request, exc: RequestValidationError):
        # Même format d'erreur que le reste du contrat (L2 §4.1).
        champs: dict[str, str] = {}
        for err in exc.errors():
            loc = [str(x) for x in err.get("loc", []) if x not in ("body",)]
            champ = ".".join(loc) if loc else "corps"
            champs[champ] = err.get("msg", "Champ invalide")
        return JSONResponse(
            status_code=422,
            content={
                "code": "VALIDATION",
                "message": "Champs invalides.",
                "champs": champs,
            },
        )

    @app.exception_handler(StarletteHTTPException)
    async def gestionnaire_http(request: Request, exc: StarletteHTTPException):
        if isinstance(exc.detail, dict) and "code" in exc.detail:
            return JSONResponse(status_code=exc.status_code, content=exc.detail)
        return JSONResponse(
            status_code=exc.status_code,
            content={"code": "ERREUR", "message": str(exc.detail), "champs": None},
        )

    settings.DOCUMENTS_DIR.mkdir(parents=True, exist_ok=True)
    app.include_router(api_router, prefix=settings.API_V1_PREFIX)
    return app


app = create_app()
