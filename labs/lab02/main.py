import sys
import time
from datetime import timedelta
from labs.lab02.task1 import (
    User,
    Admin,
    Session,
    AuditLog,
    UserAccount,
    SESSION_TIMEOUT_SEC,
)

from labs.lab02 import task2


def demo():
    print("Демонстрація:")
    admin_user = Admin(
        username="admin", email="admin@gmail.com", permissions=["read_logs"]
    )
    admin_user.set_password("Admin123")
    audit = AuditLog()
    account = UserAccount(user=admin_user, audit_log=audit)
    print("Створення Admin:", admin_user)
    print("\nДемонстрація адміністраторських прав:")
    print("Поточні права:", account["user"].permissions)
    account["user"].grant_permission("delete_users")
    print("Права після grant_permission:", account["user"].permissions)
    print("\nДемонстрація валідації email:")
    try:
        print("Спроба встановити некоректний email (123bad@com):")
        account["user"].email = "123bad@com"
    except ValueError as e:
        print("Очікувана помилка:", e)

    print("Встановлення коректного email (new_admin@gmail.com)")
    account["user"].email = "new_admin@gmail.com"
    print("Поточний email:", account["user"].email)

    print("\nДемонстрація успішного і невдалого входу:")
    print("Спроба 1: Не правильний пароль(wrongpassword):")
    success = account.login("admin", "wrongpassword", "192.168.1.10")
    print(f"Результат входу: {success}, Авторизовано: {account.is_authenticated()}")
    print("Спроба 2: правильний пароль...")
    success = account.login("admin", "Admin123", "192.168.1.10")
    print(f"Результат вхожу: {success}, Авторизовано: {account.is_authenticated()}")

    print("\nДемонстрація завершення сеансу за таймаутом:")
    print("Перевірка is_authenticated():", account.is_authenticated())
    print("Імітація відсутністі активності")
    account["session"].last_activity -= timedelta(seconds=SESSION_TIMEOUT_SEC + 1)
    print("Перевірка is_authenticated() після таймауту:", account.is_authenticated())

    print("\nДемонстрація виходу з системи:")
    account.logout()
    print("Сесія після logout:", account["session"])

    print("\nДемонстрація __setitem__ і __getitem__")
    print('account["session"] = "123"')
    try:
        account["session"] = "123"
    except TypeError as e:
        print("Очікувана помилка (TypeError):", e)

    print("Спроба print(account['password'])")
    try:
        print(account["password"])
    except KeyError as e:
        print("Очікувана помилка (KeyError):", e)

    print("\nДемонстрація AuditLog")
    account["audit_log"].show_all()


if __name__ == "__main__":
    if len(sys.argv) > 1:
        command = sys.argv[1]

        if command == "demo":
            demo()

        elif command == "analyze":
            sys.argv.pop(1)

            task2.main()

        else:
            print(f"Невідома команда: {command}")
            print("Доступні команди: task1, task2")
