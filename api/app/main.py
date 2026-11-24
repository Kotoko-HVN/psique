from fastapi import FastAPI

app = FastAPI(title="Psique")


@app.get("/api/saude")
def saude():
    return {"ok": True}
