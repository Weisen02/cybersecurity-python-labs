import json
import sqlite3
from pathlib import Path
from labs.lab03.database import get_connection

BASE_DIR = Path(__file__).resolve().parent
SEED_FILE = BASE_DIR / "data" / "seed.json"


def seed_database():
    with open(SEED_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
    with get_connection() as conn:
        try:
            conn.executemany(
                "INSERT INTO categories (id, name) VALUES (?, ?)",
                [(cat["id"], cat["name"]) for cat in data["categories"]],
            )

            conn.executemany(
                "INSERT INTO records (code, title, category_id, value, status) VALUES (?, ?, ?, ?, ?)",
                [
                    (
                        rec["code"],
                        rec["title"],
                        rec["category_id"],
                        rec["value"],
                        rec["status"],
                    )
                    for rec in data["records"]
                ],
            )
            print("Базу даних успішно заповнено.")
        except sqlite3.IntegrityError as e:
            print(f"Помилка заповнення бази. Зміни скасовано. Деталі: {e}")


if __name__ == "__main__":
    seed_database()
