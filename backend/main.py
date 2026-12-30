import sklearn
from fastapi import FastAPI

app = FastAPI()


@app.get("/api/health")
def health():
    return {"ok": True, "sklearn": sklearn.__version__}
