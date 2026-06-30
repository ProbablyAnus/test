from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_HOST = os.environ.get("BOT_FACTORY_HOST", "0.0.0.0")
DEFAULT_PORT = int(os.environ.get("BOT_FACTORY_PORT", "8080"))
REDIRECT_DELAY_MS = int(os.environ.get("BOT_FACTORY_REDIRECT_DELAY_MS", "700"))
DEMO_BOT_URL = os.environ.get("BOT_FACTORY_DEMO_BOT_URL", "")

TOKEN_RE = re.compile(r"^\d{5,20}:[A-Za-z0-9_-]{20,}$")
SAFE_NAME_RE = re.compile(r"[^A-Za-z0-9_]+")


class BotFactoryError(Exception):
    """Raised when the factory cannot validate or start a bot."""


@dataclass
class BotInstance:
    username: str
    process: subprocess.Popen[bytes]
    log_path: Path


_instances: dict[str, BotInstance] = {}
_instances_lock = threading.Lock()


INDEX_HTML = """<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>BABYCORP Bot Factory</title>
  <style>
    :root {
      color-scheme: dark;
      --bg: #050505;
      --panel: rgba(48, 48, 48, 0.92);
      --panel-strong: rgba(62, 62, 62, 0.96);
      --gold: #ffd21f;
      --gold-soft: rgba(255, 210, 31, 0.36);
      --text: #f2f2f2;
      --muted: #c6c6c6;
      --danger: #ff7171;
      font-family: Inter, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    }

    * {
      box-sizing: border-box;
    }

    body {
      min-height: 100vh;
      margin: 0;
      display: grid;
      place-items: center;
      background:
        radial-gradient(circle at 50% 0%, rgba(255, 210, 31, 0.11), transparent 30rem),
        radial-gradient(circle at 20% 20%, rgba(255, 255, 255, 0.05), transparent 14rem),
        var(--bg);
      color: var(--text);
      padding: 24px 14px;
    }

    .shell {
      width: min(100%, 430px);
      border: 1px solid rgba(255, 255, 255, 0.08);
      border-radius: 24px;
      padding: 30px 22px 22px;
      background: rgba(18, 18, 18, 0.86);
      box-shadow: 0 0 28px rgba(255, 255, 255, 0.12), inset 0 0 28px rgba(255, 255, 255, 0.05);
    }

    h1 {
      margin: 0;
      text-align: center;
      color: var(--gold);
      letter-spacing: 0.06em;
      font-size: clamp(28px, 8vw, 38px);
      font-weight: 900;
    }

    .lead {
      margin: 18px 0 24px;
      text-align: center;
      color: var(--muted);
      font-size: 15px;
    }

    .lead b,
    a {
      color: var(--gold);
    }

    .card {
      margin-top: 18px;
      border: 1px solid var(--gold-soft);
      border-radius: 18px;
      padding: 22px 20px;
      background: var(--panel);
      box-shadow: 0 0 18px rgba(255, 210, 31, 0.14);
      text-align: center;
    }

    .card.highlight {
      border-color: rgba(255, 210, 31, 0.75);
    }

    h2 {
      margin: 0 0 12px;
      color: var(--gold);
      font-size: 24px;
      line-height: 1.12;
    }

    p {
      margin: 10px 0;
      color: var(--muted);
      line-height: 1.45;
    }

    .button,
    button {
      width: 100%;
      min-height: 46px;
      display: inline-grid;
      place-items: center;
      border: 1px solid rgba(255, 210, 31, 0.72);
      border-radius: 10px;
      background: linear-gradient(180deg, rgba(255, 210, 31, 0.22), rgba(255, 210, 31, 0.08));
      color: var(--gold);
      font-weight: 800;
      text-decoration: none;
      cursor: pointer;
      transition: transform 0.15s ease, box-shadow 0.15s ease, opacity 0.15s ease;
    }

    .button:hover,
    button:hover {
      transform: translateY(-1px);
      box-shadow: 0 0 16px rgba(255, 210, 31, 0.24);
    }

    button:disabled {
      cursor: progress;
      opacity: 0.68;
      transform: none;
    }

    .token-label {
      display: block;
      margin: 16px 0 8px;
      color: var(--muted);
      font-size: 13px;
    }

    input {
      width: 100%;
      height: 42px;
      padding: 0 14px;
      border: 1px solid rgba(255, 210, 31, 0.42);
      border-radius: 8px;
      outline: none;
      background: var(--panel-strong);
      color: var(--text);
      text-align: center;
      font-size: 14px;
    }

    input:focus {
      border-color: var(--gold);
      box-shadow: 0 0 0 3px rgba(255, 210, 31, 0.16);
    }

    .hint {
      font-size: 12px;
    }

    .status {
      min-height: 38px;
      margin-top: 14px;
      font-size: 13px;
      color: var(--gold);
    }

    .status.error {
      color: var(--danger);
    }

    .langs,
    footer {
      display: flex;
      justify-content: center;
      gap: 10px;
      margin-top: 24px;
    }

    .lang {
      border: 1px solid rgba(255, 210, 31, 0.25);
      border-radius: 8px;
      padding: 6px 14px;
      background: rgba(255, 210, 31, 0.08);
      color: var(--text);
      font-size: 13px;
    }

    footer {
      margin-top: 18px;
      color: #777;
      font-size: 11px;
    }
  </style>
</head>
<body>
  <main class="shell">
    <h1>BABYCORP</h1>
    <p class="lead">Добро пожаловать в <b>BABYCORP</b></p>

    <section class="card">
      <h2>🎬 ДЕМОНстрация</h2>
      <p>Самый топовый бот с порно-архивами на любой вкус</p>
      <a class="button" id="demo-link" href="__DEMO_BOT_URL__">Получить бота 🔞 ↗</a>
    </section>

    <section class="card highlight">
      <h2>🤖 Добавить своего бота</h2>
      <p>Создайте своего личного бота в один клик или вставьте токен от <a href="https://t.me/BotFather" target="_blank" rel="noreferrer">@BotFather</a>.</p>
      <form id="create-form">
        <label class="token-label" for="token">или через токен:</label>
        <input id="token" name="token" type="password" inputmode="text" autocomplete="off" placeholder="123456789:ABCdef..." required>
        <p class="hint">Токен не показывается на странице и передается только на сервер создания.</p>
        <button id="submit-button" type="submit">Создать по токену</button>
      </form>
      <div id="status" class="status" role="status" aria-live="polite"></div>
    </section>

    <div class="langs">
      <span class="lang">🇷🇺 RU</span>
      <span class="lang">🇬🇧 EN</span>
    </div>
    <footer>© 2025 BABYCORP</footer>
  </main>

  <script>
    const form = document.querySelector("#create-form");
    const tokenInput = document.querySelector("#token");
    const statusBox = document.querySelector("#status");
    const submitButton = document.querySelector("#submit-button");
    const demoLink = document.querySelector("#demo-link");

    if (!demoLink.getAttribute("href")) {
      demoLink.setAttribute("href", "#");
      demoLink.addEventListener("click", (event) => event.preventDefault());
      demoLink.style.opacity = "0.65";
    }

    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      const token = tokenInput.value.trim();
      statusBox.classList.remove("error");
      statusBox.textContent = "Загрузка...";
      submitButton.disabled = true;

      try {
        const response = await fetch("/api/bots", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ token }),
        });
        const payload = await response.json();
        if (!response.ok || !payload.ok) {
          throw new Error(payload.error || "Не удалось создать бота.");
        }

        statusBox.innerHTML = `Бот успешно создан и запущен! 🚀<br>Ваш бот: <a href="${payload.bot_url}">@${payload.username}</a><br>Перенаправление...`;
        window.setTimeout(() => {
          window.location.assign(payload.bot_url);
        }, payload.redirect_delay_ms || __REDIRECT_DELAY_MS__);
      } catch (error) {
        statusBox.classList.add("error");
        statusBox.textContent = error.message;
        submitButton.disabled = false;
      }
    });
  </script>
</body>
</html>
"""


