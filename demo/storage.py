"""Слой данных учебного сервиса проката."""

import sqlite3
from contextlib import closing
from pathlib import Path


def initialize(path: Path) -> None:
    with closing(sqlite3.connect(path)) as connection, connection:
        connection.executescript(
            """
            PRAGMA foreign_keys = ON;
            CREATE TABLE cars (
                id INTEGER PRIMARY KEY,
                model TEXT NOT NULL,
                state TEXT NOT NULL CHECK (state IN ('ready', 'maintenance'))
            );
            CREATE TABLE rentals (
                id INTEGER PRIMARY KEY,
                car_id INTEGER NOT NULL REFERENCES cars(id),
                starts_on TEXT NOT NULL,
                ends_on TEXT NOT NULL,
                CHECK (starts_on < ends_on)
            );
            INSERT INTO cars VALUES
                (1, 'Kia Rio', 'ready'),
                (2, 'Lada Vesta', 'ready'),
                (3, 'Hyundai Solaris', 'maintenance');
            INSERT INTO rentals VALUES (1, 1, '2026-12-10', '2026-12-12');
            """
        )


def available_cars(path: Path, starts_on: str, ends_on: str) -> list[dict]:
    with closing(sqlite3.connect(path)) as connection:
        connection.row_factory = sqlite3.Row
        rows = connection.execute(
            """
            SELECT car.id, car.model
            FROM cars AS car
            WHERE car.state = 'ready'
              AND NOT EXISTS (
                  SELECT 1 FROM rentals AS rental
                  WHERE rental.car_id = car.id
                    AND rental.starts_on < ?
                    AND ? < rental.ends_on
              )
            ORDER BY car.id
            """,
            (ends_on, starts_on),
        )
        return [dict(row) for row in rows]
