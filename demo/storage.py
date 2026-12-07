"""Каталог, экземпляры и выдачи учебной библиотеки."""

import sqlite3
from contextlib import closing
from pathlib import Path


def connect(path: Path) -> sqlite3.Connection:
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    return db


def initialize(path: Path) -> None:
    with closing(connect(path)) as db, db:
        db.executescript(
            """
            CREATE TABLE books (
                id INTEGER PRIMARY KEY,
                title TEXT NOT NULL,
                author TEXT NOT NULL
            );
            CREATE TABLE copies (
                id INTEGER PRIMARY KEY,
                book_id INTEGER NOT NULL REFERENCES books(id),
                inventory_no TEXT NOT NULL UNIQUE,
                in_service INTEGER NOT NULL DEFAULT 1 CHECK (in_service IN (0, 1))
            );
            CREATE TABLE loans (
                id INTEGER PRIMARY KEY,
                copy_id INTEGER NOT NULL REFERENCES copies(id),
                issued_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                returned_at TEXT
            );
            CREATE INDEX copies_by_book ON copies(book_id);
            CREATE UNIQUE INDEX one_active_loan ON loans(copy_id) WHERE returned_at IS NULL;

            INSERT INTO books VALUES
                (1, 'Основы программирования', 'И. Морозов'),
                (2, 'Практика программирования на Python', 'А. Орлова'),
                (3, 'Базы данных для начинающих', 'М. Соколов'),
                (4, 'Алгоритмы и структуры данных', 'Е. Волкова');
            INSERT INTO copies VALUES
                (101, 1, 'LIB-101', 1), (102, 1, 'LIB-102', 1), (103, 1, 'LIB-103', 1),
                (201, 2, 'LIB-201', 1),
                (301, 3, 'LIB-301', 1), (302, 3, 'LIB-302', 0),
                (401, 4, 'LIB-401', 1);
            INSERT INTO loans(copy_id) VALUES (103), (201);
            """
        )


def search(path: Path, query: str) -> list[dict]:
    with closing(connect(path)) as db:
        db.create_function("CASEFOLD", 1, str.casefold, deterministic=True)
        rows = db.execute(
            """
            SELECT book.id, book.title, book.author, COUNT(copy.id) AS total,
                   COALESCE(SUM(copy.in_service = 1 AND loan.id IS NULL), 0) AS available
            FROM books AS book
            LEFT JOIN copies AS copy ON copy.book_id = book.id
            LEFT JOIN loans AS loan ON loan.copy_id = copy.id AND loan.returned_at IS NULL
            WHERE instr(CASEFOLD(book.title), ?) > 0
            GROUP BY book.id
            ORDER BY book.id
            """,
            (query.casefold(),),
        )
        return [dict(row) for row in rows]


def issue(path: Path, book_id: int) -> str | None:
    with closing(connect(path)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        copy = db.execute(
            """
            SELECT id, inventory_no FROM copies
            WHERE book_id = ? AND in_service = 1
              AND NOT EXISTS (
                  SELECT 1 FROM loans
                  WHERE copy_id = copies.id AND returned_at IS NULL
              )
            ORDER BY id
            LIMIT 1
            """,
            (book_id,),
        ).fetchone()
        if copy is None:
            return None
        db.execute("INSERT INTO loans(copy_id) VALUES (?)", (copy["id"],))
        return copy["inventory_no"]


def return_copy(path: Path, inventory_no: str) -> bool:
    with closing(connect(path)) as db, db:
        result = db.execute(
            """
            UPDATE loans SET returned_at = CURRENT_TIMESTAMP
            WHERE copy_id = (SELECT id FROM copies WHERE inventory_no = ?)
              AND returned_at IS NULL
            """,
            (inventory_no,),
        )
        return result.rowcount == 1
