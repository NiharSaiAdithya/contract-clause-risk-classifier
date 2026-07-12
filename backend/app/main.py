from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api.documents import router as documents_router

app = FastAPI(title="Contract Clause Risk Classifier")
app.add_middleware(
    CORSMiddleware,
    # localhost:<port> for normal local dev, plus *.trycloudflare.com for the on-demand Cloudflare
    # quick-tunnel demo setup (random subdomain each run -- see README) -- both origins never carry
    # credentials, so a broadened regex here doesn't expose anything a wildcard wouldn't.
    allow_origin_regex=r"http://localhost:\d+|https://[a-z0-9-]+\.trycloudflare\.com",
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(documents_router)


@app.get("/health")
def health():
    return {"status": "ok"}
