from fastapi import FastAPI, status
from fastapi.requests import Request
import time
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
import logging

# uvicorn.access logs the requests method
logger = logging.getLogger("uvicorn.access")
# disable the log requests
logger.disabled = True


def register_middleware(app: FastAPI):

    # middleware decorator
    @app.middleware("http")
    async def custom_loginng(request: Request, call_next):
        # time before request is been processed
        start_time = time.time()
        print("before", start_time)
        # forwards request to the next step
        response = await call_next(request)
        # time after returning response
        processing_time = time.time() - start_time
        message = f"{request.client.host} {request.client.port} {request.method} - {request.url.path} - {response.status_code} completed after {processing_time}s"
        print(message)
        return response

    # Register a custom middleware for authentication
    # @app.middleware("http")
    # async def authorization(request: Request, call_next):
    #     # Check if the request has an authorization header
    #     if not "authorization" in request.headers:
    #         return JSONResponse(
    #             content={
    #                 "message": "Not Authenticated",
    #                 "resolution": "Please provide the right credentials to proceed",
    #             },
    #             status_code=status.HTTP_401_UNAUTHORIZED,
    #         )
    #     # If the header exists, continue processing the request
    #     response = await call_next(request)
    #     return response

    # Enable CORS (Cross-Origin Resource Sharing) for your API
    # "*" means to allow from all domains
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
        allow_credentials=True,  # Allow cookies, Authorization headers, etc. to be sent
    )
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=[
            "localhost",
            "127.0.0.1",
            "bookly-api-jibw.onrender.com/",
        ],
    )
