"""Lanceur local du frontend compilé et des deux solveurs réels."""
from pathlib import Path
from threading import Thread
from time import sleep
import webbrowser
import uvicorn


def ouvrir(server):
    for _ in range(200):
        if server.started:
            webbrowser.open("http://127.0.0.1:8000")
            return
        sleep(.1)


if __name__ == "__main__":
    if not Path("frontend/dist/index.html").is_file():
        raise SystemExit("Compiler le frontend avant de lancer le serveur.")
    server = uvicorn.Server(uvicorn.Config("api.main:app", host="127.0.0.1", port=8000))
    Thread(target=ouvrir, args=(server,), daemon=True).start()
    server.run()
