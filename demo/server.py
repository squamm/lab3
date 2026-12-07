"""Локальный HTTP-сервер для демонстрации одного сценария."""

import argparse
import json
import sqlite3
from datetime import date
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import parse_qs, urlsplit

from demo.storage import available_cars, initialize


class RentalServer(ThreadingHTTPServer):
    def __init__(self, port: int, database: Path):
        self.database = database
        super().__init__(("127.0.0.1", port), RentalHandler)


class RentalHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        target = urlsplit(self.path)
        if target.path == "/":
            page = Path(__file__).with_name("index.html").read_bytes()
            self.send_body(HTTPStatus.OK, "text/html; charset=utf-8", page)
        elif target.path == "/api/availability":
            self.availability(target.query)
        else:
            self.send_json(HTTPStatus.NOT_FOUND, {"error": "Страница не найдена."})

    def availability(self, query: str):
        params = parse_qs(query, keep_blank_values=True)
        try:
            starts_on, = params["from"]
            ends_on, = params["to"]
            start = date.fromisoformat(starts_on)
            end = date.fromisoformat(ends_on)
            if start.isoformat() != starts_on or end.isoformat() != ends_on or start >= end:
                raise ValueError
        except (KeyError, ValueError):
            self.send_json(HTTPStatus.BAD_REQUEST, {
                "error": "Укажите две даты в формате ГГГГ-ММ-ДД. Возврат должен быть позже выдачи."
            })
            return

        try:
            cars = available_cars(self.server.database, starts_on, ends_on)
        except sqlite3.Error:
            self.log_error("Не удалось прочитать учебную базу SQLite")
            self.send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {
                "error": "Не удалось получить данные о доступности."
            })
            return

        self.send_json(HTTPStatus.OK, {"cars": cars})

    def send_json(self, status: HTTPStatus, data: dict):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_body(status, "application/json; charset=utf-8", body)

    def send_body(self, status: HTTPStatus, content_type: str, body: bytes):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    with TemporaryDirectory(prefix="rental-demo-") as directory:
        database = Path(directory) / "rental.sqlite3"
        initialize(database)
        with RentalServer(args.port, database) as server:
            port = server.server_address[1]
            print(f"Демонстрация доступна по адресу http://127.0.0.1:{port}", flush=True)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass


if __name__ == "__main__":
    main()