def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()[:16]


def _safe_username(username: str) -> str:
    safe = SAFE_NAME_RE.sub("_", username.strip("@"))
    return safe or "bot"


def _bot_url(username: str) -> str:
    return f"https://t.me/{username.strip('@')}"


def _read_json_error(exc: urllib.error.HTTPError) -> str:
    try:
        body = exc.read().decode("utf-8")
        payload = json.loads(body)
    except Exception:
        return f"Telegram API returned HTTP {exc.code}."
    description = payload.get("description")
    return str(description) if description else f"Telegram API returned HTTP {exc.code}."


def fetch_bot_username(token: str) -> str:
    if not TOKEN_RE.match(token):
        raise BotFactoryError("Проверьте формат токена от @BotFather.")

    encoded_token = urllib.parse.quote(token, safe=":-_")
    request = urllib.request.Request(
        f"https://api.telegram.org/bot{encoded_token}/getMe",
        headers={"User-Agent": "babycorp-bot-factory/1.0"},
        method="GET",
    )
    try:
        with urllib.request.urlopen(request, timeout=8) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise BotFactoryError(_read_json_error(exc)) from exc
    except urllib.error.URLError as exc:
        raise BotFactoryError("Telegram API недоступен, попробуйте позже.") from exc
    except json.JSONDecodeError as exc:
        raise BotFactoryError("Telegram API вернул некорректный ответ.") from exc

    if not payload.get("ok"):
        description = payload.get("description", "Telegram не принял токен.")
        raise BotFactoryError(str(description))

    result = payload.get("result") or {}
    username = result.get("username")
    if not username:
        raise BotFactoryError("У бота нет username.")
    return str(username)


