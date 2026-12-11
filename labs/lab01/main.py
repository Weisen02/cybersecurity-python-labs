import os
import runpy


def run_task(task_filename):
    current_dir = os.path.dirname(os.path.abspath(__file__))
    task_path = os.path.join(current_dir, task_filename)

    runpy.run_path(task_path, run_name="__main__")


def main():
    while True:
        choice = input("\nОберіть номер завдання для запуску (1-3): ").strip()
        if choice == "1":
            run_task("task1.py")
        elif choice == "2":
            run_task("task2.py")
        elif choice == "3":
            run_task("task3.py")
        else:
            print("\nНекоректний вибір. Введіть число від 1 до 3.\n")


if __name__ == "__main__":
    main()
