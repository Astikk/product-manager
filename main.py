from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from routers import products, webhooks
from database import engine, Base

Base.metadata.create_all(bind=engine)

app = FastAPI()
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

app.include_router(products.router, prefix="/api/products", tags=["products"])
app.include_router(webhooks.router, prefix="/api/webhooks", tags=["webhooks"])

@app.get("/")
def read_root(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.get("/upload")
def upload_page(request: Request):
    return templates.TemplateResponse("upload.html", {"request": request})

@app.get("/products")
def products_page(request: Request):
    return templates.TemplateResponse("products.html", {"request": request})

@app.get("/webhooks")
def webhooks_page(request: Request):
    return templates.TemplateResponse("webhooks.html", {"request": request})
