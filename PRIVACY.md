# SentinelOne Privacy Policy

_Last updated: 11 December 2026_

SentinelOne is a moderation bot built for the Markaroni Discord server. This policy explains what data the bot collects, why it needs it, how long it is kept, and how to have it deleted. "We" and "us" mean the people who run SentinelOne.

Questions or requests: **[CONTACT EMAIL]**

## Summary

- The bot stores moderation records only: who was warned or punished, when, why, by which moderator, and the mute points that adds up to.
- The bot reads message text to run `!` commands and to handle message reports. It does not save message text to its database.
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

- **Message content** (Discord's Message Content intent). The bot reads messages to recognise commands that start with `!`. When someone reports a message, by reacting with 🆘 or by replying to it and mentioning the bot, the bot reads that message's text and asks the reporter for a reason by DM. The reported text, the reason and a link to the message are posted in a private moderator log channel in the server. None of this is saved in the bot's database.
- **Member details**: user IDs, display names, roles and permissions. The bot uses them to check who may run moderator commands and to apply timeouts and roles.
- **Reactions**: 🆘 for reports, ✅ and ❌ for ban votes, and ✅ to confirm clearing a member's points.
- **Direct messages**: the bot DMs members when they are punished, released, or have points deducted, and reads the reporter's reply during a report.

## Who can see the data

- **Server moderators** see reports, punishments and releases in the log channel, and ban votes in a moderator channel.
- **Server members** can see a member's warnings, mute points and recent punishments with `!points`. `!leaderboard` lists the members with the most points from the last 20 days.
- **Service providers** process data only to run the bot: Discord, Render (hosting) and the bot's MongoDB database host.

We don't share data with anyone else unless the law requires it.

## Logs

The bot runs on Render, which keeps the bot's console logs for a limited time. These logs can include user IDs, display names, and the first 50 characters of a reported message or a report reason.

## How long data is kept

- **Punishments** count toward a member's points for 20 days. Expired entries are deleted from the record the next time that member's points are checked, for example by `!points` or a new `!punish`.
- **Advisory warnings** are kept until a third warning turns them into a mute point, or until a moderator clears them.
- **Moderators** can wipe a member's points, warnings and punishments with `!clearpoints`, or remove points with `!deduct`. A basic record (server ID, user ID and a points total of zero) can remain afterwards until it is deleted on request.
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
