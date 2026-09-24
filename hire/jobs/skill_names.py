import unicodedata


def normalize_skill_name(name):
    return ' '.join(unicodedata.normalize('NFC', name).split())


def skill_name_key(name):
    return normalize_skill_name(name).casefold()
