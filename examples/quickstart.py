"""Try the bilingual shipping policy without passing private messages to a service."""

import json
from pathlib import Path

from token_guard import TokenGuard

policy = Path(__file__).with_name("shipping.json")
guard = TokenGuard(**json.loads(policy.read_text(encoding="utf-8")))
for message in ("Kargom şu an nerede?", "Where is my order and change my address", "Bugün hava nasıl?"):
    result = guard.check(message)
    print(f"{result.action:6}  {result.reason:15}  {message}")
