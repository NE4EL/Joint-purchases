"""Транслитерация русского алфавита для англоязычного URL."""


def transliterate(value):
    """Перевести русские буквы в латиницу без внешней зависимости."""
    letters = "абвгдеёжзийклмнопрстуфхцчшщъыьэюя"
    latin = (
        "a b v g d e yo zh z i y k l m n o p r s t u f kh ts ch sh shch "
        "_ y _ e yu ya"
    ).split()
    mapping = dict(zip(letters, [x if x != "_" else "" for x in latin]))
    return "".join(mapping.get(char, char) for char in value.lower())
