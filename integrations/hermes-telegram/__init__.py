"""Hermes Maps tool backed by one fixed command on the paired Orca host."""
import base64
import gzip
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import threading
import time
from uuid import uuid4

CONFIG = Path(__file__).with_name("bridge.local.json")
NEIGHBORHOODS = ("Aldeota", "Meireles", "Cocó", "Guararapes", "De Lourdes")
LOCK = threading.Lock()


def orca(config, *args):
    task = subprocess.run([config["orca_executable"], *args,
                           "--environment", config["environment"], "--json"],
                          capture_output=True, encoding="utf-8", timeout=20,
                          creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    data = json.loads(task.stdout)
    if not data.get("ok"):
        raise RuntimeError("O servidor Orca não aceitou a operação.")
    return data["result"]


def search(args):
    config = json.loads(CONFIG.read_text(encoding="utf-8-sig"))
    request_id = uuid4().hex[:12]
    payload = base64.b64encode(json.dumps(args).encode()).decode()
    remote_command = shlex.join(["python3", config["remote_runner"], request_id, payload])
    terminal = orca(config, "terminal", "create", "--worktree", config["workspace"],
                    "--title", f"Maps {request_id}", "--command", remote_command)["terminal"]
    frame = re.compile(rf"MR{request_id}:(\d{{4}}|END):([A-Za-z0-9+/=]+)")
    chunks = {}
    deadline = time.monotonic() + (2700 if args["limite"] > 50 else 950)
    while time.monotonic() < deadline:
        result = orca(config, "terminal", "read", "--terminal", terminal["handle"], "--limit", "2000")
        rows = "\n".join(result["terminal"]["tail"])
        count = None
        for part, value in frame.findall(rows):
            if part == "END":
                count = int(value)
            else:
                chunks[int(part)] = value
        if count is not None and all(i in chunks for i in range(count)):
            report = json.loads(gzip.decompress(base64.b64decode("".join(chunks[i] for i in range(count)))))
            content = report.pop("csv_content", None)
            report.pop("csv_name", None)
            if content is not None:
                dest = Path(os.environ["LOCALAPPDATA"]) / "hermes" / "maps-resultados"
                dest.mkdir(parents=True, exist_ok=True)
                path = dest / f"pesquisa-maps-{request_id}.csv"
                with path.open("x", encoding="utf-8-sig", newline="") as file:
                    file.write(content)
                report["anexo"] = f'MEDIA:"{path.as_posix()}"'
            return report
        time.sleep(5)
    raise TimeoutError("A pesquisa excedeu o tempo de espera.")


def consultar(args, **kwargs):
    categoria = args.get("categoria", "clínicas")
    bairros = args.get("bairros", list(NEIGHBORHOODS))
    limite = args.get("limite", 10)
    if (not isinstance(categoria, str) or not 1 <= len(categoria.strip()) <= 80
            or not isinstance(bairros, list) or not 1 <= len(bairros) <= 5
            or any(b not in NEIGHBORHOODS for b in bairros)
            or type(limite) is not int or not 1 <= limite <= 100):
        return json.dumps({"erro": "Categoria, bairros ou limite fora do escopo."})
    if not LOCK.acquire(blocking=False):
        return json.dumps({"erro": "Já existe uma pesquisa em andamento."})
    try:
        result = search({"categoria": categoria.strip(), "bairros": bairros, "limite": limite})
        return json.dumps(result, ensure_ascii=False)
    except (OSError, ValueError, RuntimeError, KeyError, subprocess.TimeoutExpired):
        return json.dumps({"erro": "A pesquisa no Orca da AWS falhou ou excedeu o prazo."})
    finally:
        LOCK.release()


def register(ctx):
    ctx.register_tool(
        name="pesquisar_negocios_maps", toolset="maps_research",
        schema={"name": "pesquisar_negocios_maps",
                "description": "Pesquisa negócios pelo Google Maps. Resuma os resultados e copie literalmente o campo anexo MEDIA na resposta final para entregar o CSV no Telegram. Não contate os negócios.",
                "parameters": {"type": "object", "properties": {
                    "categoria": {"type": "string"},
                    "bairros": {"type": "array", "items": {"type": "string", "enum": list(NEIGHBORHOODS)}},
                    "limite": {"type": "integer", "minimum": 1, "maximum": 100}},
                    "additionalProperties": False}},
        handler=consultar, default_platforms=("cli", "telegram"))
