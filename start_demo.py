"""Подготовка и запуск локального проекта. Из командной строки: python start_demo.py."""

import argparse
import os
from pathlib import Path
import socket
import subprocess
import sys
import threading
import time
from urllib.request import urlopen
import venv
import webbrowser

ROOT = Path(__file__).resolve().parent


def open_when_ready(url, process):
    for _ in range(150):
        if process.poll() is not None:
            return
        try:
            with urlopen(url, timeout=1) as response:
                if response.status == 200:
                    webbrowser.open(url)
                    return
        except OSError:
            pass
        time.sleep(0.2)


def choose_port():
    for port in range(8000, 8021):
        with socket.socket() as probe:
            try:
                probe.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue
    raise RuntimeError("Порты 8000–8020 заняты. Остановите предыдущий запуск проекта.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--setup-only", action="store_true",
                        help="Подготовить без запуска сервера")
    options = parser.parse_args()
    if sys.version_info < (3, 10):
        raise RuntimeError("Установите Python 3.10 или новее. Проект проверен на Python 3.12.")

    directory = ROOT / ".venv"
    python = directory / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if not python.exists():
        print("Создание окружения .venv...", flush=True)
        venv.EnvBuilder(with_pip=True).create(directory)
    environment = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1",
                   "PIP_DISABLE_PIP_VERSION_CHECK": "1"}

    def run(*arguments):
        subprocess.run([str(python), *arguments], cwd=ROOT, env=environment, check=True)

    print("Проверка и установка зависимостей...", flush=True)
    run("-m", "pip", "install", "-r", "requirements.txt", "-r", "requirements-dev.txt")
    run("tools/upgrade_legacy_users.py")
    run("manage.py", "migrate", "--noinput")
    run("manage.py", "setup_demo")
    run("manage.py", "check")
    if options.setup_only:
        return

    port = choose_port()
    url = f"http://127.0.0.1:{port}/"
    print(f"\nСайт: {url}\nАдминка: {url}admin/\n"
          "Новая учебная база: логин admin, пароль 1234.\n"
          "Для остановки нажмите Ctrl+C в этом окне.\n", flush=True)
    process = subprocess.Popen(
        [str(python), "manage.py", "runserver", f"127.0.0.1:{port}", "--noreload"],
        cwd=ROOT, env=environment,
    )
    threading.Thread(target=open_when_ready, args=(url, process), daemon=True).start()
    try:
        return process.wait()
    except KeyboardInterrupt:
        if process.poll() is None:
            process.terminate()
        process.wait(timeout=10)
        return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, RuntimeError, subprocess.CalledProcessError) as error:
        print(f"Не удалось запустить проект: {error}", file=sys.stderr)
        sys.exit(1)
