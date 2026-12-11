from datetime import datetime, timedelta
from asyncio import sleep
import asyncio
import discord
from discord import app_commands
from discord.ext import commands
from utils import db
from utils.mutepoint import MutePointSystem

MAX_TIMEOUT_DAYS = 28  # Discord API max for member.timeout
ROLE_ON_PUNISH_ID = 1371504865905344526

class Punishments(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def cog_load(self):
        try:
            await db.ensure_indexes()
        except Exception as e:
            # Most likely duplicate (guild_id, user_id) records already exist.
            print(f"[ERROR] could not create unique index on Users(guild_id, user_id): {e}")

    async def log_punishment(self, ctx, target_user, reason, mp_given, duration):
        log_channel_id = 1406574258573803661  
        log_channel = ctx.guild.get_channel(log_channel_id)
        if log_channel:
            embed = discord.Embed(
                title="🔨 Punishment Issued",
                color=discord.Color.orange(),
                timestamp=datetime.utcnow()
            )
            embed.add_field(name="Punished User", value=target_user.mention, inline=True)
            embed.add_field(name="Moderator", value=ctx.author.mention, inline=True)
            embed.add_field(name="Reason", value=reason, inline=False)
            embed.add_field(name="Mute Points Given", value=str(mp_given), inline=True)
            embed.add_field(name="Timeout Duration", value=MutePointSystem.format_duration(duration) if duration else "N/A", inline=True)
            await log_channel.send(embed=embed)

    async def trigger_ban_vote(self, ctx, member):
        try:
            mod_channel_id = 771072621595983893
            mod_channel = ctx.guild.get_channel(mod_channel_id)
            mod_roles_ping = "@୧ : ASSISTANT REFREE ᐟ⋆ @୧ :REFEREE ᐟ⋆ @୧ : CLUB DIRECTOR ᐟ⋆"

            if not mod_channel:
                return

            embed = discord.Embed(
                title="🚨 Ban Vote Triggered",
                description=(
                    f"{mod_roles_ping}\n{member.mention} has reached **15 MP**. "
                    "Vote to ban this user. This vote closes in **24 hours**."
                ),
                color=discord.Color.red(),
                timestamp=datetime.utcnow()
            )
            message = await mod_channel.send(embed=embed)
            await message.add_reaction("✅")  # Yes
            await message.add_reaction("❌")  # No

            await sleep(86400)  # Wait 24 hours for votes
            message = await mod_channel.fetch_message(message.id)

            yes_votes = no_votes = 0
            for r in message.reactions:
                if str(r.emoji) == "✅":
                    async for u in r.users():
                        if not u.bot:
                            yes_votes += 1
                elif str(r.emoji) == "❌":
                    async for u in r.users():
                        if not u.bot:
                            no_votes += 1

            if yes_votes > no_votes:
                try:
                    await member.ban(reason="Reached 15 Mute Points - Voted Ban")
                    await mod_channel.send(f"🔨 {member.mention} has been **banned** following a successful vote.")
                except discord.Forbidden:
                    await mod_channel.send(f"❌ Failed to ban {member.mention}. Please check permissions.")
            else:
                await mod_channel.send(f"✅ {member.mention} has been **spared**. Vote did not pass.")
        except Exception as e:
            print(f"[ERROR] ban vote failed for guild {ctx.guild.id} user {member.id}: {e}")

    async def _current_member(self, guild: discord.Guild, user_id: int):
        """Fresh copy of a member, or None if they left. Without the Server Members
        intent the member cache is mostly empty, so fall back to asking Discord."""
        member = guild.get_member(user_id)
        if member:
            return member
        try:
            return await guild.fetch_member(user_id)
        except discord.NotFound:
            return None
        except discord.HTTPException as e:
            print(f"[ERROR] could not fetch member {user_id} in guild {guild.id}: {e}")
            return None

    async def remove_yellow_card_after_timeout(self, member: discord.Member, duration: int):

            await sleep(duration)
            guild = member.guild
            member = await self._current_member(guild, member.id)
            if not member:
                return

            yellow_card_role = discord.utils.get(guild.roles, name="ﾒ YELLOW CARD ᵎᵎ")
            if yellow_card_role and yellow_card_role in member.roles:
                await member.remove_roles(yellow_card_role, reason="Timeout duration expired")

    async def remove_role_after_timeout(self, member: discord.Member, role: discord.Role, duration: int):
            await sleep(duration)
            guild = member.guild
            member = await self._current_member(guild, member.id)
            if not member or not role:
                return
            if role in member.roles:
                await member.remove_roles(role, reason="Punishment role duration expired")

    def get_punish_role(self, guild: discord.Guild):
            return guild.get_role(ROLE_ON_PUNISH_ID)

    @commands.hybrid_command(name="punish", description="Punish a member and add mute points")
    @commands.guild_only()
    @commands.has_permissions(manage_messages=True)
    @app_commands.default_permissions(manage_messages=True)
    @app_commands.describe(member="Member to punish", reason="advisory, notice, warning, penalty, suspension or expulsion")
    async def punish(self, ctx, member: discord.Member, *, reason: str):
        """Punish a user based on the offense reason."""
        # Database work can take longer than the 3 seconds Discord allows
        # before the first reply to a slash command.
        await ctx.defer()
        # wrap whole command in try/except so a crash never leaves the mod
        # waiting in silence
        try:
            if member.id == ctx.author.id:
                await ctx.send("❌ You cannot punish yourself.")
                return

            total_points = await db.check_expired_points(ctx.guild.id, member.id)

            valid_reasons = list(MutePointSystem.POINTS.keys())
            reason = reason.lower().strip()

            if reason not in valid_reasons:
                await ctx.send(f"❌ Invalid reason. Use one of: {', '.join(valid_reasons)}.")
                return

            if reason == "advisory":
                warning_count, should_mute = await db.add_warning(ctx.guild.id, member.id, ctx.author.id, reason)

                if warning_count == 1:
                    await ctx.send(f"⚠️ **Warning #{warning_count}** issued to {member.mention}")
                    duration = None
                elif warning_count == 2:
                    duration = MutePointSystem.DURATIONS[0]
                    try:
                        await member.timeout(duration, reason="Second advisory warning")
                        await ctx.send(f"⏳ {member.mention} has been muted for **5 minutes** (Warning #{warning_count})")
                        punish_role = self.get_punish_role(ctx.guild)
                        if punish_role:
                            await member.add_roles(punish_role, reason="Punish role assigned")
                            self.bot.loop.create_task(
                                self.remove_role_after_timeout(
                                    member,
                                    punish_role,
                                    int(duration.total_seconds())
                                )
                            )
                    except discord.Forbidden:
                        await ctx.send("❌ I don't have permission to mute this user.")
                else:
                    points = 1
                    total_points = await db.add_punishment(ctx.guild.id, member.id, "advisory_conversion", points)
                    duration = MutePointSystem.DURATIONS[1]  # 15 minutes
                    punish_role = self.get_punish_role(ctx.guild)
                    if punish_role:
                        await member.add_roles(punish_role, reason="Punish role assigned")
                        self.bot.loop.create_task(
                            self.remove_role_after_timeout(
                                member,
                                punish_role,
                                int(duration.total_seconds())
                            )
                        )
                    await member.timeout(duration, reason="Third advisory warning converted to MP")
                    await ctx.send(f"⚠️ {member.mention} has received **1 MP** after 3 warnings")
                    await db.clear_warnings(ctx.guild.id, member.id)

                await self.log_punishment(ctx, member, f"Advisory Warning #{warning_count}", 0, duration)
                return

            # Handle regular punishments
            points = MutePointSystem.POINTS[reason]
            total_points = await db.add_punishment(ctx.guild.id, member.id, reason, points)

            # Check MP thresholds first
            if total_points >= 15:
                await ctx.send(f"🚨 **Ban vote triggered for {member.mention}** (15 MP reached).")
                self.bot.loop.create_task(self.trigger_ban_vote(ctx, member))
                return
            
            # Get base duration for this offense
            base_duration = MutePointSystem.DURATIONS[points]
            
            if total_points > points:
                if total_points >= 10:
                    duration = max(base_duration, MutePointSystem.MP_THRESHOLDS[10])
                elif total_points >= 8:
                    duration = max(base_duration, MutePointSystem.MP_THRESHOLDS[8])
                elif total_points >= 5:
                    duration = max(base_duration, MutePointSystem.MP_THRESHOLDS[5])
                else:
                    duration = base_duration
            else:
                duration = base_duration

            punish_role = self.get_punish_role(ctx.guild)

            try:
                await member.timeout(duration, reason=f"Punished for: {reason}")
                await ctx.send(f"⏳ {member.mention} has been muted for **{MutePointSystem.format_duration(duration)}**.")

                if punish_role:
                    await member.add_roles(punish_role, reason="Punish role assigned")
                    self.bot.loop.create_task(
                        self.remove_role_after_timeout(
                            member,
                            punish_role,
                            int(duration.total_seconds())
                        )
                    )
            except discord.Forbidden:
                await ctx.send("❌ I don't have permission to mute or assign roles to this user.")
            except Exception as e:
                await ctx.send(f"⚠️ Failed to mute or assign role: {e}")

            # Send DM
            try:
                await member.send(
                    f"You have been punished in **{ctx.guild.name}** for **{reason}**.\n"
                    f"Points added: **{points} MP**\n"
                    f"Total mute points: **{total_points} MP**\n"
                    f"Mute duration: **{MutePointSystem.format_duration(duration)}**"
                )
            except:
                await ctx.send(f"⚠️ Could not send DM to {member.mention}.")

            # Log the punishment
            await self.log_punishment(ctx, member, reason, points, duration)

        except Exception as e:
            # log for bot owner and inform mods
            print(f"[ERROR] punish command crashed for guild {ctx.guild.id} user {member.id}: {e}")
            await ctx.send("❌ An internal error occurred while processing the punishment.")

    @punish.autocomplete("reason")
    async def punish_reason_autocomplete(self, interaction: discord.Interaction, current: str):
        current = current.lower()
        return [
            app_commands.Choice(name=r, value=r)
            for r in MutePointSystem.POINTS
            if current in r
        ]

    @commands.hybrid_command(name="release", description="Lift a member's mute and remove punishment roles")
    @commands.guild_only()
    @commands.has_permissions(manage_messages=True)
    @app_commands.default_permissions(manage_messages=True)
    @app_commands.describe(member="Member to release")
    async def release(self, ctx, member: discord.Member):
        """Release a user from timeout and remove the 'Yellow Card' role and long-mute role if present."""
        await ctx.defer()
        yellow_card_role = discord.utils.get(ctx.guild.roles, name="ﾒ YELLOW CARD ᵎᎎ")
        long_muted_role = discord.utils.get(ctx.guild.roles, name="Muted (Long)")
        punish_role = ctx.guild.get_role(ROLE_ON_PUNISH_ID)

        try:
            # Remove discord timeout (if any)
            try:
                await member.timeout(None, reason="Manual unmute by moderator.")
            except Exception:
                # ignore if API doesn't support or user isn't timed out
                pass

            # Remove long-role mute if present
            if long_muted_role and long_muted_role in member.roles:
                try:
                    await member.remove_roles(long_muted_role, reason="Manual unmute by moderator.")
                except Exception:
                    pass

            # Remove yellow card role if present
            if yellow_card_role and yellow_card_role in member.roles:
                try:
                    await member.remove_roles(yellow_card_role, reason="User unmuted")
                except Exception:
                    pass

            if punish_role and punish_role in member.roles:
                try:
                    await member.remove_roles(punish_role, reason="User unmuted")
                except Exception:
                    pass

            await ctx.send(f"🔓 {member.mention} has been released (unmuted).")

            # Log the release action
            await self.log_release(ctx, member)
        except discord.Forbidden:
            await ctx.send("❌ I don't have permission to unmute or modify roles.")
        except Exception as e:
            await ctx.send(f"⚠️ Failed to unmute or remove role: {e}")

        # Send DM
        try:
            await member.send(
                f"You have been unmuted in **{ctx.guild.name}** by a moderator."
            )
        except:
            await ctx.send(f"⚠️ Could not send DM to {member.mention}.")

    @staticmethod
    def _parse_duration(s: str):
        """Parse duration strings like '1d', '2h30m', '45m', '90s', '1:30' (hh:mm) -> timedelta or None."""
        import re
        from datetime import timedelta

        if not s:
            return None
        s = s.strip().lower()
        # plain number -> seconds
        if s.isdigit():
            return timedelta(seconds=int(s))
        # combined format: 1d2h30m10s
        m = re.fullmatch(r'(?:(\d+)d)?(?:(\d+)h)?(?:(\d+)m)?(?:(\d+)s)?', s)
        if m and any(m.groups()):
            days = int(m.group(1) or 0)
            hours = int(m.group(2) or 0)
            minutes = int(m.group(3) or 0)
            seconds = int(m.group(4) or 0)
            if days + hours + minutes + seconds == 0:
                return None
            return timedelta(days=days, hours=hours, minutes=minutes, seconds=seconds)
        # colon format: hh:mm or mm:ss or hh:mm:ss
        if ':' in s:
            parts = s.split(':')
            try:
                if len(parts) == 2:
                    h = int(parts[0]); m_ = int(parts[1])
                    # interpret as hh:mm if hours < 24 else as mm:ss - we'll treat as hh:mm
                    return timedelta(hours=h, minutes=m_)
                if len(parts) == 3:
                    return timedelta(hours=int(parts[0]), minutes=int(parts[1]), seconds=int(parts[2]))
            except:
                return None
        return None

    async def log_release(self, ctx, target_user):
        """Log when a moderator releases (unmutes) a user."""
        log_channel_id = 1406574258573803661  
        log_channel = ctx.guild.get_channel(log_channel_id)
        if log_channel:
            embed = discord.Embed(
                title="🔓 User Released",
                color=discord.Color.green(),
                timestamp=datetime.utcnow()
            )
            embed.add_field(name="Released User", value=target_user.mention, inline=True)
            embed.add_field(name="Moderator", value=ctx.author.mention, inline=True)
            await log_channel.send(embed=embed)

    async def _long_mute_scheduler(self, guild_id: int, user_id: int, role_id: int, seconds: int):
        """Background task to remove role-based long mutes. Not persistent across restarts."""
        try:
            await asyncio.sleep(seconds)
            guild = self.bot.get_guild(guild_id)
            if not guild:
                return
            member = await self._current_member(guild, user_id)
            role = guild.get_role(role_id)
            if member and role and role in member.roles:
                try:
                    await member.remove_roles(role, reason="Long mute expired")
                except Exception:
                    pass
                # optional notify channel/DM
                try:
                    await member.send(f"Your long mute has ended in **{guild.name}**.")
                except:
                    pass
            # If you persist long-mutes in DB, remove entry here.
        except Exception as e:
            print(f"[ERROR] long mute scheduler failed: {e}")

    @commands.hybrid_command(name="sybau", description="Mute a member for a set time without adding mute points")
    @commands.guild_only()
    @commands.has_permissions(manage_messages=True)
    @app_commands.default_permissions(manage_messages=True)
    @app_commands.describe(
        member="Member to mute",
        duration="How long, e.g. 45m, 2h30m, 1d or 1:30 (hh:mm)",
        reason="Reason shown in the log",
    )
    async def mute(self, ctx, member: discord.Member, duration: str, *, reason: str = "Muted by staff"):
        """Temporarily mute a member. Examples: 1d, 2h30m, 45m, 90s, 1:30 (hh:mm).
        Uses Discord timeout for <=28 days; for longer durations assigns a 'Muted (Long)' role.
        """
        await ctx.defer()
        if member.id == ctx.author.id:
            await ctx.send("❌ You cannot mute yourself.")
            return

        td = self._parse_duration(duration)
        if not td or td.total_seconds() <= 0:
            await ctx.send("❌ Invalid duration. Examples: `1d`, `2h30m`, `45m`, `90s`, `1:30`.")
            return

        max_td = timedelta(days=MAX_TIMEOUT_DAYS)
        yellow_card_role = discord.utils.get(ctx.guild.roles, name="ﾒ YELLOW CARD ᵎᵎ")

        try:
            if td <= max_td:
                # Use Discord native timeout
                await member.timeout(td, reason=reason)
                if yellow_card_role:
                    try:
                        await member.add_roles(yellow_card_role, reason="Mute issued by bot")
                    except discord.Forbidden:
                        pass
                    self.bot.loop.create_task(
                        self.remove_yellow_card_after_timeout(member, int(td.total_seconds()))
                    )
                await ctx.send(f"⏳ {member.mention} muted for **{MutePointSystem.format_duration(td)}** (Discord timeout). Reason: {reason}")
            else:
                # Fallback to role-based long mute
                role_name = "Muted (Long)"
                guild = ctx.guild
                muted_role = discord.utils.get(guild.roles, name=role_name)
                if not muted_role:
                    # Create role and set basic channel overwrites (requires manage_roles & manage_channels)
                    muted_role = await guild.create_role(name=role_name, reason="Role for long mutes")
                    for ch in guild.channels:
                        try:
                            await ch.set_permissions(muted_role, send_messages=False, speak=False, add_reactions=False)
                        except Exception:
                            pass

                await member.add_roles(muted_role, reason=f"Long mute: {duration} by {ctx.author}")
                await ctx.send(f"🔇 {member.mention} muted for **{MutePointSystem.format_duration(td)}** using role `{role_name}`. Reason: {reason}")

                # schedule removal (in-memory). For persistence, save end timestamp to DB and re-schedule on startup.
                seconds = int(td.total_seconds())
                self.bot.loop.create_task(self._long_mute_scheduler(ctx.guild.id, member.id, muted_role.id, seconds))

            # Log (manual mute gives 0 MP)
            await self.log_punishment(ctx, member, reason, 0, td)
        except discord.Forbidden:
            await ctx.send("❌ I don't have permission to mute this user or manage roles.")
        except Exception as e:
            await ctx.send(f"⚠️ Failed to mute: {e}")

async def setup(bot):
    await bot.add_cog(Punishments(bot))
