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

# Phones for the red "Обади се" button (checked on the services' official sites,
# December 2026). "tel" is what the phone dials, "display" is what people read.
PHONES = {
    # Оперативен дежурен към Община град Добрич, денонощно (dobrich.bg)
    "obshtina": {"display": "058 602 724", "tel": "+35958602724"},
    # Дежурен диспечер за аварии (vikdobrich.bg)
    "vik": {"display": "0889 100 948", "tel": "+359889100948"},
    # Денонощен телефон за аварии (energo-pro.bg)
    "erp": {"display": "0700 161 61", "tel": "070016161"},
    # "Зелен" телефон на Община Добрич за сигнали за околната среда (dobrich.bg)
    "chistota": {"display": "058 604 573", "tel": "+35958604573"},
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
    "branch": {
        "label": "Паднал клон / дърво",
        "kind": "urgent",
        "service": "obshtina",
    },
    "pothole": {"label": "Дупка на пътя", "kind": "inquiry", "service": "obshtina"},
    "trash": {"label": "Несъбран боклук", "kind": "inquiry", "service": "chistota"},
    "grass": {"label": "Неокосена трева", "kind": "inquiry", "service": "obshtina"},
}

KINDS = {"urgent": "Спешен сигнал", "inquiry": "Запитване"}

STATUSES = {
    "waiting": "Чака",
    "accepted": "Приет",
    "resolved": "Решен",
    "rejected": "Отхвърлен",  # fake or wrong: hidden from the public lists and map
}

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
