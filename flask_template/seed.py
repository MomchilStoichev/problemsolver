"""Sample data, so every page looks real while you build and design it.

Run with `uv run flask --app flask_template seed-db` (after `init-db`).
Add a few rows for every new feature here, using the model functions.

Demo accounts (password for all: demo1234):
    obshtina@dobrichalert.bg  staff, Община Добрич (sees every report)
    vik@dobrichalert.bg       staff, ВиК Добрич
    erp@dobrichalert.bg       staff, Електроразпределение Север
    chistota@dobrichalert.bg  staff, Сметосъбиране
    maria@example.com         resident (email already confirmed)

The places and points on the map are made up for the demo.
"""

from datetime import UTC, datetime, timedelta

import click
from flask.cli import with_appcontext

from .models import reports, users, votes

PASSWORD = "demo1234"

STAFF = [
    ("Иван Петров", "obshtina@dobrichalert.bg", "obshtina"),
    ("Галя Иванова", "vik@dobrichalert.bg", "vik"),
    ("Николай Стоянов", "erp@dobrichalert.bg", "erp"),
    ("Росица Димова", "chistota@dobrichalert.bg", "chistota"),
]

RESIDENTS = [
    ("Мария Георгиева", "maria@example.com"),
    ("Петър Колев", "petar@example.com"),
    ("Елена Тодорова", "elena@example.com"),
    ("Стефан Маринов", "stefan@example.com"),
    ("Десислава Николова", "desi@example.com"),
]

# (resident index, category, address, neighbourhood, lat, lng, days ago,
#  description, status, staff note, votes)
REPORTS = [
    (
        0,
        "water",
        "до бл. 21",
        "Добротица",
        43.5500,
        27.8300,
        0,
        "От сутринта няма вода в целия блок. На горните етажи няма и налягане.",
        "accepted",
        "Аварийният екип е на място. Очаквано време за възстановяване: 18:00.",
        4,
    ),
    (
        1,
        "water",
        "ул. „Оборище“, до кръстовището",
        "Център",
        43.5689,
        27.8241,
        1,
        "Спукана тръба, водата тече по улицата вече няколко часа.",
        "waiting",
        None,
        3,
    ),
    (
        2,
        "pothole",
        "ул. „Генерал Столетов“",
        "Център",
        43.5713,
        27.8302,
        40,
        "Огромни дупки по цялата улица. При дъжд всичко е в кал и вода.",
        "waiting",
        None,
        5,
    ),
    (
        3,
        "flood",
        "главната улица",
        "Рилци",
        43.5985,
        27.8318,
        6,
        "След дъжда улицата е наводнена, канализацията не поема водата.",
        "accepted",
        "Сигналът е предаден на ВиК и пътното управление.",
        4,
    ),
    (
        4,
        "power",
        "бул. „25-ти септември“, до бл. 5",
        "Дружба",
        43.5666,
        27.8520,
        0,
        "Няма ток в три блока от около 40 минути.",
        "waiting",
        None,
        2,
    ),
    (
        0,
        "trash",
        "до контейнерите на бл. 14",
        "Север",
        43.5760,
        27.8200,
        3,
        "Контейнерите не са изпразвани от събота, боклукът е на земята.",
        "waiting",
        None,
        3,
    ),
    (
        1,
        "grass",
        "детската площадка",
        "Изгрев",
        43.5860,
        27.8520,
        12,
        "Тревата на площадката е до коленете, децата не могат да играят.",
        "resolved",
        "Площадката е окосена.",
        1,
    ),
    (
        2,
        "ice",
        "стълбите към парк „Свети Георги“",
        "Добротица",
        43.5470,
        27.8250,
        2,
        "Стълбите са заледени, вече има паднали хора.",
        "resolved",
        "Стълбите са опесъчени.",
        2,
    ),
    (
        3,
        "pothole",
        "ул. „Калиакра“",
        "Център",
        43.5652,
        27.8279,
        20,
        "Дълбока дупка в средата на платното, колите я заобикалят в насрещното.",
        "accepted",
        "Включена е в графика за ремонт за следващата седмица.",
        2,
    ),
    (
        4,
        "trash",
        "пазара",
        "Христо Ботев",
        43.5780,
        27.8460,
        1,
        "Препълнени кофи и разпилян боклук около пазара.",
        "waiting",
        None,
        1,
    ),
    (
        0,
        "water",
        "улицата до училището",
        "Дружба",
        43.5580,
        27.8480,
        9,
        "Водата е мътна и мирише странно.",
        "resolved",
        "Пробите са взети, водата отново е годна за пиене.",
        3,
    ),
    (
        1,
        "pothole",
        "вътрешната улица",
        "Строител",
        43.5810,
        27.8510,
        60,
        "Улицата не е асфалтирана от години, само дупки и прах.",
        "waiting",
        None,
        4,
    ),
]


def seed():
    for name, email, service in STAFF:
        users.create_staff(name, email, PASSWORD, service)
    resident_ids = []
    for name, email in RESIDENTS:
        user_id = users.create(name, email, PASSWORD)
        users.confirm_email(user_id, users.get_by_id(user_id)["verify_code"])
        resident_ids.append(user_id)

    now = datetime.now(UTC)  # the database keeps times in UTC
    for row in REPORTS:
        who, category, address, hood, lat, lng, days, text, status, note, n = row
        created = (now - timedelta(days=days, hours=2)).strftime("%Y-%m-%d %H:%M:%S")
        report_id = reports.create(
            resident_ids[who],
            category,
            text,
            address,
            hood,
            lat,
            lng,
            created_at=created,
        )
        if status != "waiting":
            reports.update_status(report_id, status, note)
        for voter in resident_ids[:n]:
            if voter != resident_ids[who]:
                votes.add(report_id, voter)


@click.command("seed-db")
@with_appcontext
def seed_db_command():
    """Fill the database with sample data."""
    seed()
    click.echo("Added sample data.")
    click.echo(f"Demo staff: obshtina@dobrichalert.bg / {PASSWORD}")
    click.echo(f"Demo resident: maria@example.com / {PASSWORD}")


def init_app(app):
    app.cli.add_command(seed_db_command)
