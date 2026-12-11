import sqlite3
from typing import List, Dict, Any, Optional
from labs.lab03.database import get_connection


def dict_factory(cursor, row):
    fields = [column[0] for column in cursor.description]
    return {key: value for key, value in zip(fields, row)}


def get_categories() -> List[Dict[str, Any]]:
    with get_connection() as conn:
        conn.row_factory = dict_factory
        return conn.execute("SELECT * FROM categories ORDER BY id ASC").fetchall()


def create_category(name: str) -> Dict[str, Any]:
    with get_connection() as conn:
        conn.row_factory = dict_factory
        cursor = conn.cursor()
        cursor.execute("INSERT INTO categories (name) VALUES (?)", (name,))
        category_id = cursor.lastrowid
        return conn.execute(
            "SELECT * FROM categories WHERE id = ?", (category_id,)
        ).fetchone()


def delete_category(category_id: int) -> bool:
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM categories WHERE id = ?", (category_id,))
        return cursor.rowcount > 0


def get_record(record_id: int) -> Optional[Dict[str, Any]]:
    with get_connection() as conn:
        conn.row_factory = dict_factory
        query = """
            SELECT r.*, c.name as category_name 
            FROM records r 
            JOIN categories c ON r.category_id = c.id 
            WHERE r.id = ?
        """
        return conn.execute(query, (record_id,)).fetchone()


def create_record(record_data: Dict[str, Any]) -> Dict[str, Any]:
    with get_connection() as conn:
        conn.row_factory = dict_factory
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO records (code, title, category_id, value, status) VALUES (?, ?, ?, ?, ?)",
            (
                record_data["code"],
                record_data["title"],
                record_data["category_id"],
                record_data["value"],
                record_data["status"],
            ),
        )
        record_id = cursor.lastrowid
    return get_record(record_id)


def update_record(
    record_id: int, record_data: Dict[str, Any]
) -> Optional[Dict[str, Any]]:
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            UPDATE records 
            SET code = ?, title = ?, category_id = ?, value = ?, status = ?
            WHERE id = ?
            """,
            (
                record_data["code"],
                record_data["title"],
                record_data["category_id"],
                record_data["value"],
                record_data["status"],
                record_id,
            ),
        )
        if cursor.rowcount == 0:
            return None
    return get_record(record_id)


def delete_record(record_id: int) -> bool:
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM records WHERE id = ?", (record_id,))
        return cursor.rowcount > 0


def get_records(
    category_id: int = None,
    status: str = None,
    min_value: float = None,
    q: str = None,
    limit: int = 20,
    offset: int = 0,
) -> List[Dict[str, Any]]:
    with get_connection() as conn:
        conn.row_factory = dict_factory

        query = "SELECT r.*, c.name as category_name FROM records r JOIN categories c ON r.category_id = c.id WHERE 1=1"
        params = []

        if category_id is not None:
            query += " AND r.category_id = ?"
            params.append(category_id)
        if status is not None:
            query += " AND r.status = ?"
            params.append(status)
        if min_value is not None:
            query += " AND r.value >= ?"
            params.append(min_value)
        if q is not None:
            query += " AND instr(r.title, ?) > 0"
            params.append(q)

        query += " ORDER BY r.id ASC LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        return conn.execute(query, params).fetchall()


def bulk_create_records(records_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    created_records = []
    with get_connection() as conn:
        conn.row_factory = dict_factory
        cursor = conn.cursor()
        for data in records_data:
            cursor.execute(
                "INSERT INTO records (code, title, category_id, value, status) VALUES (?, ?, ?, ?, ?)",
                (
                    data["code"],
                    data["title"],
                    data["category_id"],
                    data["value"],
                    data["status"],
                ),
            )
            created_records.append(cursor.lastrowid)

        placeholders = ",".join("?" * len(created_records))
        query = f"""
            SELECT r.*, c.name as category_name 
            FROM records r 
            JOIN categories c ON r.category_id = c.id 
            WHERE r.id IN ({placeholders})
        """
        return conn.execute(query, created_records).fetchall()
