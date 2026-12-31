#!/usr/bin/env python
"""Django command-line utility for administrative tasks in the Knowvia project."""

import os
import sys


def main():
    """Set the default Django settings module and run the requested CLI command."""
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Make sure your virtual environment is activated "
            "and dependencies from requirements.txt are installed."
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
