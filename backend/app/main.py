from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from . import models  # noqa: F401  (registers all tables)
from .core.config import settings
from .modules.admin.router import router as admin_router
from .modules.auth.router import router as auth_router
from .modules.bookings.router import router as bookings_router
from .modules.fleet.router import router as fleet_router
from .modules.geo.router import router as geo_router

app = FastAPI(title="LS Port API", redoc_url=None,
              docs_url=None if settings.is_production else "/api/docs",
              openapi_url=None if settings.is_production else "/api/openapi.json")
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins.split(","), allow_methods=["*"], allow_headers=["*"])


@app.exception_handler(RequestValidationError)
async def invalid(_request: Request, error: RequestValidationError):
    """One message per field, so the form can show each under its own box. The input is not echoed back."""
    fields = {}
    for item in error.errors():
        name = str(item["loc"][-1])
        fields.setdefault(name, item["msg"].removeprefix("Value error, "))
    return JSONResponse({"detail": "Please check the marked fields", "fields": fields}, status_code=422)


@app.get("/api/health")
def health():
    return {"ok": True}


for router in (auth_router, fleet_router, geo_router, bookings_router, admin_router):
    app.include_router(router, prefix="/api")
