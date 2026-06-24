# Local machine settings

from .development import *

# Example: Enable debugging toolbar in local development
INSTALLED_APPS += ['debug_toolbar']
MIDDLEWARE += ['debug_toolbar.middleware.DebugToolbarMiddleware']
# Example of enabling Django debug toolbar configuration
INTERNAL_IPS = [
    '127.0.0.1',  # Required for debug toolbar to work
]