# 🤖 SentinelOne

A custom-built moderation and utility bot tailored for the **Markaroni YouTube Channel Discord Server**. It helps keep the server safe, organized, and interactive, offering tools for message reporting, moderation actions, logging, and more.

---

## ✨ Features

* 🔨 **Message Reporting System**
  Right-click a message → **Apps** → **Report message**, type a reason, and the report (with the message text and a link) goes to the moderator log channel. Reacting with 🆘 still works, but those reports only include a link to the message.

* ⚡ **Slash Commands**
  `/punish`, `/release`, `/sybau`, `/points`, `/clearpoints`, `/deduct`, `/leaderboard`, `/senti`, `/roast`, `/roastlist`. Moderator commands only show up for members with Manage Messages. Every command also works by mentioning the bot, e.g. `@SentinelOne points @user`.

* 🧹 **Mute Point System**
  Advisory warnings, mute points with escalating timeouts, a ban vote at 15 MP, and points that expire after 20 days.

* 🔐 **No Privileged Intents**
  The bot doesn't need Message Content, Server Members or Presence, so there is nothing to apply for in the Developer Portal.

* 🛡️ **Secure and Role-Sensitive**
  Designed to only allow authorized users (like moderators) to perform sensitive actions.

* 🧾 **Detailed Logs**
  All moderation events and reports are logged into a specified channel to maintain transparency and records.

---

## ⚙️ Setup Instructions

### Requirements

* Python 3.10+
* `discord.py` v2.3+
* A bot token from the [Discord Developer Portal](https://discord.com/developers/applications)

### Installation

```bash
git clone https://github.com/YOUR_USERNAME/SentinelOne.git
cd SentinelOne
pip install -r requirements.txt
```

### Configuration

* Create a `.env` file and add your bot token:

  ```env
  DISCORD_BOT_TOKEN=your_token_here
  ```


---

## 🚀 Running the Bot

```bash
python3 main.py
    OR
python main.py
```

---

## 🧠 How It Works (Report Flow)

1. A member right-clicks a message (long-press on mobile) → **Apps** → **Report message**.
2. A form asks for the reason.
3. The bot posts in the log channel:

   * Who reported
   * Whom they reported
   * The message text
   * The reason
   * The channel and a link to the message

The older 🆘 reaction and "reply + @SentinelOne" reports still work: the bot asks for the reason by DM. Without the Message Content intent it can't see the reported message's text, so those reports carry the link only.

---

## 📌 Notes

* Slash commands are registered with Discord every time the bot starts.
* The 🆘 report flow needs DMs from the bot; the **Report message** command doesn't.

---

## 🔒 Privacy

See [PRIVACY.md](PRIVACY.md) for what data the bot stores, how long it's kept, and how to ask for it to be deleted.

---

## 💬 Contribution

PRs and suggestions are welcome! This bot is a WIP and designed specifically for **Markaroni's community** but feel free to adapt and extend it.

---

## 📄 License

MIT License – feel free to use, modify, and share.


