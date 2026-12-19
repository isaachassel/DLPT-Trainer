"""Entry point for the account-enabled learner portal."""
import os
import sys

if __name__ == "__main__":
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "portal.settings")
    from django.core.management import execute_from_command_line
    execute_from_command_line(sys.argv)
