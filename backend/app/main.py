"""
FastAPI app entrypoint.

Creates the app, sets up CORS so the React dev server (localhost:5173)
is allowed to call this API, and registers routers. More routers
(leads, suppliers, products, assistant, analytics) get added in later
phases - this file stays a thin wiring point, real logic lives in
app/api/*.py and app/services/*.py.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import analytics, assistant, guidelines, health, leads, products, suppliers
from app.core.config import settings

app = FastAPI(
    title="SalesPilot AI",
    description="AI-powered Sales Intelligence & Lead Analysis API",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(leads.router)
app.include_router(suppliers.router)
app.include_router(products.router)
app.include_router(analytics.router)
app.include_router(guidelines.router)
app.include_router(assistant.router)


@app.get("/")
def root() -> dict:
    return {"message": "SalesPilot AI API. See /docs for the interactive API explorer."}
