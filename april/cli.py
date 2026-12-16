"""Local April engineering console."""

import asyncio
import json
import os
import platform
import shutil
import sqlite3
import subprocess
import sys
import tomllib
from dataclasses import asdict, replace
from importlib.util import find_spec
from pathlib import Path

import httpx
import typer
from rich.console import Console
from rich.table import Table

from .config import load_config
from .errors import BackendError

app = typer.Typer(
    no_args_is_help=True,
    pretty_exceptions_enable=False,
    help="April • local voice and evidence console",
)
index = typer.Typer()
tools = typer.Typer()
models = typer.Typer()
benchmark = typer.Typer()
for name, group in [
    ("index", index),
    ("models", models),
    ("tools", tools),
    ("benchmark", benchmark),
]:
    app.add_typer(group, name=name)


@app.callback()
def options(
    ctx: typer.Context,
    as_json: bool = typer.Option(False, "--json"),
    plain: bool = False,
    no_color: bool = typer.Option(False, "--no-color"),
    verbose: bool = False,
    non_interactive: bool = False,
    experiment: Path | None = None,
    backend: str | None = None,
    model: str | None = None,
    encoder: str | None = None,
    device: str | None = None,
    top_k: int | None = None,
    threshold: float | None = None,
    output: Path = Path("experiments/runs"),
    seed: int = 42,
):
    """Set global options before the subcommand. Private configuration stays local."""
    settings = tomllib.loads(experiment.read_text()) if experiment else {}
    if set(settings) - {
        "rag_size",
        "rag_overlap",
        "rag_candidates",
        "rag_rrf",
        "rag_encoder",
        "rag_reranker",
        "rag_batch",
        "rag_dimension",
        "rag_mode",
        "rag_top_k",
        "rag_threshold",
        "rag_device",
        "model",
    }:
        raise typer.BadParameter("Unknown experiment setting")
    for k, v in {
        "rag_mode": backend,
        "model": model,
        "rag_encoder": encoder,
        "rag_device": device,
        "rag_top_k": top_k,
        "rag_threshold": threshold,
    }.items():
        if v is not None:
            settings[k] = v
    ctx.obj = {
        "config": replace(load_config(), **settings),
        "console": Console(no_color=no_color or plain, highlight=False),
        "json": as_json,
        "plain": plain,
        "verbose": verbose,
        "non_interactive": non_interactive,
        "output": output,
        "seed": seed,
    }


def display(ctx, data):
    if ctx.obj["json"]:
        typer.echo(json.dumps(data, default=str))
        return
    if ctx.obj["plain"]:
        typer.echo(json.dumps(data, default=str, indent=2))
        return
    from rich.text import Text

    table = Table(
        title="APRIL  /  " + ctx.command_path.upper(),
        border_style="green",
        header_style="bold bright_green",
    )
    table.add_column("Field", style="green")
    table.add_column("Result", overflow="fold")
    for key, v in data.items():
        table.add_row(
            Text(str(key)),
            Text(
                v
                if isinstance(v, str)
                else json.dumps(v, default=str, ensure_ascii=False)
            ),
        )
    ctx.obj["console"].print(table)


def local(ctx):
    c = ctx.obj["config"]
    return replace(c, rag_mode="fts") if c.rag_mode == "legacy" else c


def tags(c):
    try:
        with httpx.Client(trust_env=False, timeout=2) as client:
            response = client.get(c.ollama_url + "/api/tags")
            response.raise_for_status()
            return [m["name"] for m in response.json()["models"]]
    except (httpx.HTTPError, ValueError, KeyError):
        return None


def hardware():
    import torch

    return {
        "cpu": platform.machine(),
        "logical_cpus": os.cpu_count(),
        "torch": torch.__version__,
        "hip": torch.version.hip,
        "rocm_available": bool(torch.version.hip and torch.cuda.is_available()),
        "gpu": torch.cuda.get_device_name() if torch.cuda.is_available() else None,
    }


def status(c):
    from .rag import Search

    s = Search(c)
    try:
        return {
            "passages": len(s.rows),
            "documents": s.db.execute(
                "select count(distinct doc) from passages"
            ).fetchone()[0],
            "mode": c.rag_mode,
        }
    finally:
        s.close()


