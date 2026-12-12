import pytest

from flask_template.models import router


@pytest.mark.parametrize(
    ("text", "category", "service"),
    [
        ("Спукана тръба, няма вода", "water", "vik"),
        ("Няма ток от сутринта в целия блок", "power", "erp"),
        ("Огромна дупка на пътя пред училището", "pothole", "obshtina"),
        ("Паднал клон върху колата", "branch", "obshtina"),
        ("Контейнерите са пълни, боклук навсякъде", "trash", "chistota"),
        ("Улицата е наводнена след дъжда", "flood", "obshtina"),
        ("Поледица на тротоара, хората се пързалят", "ice", "obshtina"),
        ("Неокосена трева в парка", "grass", "obshtina"),
        ("Тече вода от шахтата", "water", "vik"),
    ],
)
def test_bot_routes_to_the_right_service(text, category, service):
    result = router.guess(text)
    assert result["category"] == category
    assert result["service"] == service


def test_bot_says_which_words_decided():
    assert "тръба" in router.guess("спукана тръба")["words"]


def test_bot_returns_none_when_nothing_fits():
    assert router.guess("Здравейте, как сте?") is None
    assert router.guess("") is None
