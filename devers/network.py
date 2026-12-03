"""Shared HTTPS transport with system and bundled CA certificates."""
import ssl
import urllib.request
from functools import lru_cache

import certifi


@lru_cache(maxsize=1)
def ssl_context():
    # Keep OS trust roots (including enterprise roots), then add Mozilla CAs.
    context = ssl.create_default_context()
    context.load_verify_locations(cafile=certifi.where())
    return context


def secure_urlopen(request, *, timeout=20):
    """Open URLs without bypassing certificate or hostname verification."""
    return urllib.request.urlopen(request, timeout=timeout, context=ssl_context())
