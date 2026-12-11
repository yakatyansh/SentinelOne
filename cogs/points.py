import asyncio
import discord
from discord import app_commands
from discord.ext import commands
from utils import db
from utils.mutepoint import MutePointSystem, OffenseLevel
from datetime import datetime, timedelta


class ConfirmView(discord.ui.View):
    """Confirm / Cancel buttons that only the moderator who ran the command can press."""

    def __init__(self, author_id: int):
        super().__init__(timeout=30)
        self.author_id = author_id
        self.confirmed = None  # None = timed out

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.author_id:
            await interaction.response.send_message(
                "Only the moderator who ran this command can answer.", ephemeral=True
            )
            return False
        return True

    async def _finish(self, interaction: discord.Interaction, confirmed: bool):
        self.confirmed = confirmed
        await interaction.response.edit_message(view=None)
        self.stop()

    @discord.ui.button(label="Confirm", style=discord.ButtonStyle.danger)
    async def confirm(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self._finish(interaction, True)

    @discord.ui.button(label="Cancel", style=discord.ButtonStyle.secondary)
    async def cancel(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self._finish(interaction, False)


class Points(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.hybrid_command(name="points", description="Show a member's warnings and mute points")
    @commands.guild_only()
    @app_commands.describe(member="Member to look up")
    async def points(self, ctx, member: discord.Member):
        """Get detailed points and warnings information for a member"""
        await ctx.defer()
        # Check for expired points first
        total_points = await db.check_expired_points(ctx.guild.id, member.id)
        user_info = await db.get_user_info(ctx.guild.id, member.id)
        warnings = await db.get_warning_count(ctx.guild.id, member.id)

        embed = discord.Embed(
            title=f"Points Info for {member.display_name}",
            color=discord.Color.blue(),
            timestamp=discord.utils.utcnow()
        )

        # Add warnings information with next action
        next_action = "warning"
        if warnings == 1:
            next_action = "5min mute"
        elif warnings == 2:
            next_action = "1 MP (15min mute)"

        embed.add_field(
            name="⚪ Advisory Warnings",
            value=(
                f"Current warnings: **{warnings}/3**\n"
                f"Next warning results in: **{next_action}**"
            ),
            inline=False
        )

        # Add MP information
        total_points = user_info.get("total_points", 0) if user_info else 0
        embed.add_field(
            name="📊 Mute Points",
            value=(
                f"Current MP: **{total_points}**\n"
                f"{self._get_threshold_info(total_points)}"
            ),
            inline=False
        )

        # Add recent punishments
        if user_info and user_info.get('punishments'):
            recent_punishments = user_info['punishments'][-3:]  # Get last 3
            punishment_list = []
            for p in recent_punishments:
                points = p.get('points', 0)
                if points > 0:
                    timestamp = int(p['timestamp'].timestamp())
                    punishment_list.append(
                        f"• {p['reason']} ({points} MP) - <t:{timestamp}:R>"
                    )
                else:
                    timestamp = int(p['timestamp'].timestamp())
                    punishment_list.append(
                        f"• Advisory Warning - <t:{timestamp}:R>"
                    )
            
            embed.add_field(
                name="📝 Recent Actions",
                value="\n".join(punishment_list) or "None",
                inline=False
            )

        if user_info and user_info.get('punishments'):
            recent_punishments = user_info['punishments'][-3:]
            punishment_list = []
            for p in recent_punishments:
                timestamp = p['timestamp']
                expiry_date = timestamp + timedelta(days=20)
                remaining_days = (expiry_date - datetime.utcnow()).days
                
                if remaining_days > 0:
                    punishment_list.append(
                        f"• {p['reason']} ({p['points']} MP) - Expires in {remaining_days} days"
                    )
            
            if punishment_list:
                embed.add_field(
                    name="📝 Active Punishments",
                    value="\n".join(punishment_list),
                    inline=False
                )

        await ctx.send(embed=embed)

    def _get_threshold_info(self, points: int) -> str:
        """Get information about MP thresholds"""
        if points >= 15:
            return "⛔ Account has reached permanent mute threshold"
        
        thresholds = {
            5: "1-day mute",
            8: "3-day mute",
            10: "7-day mute",
            15: "Permanent mute"
        }
        
        next_threshold = min((t for t in thresholds.keys() if t > points), default=None)
        if next_threshold:
            return f"Next threshold: **{next_threshold} MP** ({thresholds[next_threshold]})"
        return "Maximum threshold reached"

    @commands.hybrid_command(name="clearpoints", description="Clear all of a member's warnings and mute points")
    @commands.guild_only()
    @commands.has_permissions(manage_messages=True)
    @app_commands.default_permissions(manage_messages=True)
    @app_commands.describe(member="Member whose record to clear")
    async def clearpoints(self, ctx, member: discord.Member):
        """Clear all points and warnings for a member"""
        view = ConfirmView(ctx.author.id)
        confirm_msg = await ctx.send(
            f"⚠️ Are you sure you want to clear all points and warnings for {member.mention}?",
            view=view,
        )
        await view.wait()

        if view.confirmed is None:
            try:
                await confirm_msg.edit(view=None)
            except discord.HTTPException:
                pass
            await ctx.send("❌ Command timed out. No changes were made.")
            return
        if not view.confirmed:
            await ctx.send("Cancelled. No changes were made.")
            return

        try:
            await db.clear_points(ctx.guild.id, member.id)
            await db.clear_warnings(ctx.guild.id, member.id)
            await ctx.send(f"✅ All points and warnings cleared for {member.mention}")
        except Exception as e:
            await ctx.send(f"❌ Error clearing points: {str(e)}")

    @commands.hybrid_command(name="senti", description="Show SentinelOne's commands and the mute point rules")
    @commands.guild_only()
    @commands.has_permissions(manage_messages=True)
    @app_commands.default_permissions(manage_messages=True)
    async def help(self, ctx):
        """Display help information for the points system"""
        embed = discord.Embed(
            title="SentinelOne Points System Help",
            description="Mute Point Framework (MPF) Commands:",
            color=discord.Color.blue()
        )

        # Update command sections with new durations
        mod_commands = [
            ("/punish @user advisory", "Warning system (3 warnings = 1 MP)"),
            ("/punish @user notice", "1 MP → 15min mute"),
            ("/punish @user warning", "2 MP → 40min mute"),
            ("/punish @user penalty", "3 MP → 2hr mute"),
            ("/punish @user suspension", "4 MP → 6hr mute"),
            ("/punish @user expulsion", "5 MP → 24hr mute")
        ]

        warning_info = [
            "• First warning: Warning only",
            "• Second warning: 5min mute",
            "• Third warning: Converts to 1 MP (15min mute)"
        ]

        embed.add_field(
            name="⚠️ Advisory Warning System",
            value="\n".join(warning_info),
            inline=False
        )

        embed.add_field(
            name="🛡️ Moderation Commands",
            value="\n".join(f"`{cmd}` • {desc}" for cmd, desc in mod_commands),
            inline=False
        )

        utility_commands = [
            ("/points @user", "Check warnings and MP"),
            ("/clearpoints @user", "Clear all warnings and MP"),
            ("/release @user", "Remove active mute"),
            ("/sybau @user <duration> [reason]", "Temporarily mute without MP"),
            ("Report", "Right-click a message → Apps → Report message")
        ]

        embed.add_field(
            name="🔧 Utility Commands",
            value="\n".join(f"`{cmd}` • {desc}" for cmd, desc in utility_commands),
            inline=False
        )

        embed.add_field(
            name="⚖️ MP Thresholds",
            value=(
                "• 5 MP → 1-day mute\n"
                "• 8 MP → 3-day mute\n"
                "• 10 MP → 7-day mute\n"
                "• 15 MP → Permanent mute"
            ),
            inline=False
        )

        embed.add_field(
            name="🔽 Point Deduction",
            value="`/deduct @user points` • Deduct MP from user's total",
            inline=False
        )

        embed.add_field(
            name="ℹ️ Without slash commands",
            value="Every command also works by mentioning the bot, e.g. `@SentinelOne points @user`.",
            inline=False
        )

        embed.set_footer(text="Made with ❤️ by Lionel Mausi")

        await ctx.send(embed=embed)

    @commands.hybrid_command(name="deduct", description="Remove mute points from a member")
    @commands.guild_only()
    @commands.has_permissions(manage_messages=True)
    @app_commands.default_permissions(manage_messages=True)
    @app_commands.describe(member="Member to deduct points from", points="How many mute points to remove")
    async def deduct(self, ctx, member: discord.Member, points: int):
        """Deduct mute points from a user"""
        await ctx.defer()
        try:
            if points <= 0:
                await ctx.send("❌ Points to deduct must be a positive integer.")
                return

            user_info = await db.get_user_info(ctx.guild.id, member.id)
            current_points = user_info.get("total_points", 0) if user_info else 0

            if current_points == 0:
                await ctx.send(f"❌ {member.mention} has no points to deduct.")
                return

            new_points = await db.deductpoints(ctx.guild.id, member.id, points)

            points_actually_deducted = current_points - new_points

            embed = discord.Embed(
                title="✅ Points Deducted",
                color=discord.Color.green(),
                timestamp=discord.utils.utcnow()
            )
            embed.add_field(name="User", value=member.mention, inline=True)
            embed.add_field(name="Deducted", value=f"{points_actually_deducted} MP", inline=True)
            embed.add_field(name="New Total", value=f"{new_points} MP", inline=True)
            embed.set_footer(text=f"Deducted by {ctx.author.name}")

            await ctx.send(embed=embed)

            try:
                await member.send(
                    f"**{points_actually_deducted} MP** have been deducted from your record in {ctx.guild.name}.\n"
                    f"Your new total is **{new_points} MP**."
                )
            except discord.Forbidden:
                pass  

        except Exception as e:
            await ctx.send(f"❌ An unexpected error occurred. Please check the logs.")
            print(f"Error in !deduct command: {e}") 

    @commands.hybrid_command(name="leaderboard", description="Members with the most mute points in the last 20 days")
    @commands.guild_only()
    async def leaderboard(self, ctx):
        """Display the points leaderboard for the server based on recent activity"""
        await ctx.defer()
        users = await db.get_leaderboard_users(ctx.guild.id)

        if not users:
            await ctx.send("The server is clean. No recent infractions found.")
            return
        

        embed = discord.Embed(
            title="WALL OF SHAME",
            description="A list of members most familiar with the rulebook, page by page.\n*This board tracks infractions from the last 20 days.*",
            color=0x2f3136,
            timestamp=discord.utils.utcnow()
        )
        
        embed.set_thumbnail(url="https://i.pinimg.com/474x/6f/46/01/6f46018cba280f9d00176726fec6585e.jpg")

        leaderboard_lines = []
        
        medals = { 1: "💩", 2: "🤡", 3: "🤓" }
        
        # Only include members still in guild; skip users who left.
        # Without the Server Members intent, guild.get_member() only knows a few
        # cached members, so ask Discord which of these users are still here
        # (one request, up to 100 IDs; this doesn't need the intent).
        candidate_ids = [u['user_id'] for u in users[:100]]
        try:
            found = await ctx.guild.query_members(user_ids=candidate_ids, limit=100, cache=False)
        except asyncio.TimeoutError:
            await ctx.send("❌ Couldn't load the leaderboard right now. Please try again.")
            return
        still_here = {m.id: m for m in found}

        displayed = 0
        max_display = 10

        for user in users[:100]:
            if displayed >= max_display:
                break

            member = still_here.get(user['user_id'])
            if not member:
                continue

            points = user.get('total_points', 0)
            rank = displayed + 1
            rank_icon = medals.get(rank, "▫️")

            leaderboard_lines.append(f"{rank_icon} **{member.mention}**: {points} MP")
            displayed += 1

        if not leaderboard_lines:
            await ctx.send("All top offenders have left the server. No active offenders to display.")
            return
        
        # Add the formatted list of users to the embed.
        embed.add_field(
            name="Top Offenders",
            value="\n".join(leaderboard_lines),
            inline=False
        )
        
        embed.set_footer(text="This is a list you don't want to be on. Behave.")

        await ctx.send(embed=embed)
            
async def setup(bot):
    await bot.add_cog(Points(bot))
