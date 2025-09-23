from fastapi import FastAPI, status
from src.books.routes import book_router
from contextlib import asynccontextmanager
from src.db.main import init_db
from src.auth.routes import auth_router
from src.reviews.routes import review_router
from src.tags.routes import tag_router
from .errors import register_all_errors
from .middleware import register_middleware


# lifespan event: runs before startup and after shutdown
@asynccontextmanager
async def life_span(app: FastAPI):
    print(f"server is starting ....")
    from src.db.models import Book

    await init_db()
    yield
    print(f"server has been stopped")


version = "v1"
# create FastAPI app instance with metadata and lifespan handler
app = FastAPI(
    title="Bookly",
    description="A REST API for a book review web service",
    version=version,
    docs_url=f"/api/{version}/docs",
    redoc_url=f"/api/{version}/redoc",
    contact={
        "name": "Popoola Marvellous Ibukunoluwa",
        "url": "https://github.com/Marvy-ctrl",
        "email": "popoolamarvellous51@gmail.com",
    },
    openapi_url=f"/api/{version}/openapi.json",
)

register_all_errors(app)
register_middleware(app)


# attach book routes under /api/v1/books
app.include_router(book_router, prefix=f"/api/{version}/books", tags=["books"])
app.include_router(auth_router, prefix=f"/api/{version}/auth", tags=["auth"])
app.include_router(review_router, prefix=f"/api/{version}/reviews", tags=["reviews"])
app.include_router(tag_router, prefix=f"/api/{version}/tags", tags=["tags"])
