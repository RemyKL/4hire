"""Read the single optional local API credential without executing shell syntax."""
import os
from django.views.decorators.debug import sensitive_variables


@sensitive_variables()
def geoapify_key(path, environment=None):
    environment = os.environ if environment is None else environment
    if 'GEOAPIFY_API_KEY' in environment:
        return environment['GEOAPIFY_API_KEY'].strip()
    if not path.is_file():
        return ''
    for line in path.read_text(encoding='utf-8-sig').splitlines():
        name, separator, value = line.strip().partition('=')
        if separator and name.strip() == 'GEOAPIFY_API_KEY':
            value = value.strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in ('"', "'"):
                value = value[1:-1]
            return value.strip()
    return ''
