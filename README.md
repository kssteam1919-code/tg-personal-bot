# Personal Telegram test-message controller

A private controller bot for sending test messages only to your own Telegram chat through worker bots that you control.

## How it works

- Send `/start` to the main controller bot.
- Send a number from 1 to 500.
- Worker bots send the test text to the one configured owner chat, one message per second.
- Send `/stop` to cancel an active run.

The bot only accepts commands from `OWNER_CHAT_ID`, and the recipient is fixed to that same ID. It does not accept arbitrary recipient IDs or broadcast to groups/users.

## Important Telegram setup

1. Create a main bot and one or more worker bots with [@BotFather](https://t.me/BotFather).
2. Open a private chat with each worker bot and press Start once. Telegram bots generally cannot initiate a private conversation until the user has started them.
3. Get your numeric Telegram user ID from a trusted ID utility bot.
4. Keep all bot tokens private. Never commit your real `.env` file or paste tokens into chat.

## Run locally

Python 3.10+ is recommended.

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
cp .env.example .env
```

Fill in `.env`, then run:

```bash
python bot.py
```

## Hosting

Deploy as a persistent Python worker/background process with the start command:

```bash
python bot.py
```

Add the variables from `.env.example` in the host's secret/environment-variable settings. Do not upload `.env`.

## Run settings and safeguards

- Maximum 500 messages per run.
- One-second interval between messages.
- One active run at a time.
- Fixed recipient: `OWNER_CHAT_ID` only.
- `/stop` cancels the active run.

Telegram may apply its own rate limits, so delivery can be delayed or rejected. Do not use the project to send unsolicited messages to other people.
