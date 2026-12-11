users = {
    "red_team_lead": {
        "role": "red_team",
        "clearance": 4,
        "department": "Red Team",
        "active": True,
    },
    "blue_team_analyst": {
        "role": "blue_team",
        "clearance": 3,
        "department": "Blue Team",
        "active": True,
    },
    "purple_team_coord": {
        "role": "purple_team",
        "clearance": 3,
        "department": "Purple Team",
        "active": True,
    },
    "student_intern": {
        "role": "student",
        "clearance": 1,
        "department": "Academia",
        "active": True,
    },
    "retired_expert": {
        "role": "retired",
        "clearance": 2,
        "department": "Emeritus",
        "active": False,
    },
}
resources = [
    ("attack_scenarios", 4),
    ("defense_playbooks", 3),
    ("exercise_plans", 3),
    ("research_papers", 1),
    ("exploit_tools", 4),
    ("student_resources", 1),
    ("simulation_results", 3),
    ("red_team_tools", 4),
    ("blue_team_reports", 3),
    ("public_research", 1),
]
security_levels = ("Academic", "Operational", "Tactical", "Strategic")
blocked_users = {"retired_expert", "academic_violator", "leaked_account"}

print("Список ресурсів: ")
for res_name, res_level in resources:
    sec_lvl_name = security_levels[res_level - 1]
    print(f"{res_name} - {sec_lvl_name}")

print("\nПеревірка доступів користувачів: ")
for user in users:
    for res_name, res_level in resources:
        if user not in users:
            status = "DENY (User not found)"
        elif user in blocked_users:
            status = "DENY (User is blocked)"
        elif not users[user]["active"]:
            status = "DENY (Account inactive)"
        elif users[user]["clearance"] >= res_level:
            status = "ALLOW"
        else:
            status = "DENY (Insufficient clearance)"

        print(f"user={user} resource={res_name} -> {status}")
    print()
