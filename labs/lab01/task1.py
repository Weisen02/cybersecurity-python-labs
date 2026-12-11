import random

passwords = [
    "InfoS3c@2023",
    "simple123",
    "Def3ns3@Key",
    "public",
    "Encrypt3d#Pass",
    "basic123",
    "Secur3@Analysis",
    "temp123",
    "Pr0t3ct@Data",
    "default",
]
criteria = {
    "min_length": 8,
    "require_digits": True,
    "require_upper": True,
    "require_special": True,
}
forbidden_passwords = {"simple123", "public", "basic123", "temp123", "default", "guest"}

for i in range(3):
    random_index = random.randint(0, len(passwords) - 1)
    passwords.append(passwords[random_index])


def password_checker(pwd):
    status = ""
    has_digit = any(i.isdigit() for i in pwd)
    has_upper = any(i.isupper() for i in pwd)
    has_lower = any(i.islower() for i in pwd)
    has_special = any(not i.isalnum() for i in pwd)
    types_count = has_digit + has_upper + has_lower + has_special
    all_secure = has_digit and has_upper and has_special
    if pwd in forbidden_passwords or len(pwd) < criteria["min_length"]:
        status = "Заборонений"
    elif (
        all_secure
        and len(pwd) >= criteria["min_length"] + 4
        and passwords.count(pwd) == 1
    ):
        status = "Дуже сильний"
    elif all_secure and len(pwd) < criteria["min_length"] + 4:
        status = "Сильний"

    elif types_count > 1:
        status = "Середній"

    else:
        status = "Слабкий"
    return status


print(f"{'Пароль':<20} | {'Надійність'}")
for i in passwords:
    print(f"{i:<20} |{password_checker(i)}")
