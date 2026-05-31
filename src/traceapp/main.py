from fastapi import FastAPI

app = FastAPI(title="TRACE", version="0.1.0")

@app.get("/health")
def healthcheck():
    return {"status": "ok"}
