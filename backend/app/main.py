from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from .config import settings
from .database import init_db
from .routers import auth_router, conversations_router, bots_router, vendor_router, vendor_mgmt_router, vendor_data_router, dm_router

app = FastAPI(
    title="WhatsApp-Style AI Bot API",
    description="A full-stack WhatsApp clone with AI-powered bots",
    version="1.0.0"
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        settings.frontend_url,
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"],
)

# Include routers
app.include_router(auth_router)
app.include_router(conversations_router)
app.include_router(bots_router)
app.include_router(vendor_router)
app.include_router(vendor_mgmt_router)
app.include_router(vendor_data_router)
app.include_router(dm_router)


@app.on_event("startup")
async def startup_event():
    """Initialize database and AI services on startup"""
    init_db()

    # Auto-migrate seed data into intent learning tables (idempotent)
    try:
        from .ai.intent_learning.migrate_seed_data import migrate
        migrate()
    except Exception as e:
        print(f"  ⚠ Seed migration skipped: {e}")

    # Initialize OpenAI and print status banner
    from .ai.openai_service import initialize_and_check, print_startup_banner
    status = initialize_and_check()
    print_startup_banner(status)


@app.exception_handler(ValidationError)
async def validation_exception_handler(request: Request, exc: ValidationError):
    """Handle Pydantic validation errors"""
    errors = []
    for error in exc.errors():
        field = ".".join(str(loc) for loc in error["loc"])
        errors.append({
            "field": field,
            "message": error["msg"]
        })
    
    return JSONResponse(
        status_code=422,
        content={"detail": errors}
    )


@app.get("/")
def root():
    """Root endpoint"""
    return {
        "message": "WhatsApp-Style AI Bot API",
        "version": "1.0.0",
        "docs": "/docs"
    }


@app.get("/health")
def health_check():
    """Health check endpoint"""
    return {"status": "healthy"}
