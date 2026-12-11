import argparse
import re
import json
import sys
import os
from collections import Counter


def get_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--wordlist", required=True, help="Шлях до словника паролів")
    parser.add_argument(
        "--min-length", type=int, default=8, help="Мінімальна довжина надійного пароля"
    )
    parser.add_argument(
        "--top-masks", type=int, default=5, help="Кількість топових масок для виведення"
    )
    parser.add_argument(
        "--output-stats", required=True, help="Шлях для збереження JSON зі статистикою"
    )
    return parser.parse_args()


def read_passwords(file_path):
    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                yield line.strip("\r\n")
    except FileNotFoundError:
        print(f"[ERROR] Помилка: Файл словника не знайдено за шляхом '{file_path}'.")
        sys.exit(1)
    except PermissionError:
        print(
            f"[ERROR] Помилка: Відмовлено в доступі. Немає прав на читання файлу '{file_path}'."
        )
        sys.exit(1)
    except OSError as e:
        print(f"[ERROR] Системна помилка під час читання файлу '{file_path}': {e}")
        sys.exit(1)


def analyze_mask(password):
    if not password:
        return "Empty"

    tokens = re.findall(r"[a-z]+|[A-Z]+|[0-9]+|[^a-zA-Z0-9]+", password)
    mask = ""
    for token in tokens:
        if re.match(r"[a-z]", token):
            mask += "L"
        elif re.match(r"[A-Z]", token):
            mask += "U"
        elif re.match(r"[0-9]", token):
            mask += "d"
        else:
            mask += "s"
    return mask


def get_mask_name(mask):
    names = {
        "L": "All-Lowercase",
        "U": "All-Uppercase",
        "d": "All-Digits",
        "s": "All-Special",
        "Ld": "Lowercase-Digit",
        "ULd": "Upper-Lower-Digit",
        "ULds": "Complex (Upper-Lower-Digit-Special)",
        "Lds": "Lowercase-Digit-Special",
        "Ud": "Uppercase-Digit",
        "U": "Capitalized",
    }
    return names.get(mask, "Mixed-Pattern")


def main():
    args = get_args()
    print(f"[INFO] Processing dictionary file {args.wordlist} using generators...")

    total_passwords = 0
    weak_passwords = 0
    total_length = 0
    mask_counter = Counter()
    mask_examples = {}

    for password in read_passwords(args.wordlist):
        length = len(password)
        if length == 0:
            continue

        total_passwords += 1
        total_length += length
        if length < args.min_length:
            weak_passwords += 1

        mask = analyze_mask(password)
        mask_counter[mask] += 1
        if mask not in mask_examples:
            mask_examples[mask] = password

        if total_passwords % 50000 == 0:
            print(f"[INFO] Analyzed {total_passwords:,} passwords...")

    if total_passwords == 0:
        print("[WARNING] Словник порожній")
        return

    avg_length = total_length / total_passwords
    weak_pct = (weak_passwords / total_passwords) * 100
    print(f"[INFO] Analyzed {total_passwords} passwords.")
    print("\n=== Password Dictionary Audit Summary ===")
    print(f"Total Passwords     : {total_passwords:,}")
    print(f"Weak Passwords (<{args.min_length}) : {weak_passwords:,} ({weak_pct:.1f}%)")
    print(f"Average Length      : {avg_length:.1f} characters")

    print(f"\n=== Top-{args.top_masks} Password Masks ===")
    top_masks = mask_counter.most_common(args.top_masks)

    report_data = {
        "summary": {
            "total_passwords": total_passwords,
            "weak_passwords": weak_passwords,
            "weak_passwords_percent": round(weak_pct, 1),
            "average_length": round(avg_length, 1),
        },
        "top_masks": [],
    }

    for i, (mask, count) in enumerate(top_masks, 1):
        mask_pct = (count / total_passwords) * 100
        name = get_mask_name(mask)
        example = mask_examples[mask]
        print(f"{i}. {name} ({mask}) : {count:,} ({mask_pct:.1f}%) [e.g. {example}]")
        report_data["top_masks"].append(
            {
                "rank": i,
                "name": name,
                "mask": mask,
                "count": count,
                "percent": round(mask_pct, 1),
                "example": example,
            }
        )

    try:
        out_dir = os.path.dirname(args.output_stats)
        if out_dir:
            os.makedirs(out_dir, exist_ok=True)

        with open(args.output_stats, "w", encoding="utf-8") as f:
            json.dump(report_data, f, indent=4)
        print(f"\n[INFO] Dictionary statistics saved to {args.output_stats}")

    except PermissionError:
        print(
            f"\n[ERROR] Помилка: Відмовлено в доступі. Немає прав для запису у файл '{args.output_stats}' або створення папки."
        )
        sys.exit(1)
    except OSError as e:
        print(f"\n[ERROR] Системна помилка під час спроби збереження JSON-звіту: {e}")
        sys.exit(1)
