"""Read optional local settings from .env without executing shell syntax."""
import os
from django.views.decorators.debug import sensitive_variables


@sensitive_variables()
def geoapify_key(path, environment=None):
    return env_value(path, 'GEOAPIFY_API_KEY', environment)


@sensitive_variables()
def env_value(path, setting, environment=None, default=''):
    """Return a setting from the environment, else from the .env file at path."""
    environment = os.environ if environment is None else environment
    if setting in environment:
        return environment[setting].strip()
    if not path.is_file():
        return default
    for line in path.read_text(encoding='utf-8-sig').splitlines():
        name, separator, value = line.strip().partition('=')
        if separator and name.strip() == setting:
            value = value.strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in ('"', "'"):
                value = value[1:-1]
            return value.strip()
    return default
