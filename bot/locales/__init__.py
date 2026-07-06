from .en import EN
from .ru import RU

LOCALES = {"en": EN, "ru": RU}


def t(lang: str, key: str, **kwargs) -> str:
    data = LOCALES.get(lang, EN)
    text = data.get(key, EN.get(key, key))
    if kwargs:
        try:
            return text.format(**kwargs)
        except (KeyError, IndexError):
            return text
    return text
