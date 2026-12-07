"""HTTP-интерфейс учебной электронной библиотеки."""

import argparse
import json
import re
import sqlite3
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import parse_qs, urlsplit

from demo import storage


class LibraryServer(ThreadingHTTPServer):
    def __init__(self, port: int, database: Path):
        self.database = database
        super().__init__(("127.0.0.1", port), LibraryHandler)


class LibraryHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        target = urlsplit(self.path)
        if target.path == "/":
            page = Path(__file__).with_name("index.html").read_bytes()
            self.send_body(HTTPStatus.OK, "text/html; charset=utf-8", page)
            return
        if target.path != "/api/books":
            self.error(HTTPStatus.NOT_FOUND, "Страница не найдена.")
            return

        values = parse_qs(target.query, keep_blank_values=True).get("q", [])
        if len(values) != 1 or not 2 <= len(values[0].strip()) <= 80:
            self.error(HTTPStatus.BAD_REQUEST, "Введите от 2 до 80 символов названия.")
            return
        try:
            books = storage.search(self.server.database, values[0].strip())
            self.send_json(HTTPStatus.OK, {"books": books})
        except sqlite3.Error:
            self.storage_error()

    def do_POST(self):
        route = urlsplit(self.path).path
        if route not in ("/api/loans", "/api/returns"):
            self.error(HTTPStatus.NOT_FOUND, "Страница не найдена.")
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if self.headers.get_content_type() != "application/json" or not 1 <= length <= 512:
                raise ValueError
            data = json.loads(self.rfile.read(length))
            if not isinstance(data, dict):
                raise ValueError
        except (ValueError, UnicodeError):
            self.error(HTTPStatus.BAD_REQUEST, "Требуется объект JSON с параметрами операции.")
            return

        try:
            if route == "/api/loans":
                self.issue_book(data.get("book_id"))
            else:
                self.return_book(data.get("inventory_no"))
        except sqlite3.Error:
            self.storage_error()

    def issue_book(self, book_id):
        if type(book_id) is not int or not 1 <= book_id <= 2**63 - 1:
            self.error(HTTPStatus.BAD_REQUEST, "Укажите числовой идентификатор книги.")
            return
        number = storage.issue(self.server.database, book_id)
        if number is None:
            self.error(HTTPStatus.CONFLICT, "Свободных экземпляров для выдачи нет.")
            return
        self.send_json(HTTPStatus.CREATED, {"inventory_no": number})

    def return_book(self, number):
        if not isinstance(number, str) or not re.fullmatch(r"LIB-[0-9]{3}", number):
            self.error(HTTPStatus.BAD_REQUEST, "Пример инвентарного номера: LIB-101.")
            return
        if not storage.return_copy(self.server.database, number):
            self.error(HTTPStatus.CONFLICT, "Действующая выдача по этому номеру не найдена.")
            return
        self.send_json(HTTPStatus.OK, {"inventory_no": number})

    def storage_error(self):
        self.log_error("Ошибка обращения к SQLite")
        self.error(HTTPStatus.INTERNAL_SERVER_ERROR, "Данные временно недоступны.")

    def error(self, status, message):
        self.send_json(status, {"error": message})

    def send_json(self, status, data):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_body(status, "application/json; charset=utf-8", body)

    def send_body(self, status, content_type, body):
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
    with TemporaryDirectory(prefix="library-demo-") as directory:
        database = Path(directory) / "library.sqlite3"
        storage.initialize(database)
        with LibraryServer(args.port, database) as server:
            print(f"Электронная библиотека: http://127.0.0.1:{server.server_address[1]}", flush=True)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass


if __name__ == "__main__":
    main()
