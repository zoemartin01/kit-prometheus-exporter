from fastapi import FastAPI
from prometheus_client import make_asgi_app
from .metrics import registry

app = FastAPI()

app.mount("/metrics", make_asgi_app(registry=registry))
