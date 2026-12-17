"""One trusted browser origin pair per isolated local engine."""

import os

INSTANCE = int(os.environ.get("NOHA_INSTANCE", "0"))
if not 0 <= INSTANCE <= 99:
    raise ValueError("Choose a Noha instance from 0 to 99")
WEB_PORT = int(os.getenv("NOHA_PORT", str(3000 + INSTANCE)))
ENGINE_PORT = int(os.getenv("NOHA_ENGINE_PORT", str(8787 + INSTANCE)))
ORIGIN = f"http://localhost:{WEB_PORT}"
WEB = f"http://127.0.0.1:{WEB_PORT}"
API = f"http://127.0.0.1:{ENGINE_PORT}"
ORIGINS = [ORIGIN, WEB]
