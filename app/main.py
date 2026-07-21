from fastapi import FastAPI

from routes import upload_router

app = FastAPI()


@app.get("/")
async def root():
    return {"detail": "Hello World"}


@app.get("/healthcheck")
async def healthcheck():
    return {"detail": "we good baby!"}


app.include_router(upload_router)