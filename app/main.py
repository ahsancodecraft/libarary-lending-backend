from fastapi import FastAPI, status

from app.api.v1 import api_router

app = FastAPI(
    title="Library & Book-Lending System API",
    version="0.1.0",
)

app.include_router(api_router)


@app.get("/health", status_code=status.HTTP_200_OK, tags=["Health"])
def health_check() -> dict[str, str]:
    return {"status": "ok"}