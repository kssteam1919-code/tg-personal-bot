# Personal Telegram test-message controller

A small private controller bot for sending a **limited number of test messages to your own Telegram chat** through worker bots that you control.

## How it works

- You send `/start` to the main controller bot.
- Send a number from 1 to 20.
- Worker bots send the test text to the one configured owner chat, one message every 5 seconds by default.
- Send `/stop` to cancel an active run.

The bot only accepts commands from `OWNER_CHAT_ID`, and the recipient is fixed to that same ID. It does not accept arbitrary recipient IDs or broadcast to groups/users.

## Important Telegram setup

1. Create a main bot and one or more worker bots with [@BotFather](https://t.me/BotFather).
2. Open a private chat with **each** worker bot and press Start once. Telegram bots generally cannot initiate a private conversation until the user has started them.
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

Free hosting plans can sleep, restart, or change their limits; a polling bot needs a continuously running worker. Check the host's current free-tier rules before relying on it.

## Safety limits

- Maximum 20 messages per run.
- Minimum 3-second interval.
- One active run at a time.
- Fixed recipient: `OWNER_CHAT_ID`.
- `/stop` cancels the active run.

These limits are deliberate. Do not use the project to send unsolicited messages to other people.
