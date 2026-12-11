# SentinelOne Privacy Policy

_Last updated: 11 December 2026_

SentinelOne is a moderation bot built for the Markaroni Discord server. This policy explains what data the bot collects, why it needs it, how long it is kept, and how to have it deleted. "We" and "us" mean the people who run SentinelOne.

Questions or requests: **[CONTACT EMAIL]**

## Summary

- The bot stores moderation records only: who was warned or punished, when, why, by which moderator, and the mute points that adds up to.
- The bot doesn't use any of Discord's privileged intents, so it can't read ordinary messages. It only sees the text of messages that are reported with **Report message**, messages that mention the bot, and DMs sent to it. It does not save message text to its database.
- We don't sell data, use it for advertising, or share it beyond the services needed to run the bot.

## What the bot stores

The bot's database holds one record for each member who has been warned or punished in a server:

| Data | Why it's kept |
|---|---|
| Server ID and user ID | To know whose record it is |
| Advisory warnings: time, reason, and the ID of the moderator who issued it | Three warnings turn into a mute point |
| Punishments: offense category (for example "notice" or "penalty"), mute points, time | To work out mute length and the ban-vote threshold |
| Total mute points | Same as above |

The bot does not store usernames, avatars, message text, or anything about members who have never been moderated.

## What the bot reads but doesn't store

- **Message text, in three cases only.** The bot doesn't use the Message Content intent, so Discord only shows it the text of:
  - a message someone reports with **Report message** (right-click → Apps);
  - a message that mentions the bot, such as `@SentinelOne points @user`;
  - a DM sent to the bot, such as a report reason.

  When a message is reported, its text, the reporter's reason and a link to it are posted in a private moderator log channel in the server. Reports made with a 🆘 reaction, or by replying and mentioning the bot, include only the link, because the bot can't see that message's text. None of this is saved in the bot's database.
- **Member details**: user IDs, display names, roles and permissions, which Discord sends with each command. The bot uses them to check who may run moderator commands and to apply timeouts and roles.
- **Reactions and buttons**: 🆘 for reports, ✅ and ❌ for ban votes, and Confirm/Cancel buttons for clearing a member's points.
- **Direct messages**: the bot DMs members when they are punished, released, or have points deducted, and reads the reporter's reply when a report is started with 🆘.

## Who can see the data

- **Server moderators** see reports, punishments and releases in the log channel, and ban votes in a moderator channel.
- **Server members** can see a member's warnings, mute points and recent punishments with `/points`. `/leaderboard` lists the members with the most points from the last 20 days.
- **Service providers** process data only to run the bot: Discord, Render (hosting) and the bot's MongoDB database host.

We don't share data with anyone else unless the law requires it.

## Logs

The bot runs on Render, which keeps the bot's console logs for a limited time. These logs can include user IDs and, occasionally, usernames. They don't include message text.

## How long data is kept

- **Punishments** count toward a member's points for 20 days. Expired entries are deleted from the record the next time that member's points are checked, for example by `/points` or a new `/punish`.
- **Advisory warnings** are kept until a third warning turns them into a mute point, or until a moderator clears them.
- **Moderators** can wipe a member's points, warnings and punishments with `/clearpoints`, or remove points with `/deduct`. A basic record (server ID, user ID and a points total of zero) can remain afterwards until it is deleted on request.
- **Log channel messages** stay in Discord until server staff delete them. The server controls these, not the bot.
- **Pending reports and scheduled unmutes** are held in memory only and are gone when the bot restarts.

## Your choices

- **Get a copy of your data or have it deleted.** Email [CONTACT EMAIL] with your Discord user ID. We will respond within 30 days. Deleting your record also deletes your moderation history in that server.
- **Server owners** can ask us to delete every record for their server, for example after removing the bot.
- **You can block the bot or turn off DMs from server members.** The report feature needs DMs to work.

## Security

The bot's Discord token and database credentials are kept in environment variables on the host, not in the code. Only the people who run the bot can access the database and the hosting dashboard. No system is perfectly secure, but we keep the stored data to the minimum listed above.

## Children

Discord requires its users to meet a minimum age. The bot doesn't ask for anyone's age or collect anything beyond what this policy describes.

## Discord

Discord's own [Privacy Policy](https://discord.com/privacy) covers what Discord does with your data.

## Changes

If this policy changes, we will update this file and the date at the top. The file's history on GitHub shows earlier versions.

## Contact

[CONTACT EMAIL]