@app.command()
def doctor(ctx: typer.Context):
    c = local(ctx)
    info = {
        "python": platform.python_version(),
        "sqlite": sqlite3.sqlite_version,
        "ollama_models": tags(c),
        "configured_model": c.model,
        "service_mode": ctx.obj["config"].mode,
    }
    for pkg in (
        "qdrant_client",
        "mcp",
        "langgraph",
        "sentence_transformers",
        "pypdf",
        "piper",
    ):
        info[pkg] = "installed" if find_spec(pkg) else "unavailable"
    if find_spec("torch"):
        info.update(hardware())
    for label, path in [
        (
            "whisper",
            ".tools/whisper.cpp/build/bin/whisper-cli"
            if c.whisper_cli == "whisper-cli"
            and Path(".tools/whisper.cpp/build/bin/whisper-cli").exists()
            else c.whisper_cli,
        ),
        (
            "piper_cli",
            str(Path(sys.executable).with_name("piper"))
            if c.piper_cli == "piper"
            else c.piper_cli,
        ),
        ("docker", "docker"),
    ]:
        info[label] = "available" if shutil.which(path) else "unavailable"
    if shutil.which("docker"):
        p = subprocess.run(
            ["docker", "ps", "--format", "{{.Image}}"],
            capture_output=True,
            text=True,
            timeout=8,
            check=False,
        )
        info["monitoring"] = (
            [
                x
                for x in p.stdout.splitlines()
                if x.startswith(("grafana/grafana", "prom/prometheus"))
            ]
            if p.returncode == 0
            else "unavailable"
        )
    for key, value in [
        ("stt", c.stt_model),
        ("voice", c.voice),
        ("encoder", c.rag_encoder),
        ("reranker", c.rag_reranker),
    ]:
        info[key] = (
            "available"
            if Path(value).exists() or value == "lsa"
            else "configured, local files unverified"
        )
    try:
        info["index"] = status(c)
    except (ValueError, OSError, sqlite3.Error, BackendError):
        info["index"] = "unavailable or stale"
    display(ctx, info)


@models.command("list")
def list_models(ctx: typer.Context):
    c = local(ctx)
    display(
        ctx, {"ollama": tags(c), "encoder": c.rag_encoder, "reranker": c.rag_reranker}
    )


@tools.command("list")
def list_tools(ctx: typer.Context):
    from .mcp_tools import server

    display(ctx, {t.name: t.description for t in asyncio.run(server.list_tools())})


@tools.command("inspect")
def inspect_tool(ctx: typer.Context, name: str):
    from .mcp_tools import server

    for t in asyncio.run(server.list_tools()):
        if t.name == name:
            display(ctx, t.model_dump(exclude_none=True))
            return
    raise typer.BadParameter("Unknown MCP tool")


@app.command()
def ingest(ctx: typer.Context):
    from .rag import sync

    display(ctx, sync(local(ctx)))


@index.command("rebuild")
def rebuild(ctx: typer.Context):
    from .rag import sync

    display(ctx, sync(local(ctx), force=True))


@index.command("status")
def inspect_index(ctx: typer.Context):
    display(ctx, status(local(ctx)))


@app.command()
def search(ctx: typer.Context, query: str, candidates: bool = False):
    from .agent import Question
    from .rag import candidates as retrieve
    from .rag import evidence

    c = local(ctx)
    q = Question(query=query).query
    if candidates:
        display(ctx, {"unverified_candidates": retrieve(c, q)})
        return
    decision, rows = evidence(c, q)
    display(ctx, dict(**asdict(decision), passages=rows))


def invoke(ctx, q, trace=False):
    from .agent import Question, workflow

    c = local(ctx)

    async def run():
        return await asyncio.wait_for(
            workflow(c).ainvoke(Question(query=q).model_dump()), c.timeout_seconds
        )

    r = asyncio.run(run())
    data = {
        k: r.get(k)
        for k in (
            "route",
            "reason",
            "stages",
            "status",
            "attempts",
            "invalid",
            "tokens",
        )
    }
    if not trace:
        data.update(r["result"].model_dump())
    display(ctx, data)


@app.command()
def ask(ctx: typer.Context, query: str):
    invoke(ctx, query)


