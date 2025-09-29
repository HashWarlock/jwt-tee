#!/usr/bin/env python3
"""
Monkey patch to fix requests-unixsocket compatibility with requests 2.31.0
"""

import requests_unixsocket

# Save the original request method
_original_request = requests_unixsocket.Session.request

def patched_request(self, *args, **kwargs):
    """
    Wrapper that removes the 'chunked' parameter if present
    to maintain compatibility with older requests-unixsocket
    """
    # Remove the 'chunked' parameter if it exists
    kwargs.pop('chunked', None)

    # Call the original method
    return _original_request(self, *args, **kwargs)

# Apply the monkey patch
requests_unixsocket.Session.request = patched_request