def start_bot_process(token: str, username: str) -> BotInstance:
    token_id = _token_hash(token)
    with _instances_lock:
        current = _instances.get(token_id)
        if current and current.process.poll() is None:
            return current

        safe_username = _safe_username(username)
        log_dir = PROJECT_ROOT / "logs" / "bot-factory"
        db_dir = PROJECT_ROOT / "db" / "instances"
        log_dir.mkdir(parents=True, exist_ok=True)
        db_dir.mkdir(parents=True, exist_ok=True)

        log_path = log_dir / f"{safe_username}.log"
        env = os.environ.copy()
        env["BOT_TOKEN"] = token
        env.setdefault("BOT_DB_PATH", str(db_dir / f"{safe_username}.sqlite3"))

        with log_path.open("ab", buffering=0) as log_file:
            process = subprocess.Popen(
                [sys.executable, "-m", "bot.main"],
                cwd=str(PROJECT_ROOT),
                env=env,
                stdout=log_file,
                stderr=subprocess.STDOUT,
                start_new_session=True,
            )
        instance = BotInstance(username=username, process=process, log_path=log_path)
        _instances[token_id] = instance

    time.sleep(0.3)
    if process.poll() is not None:
        raise BotFactoryError(
            "Бот проверен, но процесс не запустился. "
            f"Проверьте лог: {log_path.relative_to(PROJECT_ROOT)}"
        )
    return instance


class FactoryHandler(BaseHTTPRequestHandler):
    server_version = "BabycorpBotFactory/1.0"

    def do_GET(self) -> None:
        path = urllib.parse.urlparse(self.path).path
        if path == "/":
            self._write_html(self._render_index())
            return
        if path == "/healthz":
            self._write_json(
                HTTPStatus.OK,
                {
                    "ok": True,
                    "running_bots": sum(
                        1 for item in _instances.values() if item.process.poll() is None
                    ),
                },
            )
            return
        self.send_error(HTTPStatus.NOT_FOUND)

    def do_POST(self) -> None:
        path = urllib.parse.urlparse(self.path).path
        if path != "/api/bots":
            self.send_error(HTTPStatus.NOT_FOUND)
            return

        try:
            payload = self._read_payload()
            token = str(payload.get("token", "")).strip()
            if not token:
                raise BotFactoryError("Введите токен от @BotFather.")
            username = fetch_bot_username(token)
            start_bot_process(token, username)
        except BotFactoryError as exc:
            self._write_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": str(exc)})
            return
        except Exception as exc:
            self._write_json(
                HTTPStatus.INTERNAL_SERVER_ERROR,
                {"ok": False, "error": f"Ошибка сервера: {exc}"},
            )
            return

        self._write_json(
            HTTPStatus.CREATED,
            {
                "ok": True,
                "username": username,
                "bot_url": _bot_url(username),
                "redirect_delay_ms": REDIRECT_DELAY_MS,
            },
        )

    def _render_index(self) -> bytes:
        html = INDEX_HTML.replace("__DEMO_BOT_URL__", DEMO_BOT_URL)
        html = html.replace("__REDIRECT_DELAY_MS__", str(REDIRECT_DELAY_MS))
        return html.encode("utf-8")

    def _read_payload(self) -> dict[str, Any]:
        content_length = int(self.headers.get("Content-Length", "0"))
        body = self.rfile.read(content_length)
        content_type = self.headers.get("Content-Type", "")
        if "application/json" in content_type:
            try:
                payload = json.loads(body.decode("utf-8"))
            except json.JSONDecodeError as exc:
                raise BotFactoryError("Некорректный JSON.") from exc
            return payload if isinstance(payload, dict) else {}

        parsed = urllib.parse.parse_qs(body.decode("utf-8"))
        return {key: values[-1] for key, values in parsed.items() if values}

    def _write_html(self, body: bytes) -> None:
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _write_json(self, status: HTTPStatus, payload: dict[str, Any]) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args: Any) -> None:
        sys.stderr.write(
            "%s - - [%s] %s\n"
            % (self.client_address[0], self.log_date_time_string(), format % args)
        )


def run(host: str = DEFAULT_HOST, port: int = DEFAULT_PORT) -> None:
    server = ThreadingHTTPServer((host, port), FactoryHandler)
    print(f"Bot factory site is running on http://{host}:{port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    run()
