from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import Base, SessionLocal, engine
from app.routers import analytics, anomalies, assets, auth, imports, maintenance, operations
from app.seed import ensure_users, seed_simulated_plant

settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        ensure_users(db)
        if settings.auto_seed_simulated:
            seed_simulated_plant(db, days=21, force=False)
    finally:
        db.close()
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "PlantPulse — Open-source shop-floor operations intelligence & closed-loop maintenance API "
        "for brownfield discrete manufacturing MSMEs. Demo data is explicitly labeled `is_simulated = true`."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(assets.router)
app.include_router(operations.router)
app.include_router(analytics.router)
app.include_router(anomalies.router)
app.include_router(maintenance.router)
app.include_router(imports.router)


@app.get("/api/health", tags=["Health"])
def health_check() -> dict[str, str]:
    db_dialect = engine.dialect.name
    return {
        "status": "ok",
        "service": settings.app_name,
        "version": settings.app_version,
        "database_dialect": db_dialect,
        "telemetry_notice": "Demo seed data is SIMULATED and explicitly labeled.",
    }
