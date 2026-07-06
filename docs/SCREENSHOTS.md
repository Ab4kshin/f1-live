# Screenshot guide

The main `README.md` / `README.ru.md` reference the files below from
`docs/screenshots/`. Save your captures under those **exact names** and they
will show up in the README automatically — no other edits needed.

## How to capture good screenshots

- Use the Telegram **mobile app** (iOS or Android) with the Mini App open in
  its normal (non-fullscreen-debug) size — that's how real users will see it.
- Keep the **system status bar** in the shot if you like, or crop it out —
  just be consistent across all screenshots.
- Export as **PNG**, then compress with something like [TinyPNG](https://tinypng.com/)
  or `pngquant` — GitHub renders large images fine, but small files load faster.
- Don't resize/downscale manually — the README already displays every image
  at a fixed width (`width="230"`), so just drop in the original-resolution PNG.
- Turn `USE_MOCK_LIVE=true` (`./f1live.sh mock on`) before capturing the Live
  tab screenshots — that gives you a full grid, a moving track map, and
  positions without waiting for a real session.

## Shot list

| # | File name | What to capture |
|---|---|---|
| 1 | `bot-onboarding.png` | The bot's `/start` flow — language picker or the timezone/reminders step |
| 2 | `bot-main-menu.png` | The bot's main message with the **Open App** button after onboarding |
| 3 | `app-next-race.png` | The Mini App's home/"next race" tab, showing the countdown and session schedule |
| 4 | `app-live-map.png` | The **Live** tab with the animated track map and driver dots visible (mock mode) |
| 5 | `app-live-positions.png` | The **Live** tab scrolled to the positions/gaps list |
| 6 | `app-results.png` | The **Results** tab with a finished race's classification |
| 7 | `app-standings.png` | The **Standings** tab (drivers or constructors championship) |
| 8 | `bot-settings.png` | The bot's `/settings` screen with reminder toggles |
| 9 | `bot-reminder.png` | A push notification received from the bot (e.g. via `/testnotify`) |

If you'd rather ship fewer images, the three most important ones for a first
impression are **#3 (next race)**, **#4 (live map)**, and **#6 (results)**.
