"""Passes one hook to the connector. Claude Code starts it for SessionStart, which cannot call an address by itself.

It uses only the standard library, says nothing and always succeeds, so that the agent never notices when we are not there.
"""

import http.client
import os
import sys

try:
    connection = http.client.HTTPConnection("127.0.0.1", int(sys.argv[1]), timeout=2)
    connection.request("POST", "/hook", sys.stdin.buffer.read(), {"Authorization": "Bearer " + os.environ.get("PUPPET_HOOK_TOKEN", "")})
    connection.getresponse().read()
except Exception:
    pass
