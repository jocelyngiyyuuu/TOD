"""Forward only unread transitions from the selected Instagram conversation."""
import asyncio
import time
import discord

from .wake_alarm import fallback

NOTICE = "Bạn có tin nhắn Instagram mới."


class InstagramWatch:
    def __init__(self, play=fallback):
        self.play = play
        self.ringer = None
        self.unread = None
        self.active = False
        self.next_notice = 0

    async def stop(self):
        self.active = False
        task, self.ringer = self.ringer, None
        if task is not None:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)

    async def handle_command(self, command):
        if command.strip().casefold() not in {"tắt chuông ig", "tat chuong ig"}:
            return False
        await self.stop()
        return True

    async def update(self, unread, host, *, now=None):
        if unread is not True:
            if unread is False:
                self.unread = False
            await self.stop()
            return
        if self.unread is False:
            self.active = True
            self.ringer = asyncio.create_task(self.play())
            self.next_notice = 0
        self.unread = True
        now = time.monotonic() if now is None else now
        if not self.active or now < self.next_notice:
            return
        target = host._env_int("DISCORD_CHANNEL_ID")
        owner = host._env_int("DISCORD_USER_ID")
        if not target or not owner or not host.CORE.security.settings()["discord_enabled"]:
            return
        channel = await host.get_discord_notification_channel()
        if self.active and channel is not None and channel.id == target:
            mentions = discord.AllowedMentions(
                users=[discord.Object(id=owner)], everyone=False, roles=False, replied_user=False)
            await channel.send(f"<@{owner}> {NOTICE}", allowed_mentions=mentions)
            self.next_notice = now + 30


async def monitor_instagram(host, read_status, watch):
    try:
        while True:
            start = time.monotonic()
            try:
                status = await asyncio.wait_for(read_status(), 12)
            except Exception:
                status = None
            try:
                await asyncio.wait_for(watch.update(status, host), 10)
            except Exception:
                # Discord may be offline. Retry without logging any page data.
                pass
            await asyncio.sleep(max(1, 5 - (time.monotonic() - start)))
    finally:
        await watch.stop()
