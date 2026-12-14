# /gads notify

**Usage:** `/gads notify --setup --token T --chat-id C | --discover-chat-id --token T | --test | --send TEXT | --status`

Runs `scripts/gads_notify.py`. The PostToolUse hook at
`hooks/notify_telegram.py` reuses this module to send a single
Telegram message whenever a `gads_audit.py` invocation surfaces
critical findings.

Setup flow:

1. Create a bot in @BotFather, save the token.
2. Send the bot any message from the target chat (1:1 or group).
3. `python scripts/gads_notify.py --discover-chat-id --token <TOKEN>`
   lists every chat that has spoken to the bot.
4. `python scripts/gads_notify.py --setup --token <TOKEN> --chat-id <ID>`
5. `python scripts/gads_notify.py --test` to confirm.

Treat redacted failures as unavailable evidence, not an empty or healthy result.
See docs/REPORTING.md for error categories. Never retry a write automatically.
