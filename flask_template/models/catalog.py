"""Fixed lists the whole app uses: problem types, services, statuses, neighbourhoods.

Plain data, no SQL. Change a label here and it changes everywhere.
"""

# Who is responsible for a problem.
SERVICES = {
    "obshtina": "Община Добрич",
    "vik": "ВиК Добрич",
    "erp": "Електроразпределение Север",
    "chistota": "Сметосъбиране",
}

# kind: "urgent" = спешен сигнал (авария), "inquiry" = запитване (неспешен проблем).
CATEGORIES = {
    "water": {"label": "Няма вода / спукана тръба", "kind": "urgent", "service": "vik"},
    "power": {"label": "Спрян ток", "kind": "urgent", "service": "erp"},
    "flood": {
        "label": "Наводнение / силни валежи",
        "kind": "urgent",
        "service": "obshtina",
    },
    "ice": {"label": "Заледяване", "kind": "urgent", "service": "obshtina"},
    "pothole": {"label": "Дупка на пътя", "kind": "inquiry", "service": "obshtina"},
    "trash": {"label": "Несъбран боклук", "kind": "inquiry", "service": "chistota"},
    "grass": {"label": "Неокосена трева", "kind": "inquiry", "service": "obshtina"},
}

KINDS = {"urgent": "Спешен сигнал", "inquiry": "Запитване"}

STATUSES = {"waiting": "Чака", "accepted": "Приет", "resolved": "Решен"}

NEIGHBORHOODS = [
    "Център",
    "Добротица",
    "Дружба",
    "Балик",
    "Изгрев",
    "Запад",
    "Иглика",
    "Христо Ботев",
    "Строител",
    "Рилци",
    "Русевци",
    "Друг",
]

# The middle of Dobrich, where maps start.
CITY_CENTER = (43.5675, 27.8275)


def categories_for(kind):
    """Return {key: category} for one kind ("urgent" or "inquiry")."""
    return {k: c for k, c in CATEGORIES.items() if c["kind"] == kind}
