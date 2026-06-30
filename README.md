# BABYCORP Telegram Bot

Python/aiogram bot with a small optional web page for creating hosted bot copies by
Telegram bot token.

## Bot features

- RU/EN language selection.
- Profile with balance, Premium status, referrals, and daily bonus.
- Photo/video viewing for internal currency.
- Premium mode with free views and category access.
- Referral links with balance rewards.
- User content submissions with admin moderation.
- Admin stats and text broadcast.
- SQLite storage.

## Environment

Copy `.env.example` to `.env` and fill the required values:

```env
BOT_TOKEN=your-bot-token
GROUP_ID=-1001234567890
ADMIN_IDS=123456789,987654321
```

Optional settings:

```env
CATEGORIES=1:Soft,2:Classic,3:Premium
TOPUP_PRICES=100:199,250:399,500:699,1000:1299
PREMIUM_DAYS=7,14,30
BOT_DB_PATH=db/bot.sqlite3
```

## Run the main bot

```bash
python3 -m bot.main
```

## Run the bot factory site

The factory site is the page where a user can paste a token from
[@BotFather](https://t.me/BotFather), create a personal bot, and be redirected to
that bot immediately after creation.

```bash
python3 -m web.factory
```

Default URL:

```text
http://0.0.0.0:8080
```

Optional factory settings:

```env
BOT_FACTORY_HOST=0.0.0.0
BOT_FACTORY_PORT=8080
BOT_FACTORY_REDIRECT_DELAY_MS=700
BOT_FACTORY_DEMO_BOT_URL=https://t.me/your_demo_bot
```

### Creation flow

1. The user opens the site.
2. The user pastes a Telegram bot token from `@BotFather`.
3. The site calls Telegram `getMe` to validate the token and get the bot username.
4. The server starts a separate process:

   ```bash
   python3 -m bot.main
   ```

   with `BOT_TOKEN` set to the submitted token.

5. The API returns:

   ```json
   {
     "ok": true,
     "username": "example_bot",
     "bot_url": "https://t.me/example_bot",
     "redirect_delay_ms": 700
   }
   ```

6. The browser shows a short success message and redirects the user to:

   ```text
   https://t.me/example_bot
   ```

### API example

```bash
curl -X POST http://localhost:8080/api/bots \
  -H "Content-Type: application/json" \
  -d '{"token":"123456789:ABCdef..."}'
```

### Runtime notes

- Every created bot is launched as a separate local process.
- Created bot logs are written to `logs/bot-factory/<username>.log`.
- If `BOT_DB_PATH` is not set, created bots use separate SQLite files under
  `db/instances/<username>.sqlite3`.
- The in-memory process registry is reset when the factory server restarts.
- For production usage, run the factory behind HTTPS and restrict who can submit
  tokens.
