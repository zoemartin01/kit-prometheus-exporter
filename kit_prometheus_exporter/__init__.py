from typing import Annotated
import typer
from .api import app
import uvicorn

api = typer.Typer()


@api.command()
def start(
    bind: Annotated[str, typer.Option("--bind", "-b")] = "0.0.0.0",
    port: Annotated[int, typer.Option("--port", "-p")] = 8000,
    reload: Annotated[bool, typer.Option("--reload", "-r")] = False,
):
    uvicorn.run("kit_prometheus_exporter.api:app", host=bind, port=port, reload=reload)
