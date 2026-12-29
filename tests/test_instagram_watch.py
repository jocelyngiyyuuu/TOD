import asyncio
import unittest
from unittest.mock import Mock, AsyncMock
from jarvis_core.instagram_watch import InstagramWatch
from jarvis_core.tab_inventory import TabInventory


class WatchTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.host = Mock()
        self.host._env_int.side_effect = {"DISCORD_CHANNEL_ID":42, "DISCORD_USER_ID":77}.get
        self.host.CORE.security.settings.return_value = {"discord_enabled": True}
        self.channel = Mock(id=42, send=AsyncMock())
        self.host.get_discord_notification_channel = AsyncMock(return_value=self.channel)
        self.bell = asyncio.Event()
        self.watch = InstagramWatch(play=self.bell.wait)
        self.addAsyncCleanup(self.watch.stop)

    async def test_baseline_and_repeat(self):
        for sample in [True, True, None, False, None, True, True, None, True]:
            await self.watch.update(sample, self.host)
        self.channel.send.assert_awaited_once()
        call = self.channel.send.await_args
        self.assertEqual(call.args, ("<@77> Bạn có tin nhắn Instagram mới.",))
        self.assertEqual(call.kwargs["allowed_mentions"].to_dict(), {"users": [77], "parse": []})

    async def test_no_fallback_channel_or_text(self):
        self.channel.id = 43
        for sample in [False, True, "unread"]:
            await self.watch.update(sample, self.host)
        self.channel.send.assert_not_awaited()
        self.channel.id = 42
        self.host.CORE.security.settings.return_value = {"discord_enabled": False}
        await self.watch.update(True, self.host)
        self.channel.send.assert_not_awaited()

    async def test_repeat_interval(self):
        for t in (0, 1, 12, 30, 31, 32):
            await self.watch.update(t > 0, self.host, now=t)
        self.assertEqual(self.channel.send.await_count, 2)

    async def test_ring_and_stop(self):
        for reason in (False, None, "command"):
            await self.watch.update(False, self.host)
            await self.watch.update(True, self.host)
            await asyncio.sleep(0)
            task = self.watch.ringer
            self.assertFalse(task.done())
            if reason == "command":
                self.assertFalse(await self.watch.handle_command("tắt báo thức"))
                self.assertFalse(task.done())
                self.assertTrue(await self.watch.handle_command("TẮT CHUÔNG IG"))
            else:
                await self.watch.update(reason, self.host)
            self.assertTrue(task.done())
            if reason is not False:
                await self.watch.update(True, self.host, now=10**10)
                self.assertIsNone(self.watch.ringer)
        self.assertEqual(self.channel.send.await_count, 3)

    async def test_retry(self):
        await self.watch.update(False, self.host)
        self.channel.send.side_effect = [OSError(), None]
        with self.assertRaises(OSError):
            await self.watch.update(True, self.host)
        await self.watch.update(True, self.host)
        self.assertEqual(self.channel.send.await_count, 2)

    def test_status_only(self):
        inventory = TabInventory()
        inventory._bridges = Mock(return_value=[1, 2])
        for states, expected in [(("off","read"),False), (("off","unread"),True),
                                 (("read","unread"),None), (("missing","off"),None)]:
            inventory._request = Mock(side_effect=[dict(ok=True, status=s) for s in states])
            self.assertIs(inventory.instagram_status(), expected)
            for call in inventory._request.call_args_list:
                self.assertEqual(call.args[1], {"action":"ig_status"})
