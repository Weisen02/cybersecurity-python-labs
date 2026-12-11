import csv
import hashlib
import json
import os
from datetime import datetime

from shared.student import VARIANT_NUMBER

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(CURRENT_DIR, "data")
os.makedirs(DATA_DIR, exist_ok=True)
USERS_CSV = os.path.join(DATA_DIR, "users.csv")
LOG_JSON = os.path.join(DATA_DIR, "log.json")
users_db = []
PERSONAL_SALT = str(VARIANT_NUMBER).rjust(5, "0")
MIN_LENGTH = 9


class ValidationError(Exception):
    pass


def generate_hash(password: str, salt: str = "00000") -> str:
    if not password or not salt:
        raise ValueError("Пароль або сіль не можуть бути порожніми.")
    if len(password) < MIN_LENGTH:
        raise ValidationError("Пароль занадто короткий.")
    return hashlib.blake2s((password + salt).encode("utf-8")).hexdigest()


def log_event(func):
    def wrapper(username, password, *args, **kwargs):
        status = "failure"
        try:
            result = func(username, password, *args, **kwargs)
            if result:
                status = "success"
            return result
        except Exception:
            raise
        finally:
            log_entry = {
                "event": "login",
                "user": username,
                "result": status,
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "args": args,
                "kwargs": kwargs,
            }
            try:
                with open(f"{DATA_DIR}/log.json", "a", encoding="utf-8") as f:
                    f.write(json.dumps(log_entry, ensure_ascii=False) + "\n")
            except FileNotFoundError as e:
                print(f"Файл не знайдено: {e}")
            except PermissionError as e:
                print(f"Відмовлено в доступі: {e}")
            except IOError as e:
                print(f"Помилка IO: {e}")

    return wrapper


def create_user(username, password):
    hash_value = generate_hash(password, PERSONAL_SALT)
    return username, hash_value


def create_users(users_list):
    try:
        with open(f"{DATA_DIR}/users.csv", "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            for user, password in users_list:
                try:
                    writer.writerow(create_user(user, password))
                except (ValueError, ValidationError) as e:
                    print(f"Пропущено {user}: {e}")
    except FileNotFoundError as e:
        print(f"Файл не знайдено: {e}")
    except PermissionError as e:
        print(f" Відмовлено в доступі: {e}")
    except IOError as e:
        print(f"Помилка IO: {e}")


def load_db():
    try:
        with open(f"{DATA_DIR}/users.csv", "r", encoding="utf-8") as f:
            users_db.extend(list(csv.reader(f)))

        print(f"{'Логін':<15} | {'Хеш'}")
        for user, hash in users_db:
            print(f"{user:<15} | {hash}")
    except FileNotFoundError as e:
        print(f"Файл не знайдено: {e}")
    except PermissionError as e:
        print(f"Відмовлено в доступі: {e}")
    except IOError as e:
        print(f"Помилка IO: {e}")


@log_event
def login(username: str, password: str) -> bool:
    try:
        if not username or not password:
            raise ValueError("Порожні дані для входу")

        target_hash = generate_hash(password, PERSONAL_SALT)
        return any(user == username and hash == target_hash for user, hash in users_db)
    except (ValueError, ValidationError) as e:
        print(f"Помилка даних: {e}")
        return False


def main():
    print("Запис в базу даних:")
    users_to_register = (
        ("admin", "SuperSecure123"),
        ("user_john", "JohnPass2023"),
        ("maria_dev", "MariaDevPass!"),
        ("guest", "guest1234"),
        ("tester", ""),
        ("hacker1", "12345678"),
        ("student", "StudentPass"),
        ("director", "DirPassword99"),
        ("manager", "ManagerSecure"),
        ("invalid_user", "123"),
    )

    create_users(users_to_register)
    load_db()
    print("\nПеревірка входу для всіх користувачів")
    for user, password in users_to_register:
        result = login(user, password)
        print(f"{user:<15} | Вхід: {'Успішно' if result else 'Відмовлено'}")


if __name__ == "__main__":
    main()