@app.command()
def trace(ctx: typer.Context, query: str):
    invoke(ctx, query, True)


@app.command()
def chat(ctx: typer.Context):
    if ctx.obj["non_interactive"]:
        raise typer.BadParameter("Use ask for non-interactive requests")
    while (q := typer.prompt("April")).lower() not in ("exit", "quit"):
        invoke(ctx, q)


@app.command()
def serve(ctx: typer.Context):
    import uvicorn

    from .server import create_app

    c = ctx.obj["config"]
    uvicorn.run(
        create_app(c),
        host=c.host,
        port=c.port,
        access_log=False,
        ws_max_size=1400000,
        ws_max_queue=2,
    )


@app.command()
def monitor(ctx: typer.Context):
    c = local(ctx)
    r = httpx.get(f"http://127.0.0.1:{c.port}/api/metrics", trust_env=False, timeout=5)
    r.raise_for_status()
    display(
        ctx,
        {
            line.split()[0]: line.split()[1]
            for line in r.text.splitlines()
            if line.startswith("april_") and "_bucket" not in line
        },
    )


@app.command()
def demo(ctx: typer.Context):
    from benchmarks.scenarios import demo

    display(ctx, demo())


def save(ctx, name, data):
    from benchmarks.study import record

    path = record(ctx.obj["output"], name, data, local(ctx), ctx.obj["seed"])
    display(ctx, {"report": path, "result": data})


@benchmark.command()
def retrieval(ctx: typer.Context, dataset: str = "synthetic", neural: bool = False):
    from benchmarks.study import study

    if dataset not in ("synthetic", "squad"):
        raise typer.BadParameter("Use synthetic or squad")
    c = local(ctx)
    if neural and c.rag_encoder == "lsa":
        raise typer.BadParameter("Supply a local neural encoder")
    save(ctx, dataset, study(c, dataset, neural, ctx.obj["seed"]))


@benchmark.command("hardware")
def bench_hardware(
    ctx: typer.Context, neural: bool = False, compare_devices: bool = False
):
    from benchmarks.hardware import compare, measure

    info = hardware()
    if compare_devices:
        info.update(compare(local(ctx)))
    elif neural:
        info.update(measure(local(ctx)))
    save(ctx, "hardware", info)


@benchmark.command("speech")
def speech(ctx: typer.Context):
    import tempfile

    from benchmarks.evaluate_speech import run

    with tempfile.TemporaryDirectory() as d:
        asyncio.run(run(Path(d), ctx.obj["config"]))


@benchmark.command()
def agents(ctx: typer.Context):
    from benchmarks.scenarios import agents

    save(ctx, "agents", asyncio.run(agents()))


@benchmark.command()
def security(ctx: typer.Context):
    from benchmarks.scenarios import security

    save(ctx, "security", security())


@benchmark.command()
def latency(ctx: typer.Context):
    from benchmarks.scenarios import latency

    save(ctx, "latency", asyncio.run(latency()))


@benchmark.command()
def generation(ctx: typer.Context, neural: bool = False):
    from benchmarks.generation import evaluate

    c = local(ctx)
    if c.model not in (tags(c) or []):
        raise typer.BadParameter("Selected Ollama model is unavailable")
    save(ctx, "generation", asyncio.run(evaluate(c, neural)))


@benchmark.command()
def compare(ctx: typer.Context, first: Path, second: Path):
    a, b = [json.loads(p.read_text())["result"] for p in (first, second)]
    if a["checksum"] != b["checksum"]:
        raise typer.BadParameter("Incompatible datasets")
    display(
        ctx,
        {
            k: v["recall@5"] - a["modes"][k]["recall@5"]
            for k, v in b["modes"].items()
            if k in a["modes"]
        },
    )


@app.command()
def report(ctx: typer.Context):
    from benchmarks.report import render

    display(ctx, render(ctx.obj["output"]))


def main():
    try:
        app()
    except Exception as exc:
        if "--verbose" in sys.argv:
            raise
        msg = f"{type(exc).__name__}. Check april doctor, configuration, model files and index."
        typer.echo(
            json.dumps({"error": msg}) if "--json" in sys.argv else msg, err=True
        )
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()
