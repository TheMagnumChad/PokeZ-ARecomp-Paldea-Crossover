import unittest
from unittest.mock import patch
from urllib.error import HTTPError

import zero_area


GUILD = "100000000000000001"
CHANNEL = "100000000000000002"
MESSAGE = "100000000000000003"


class ZeroAreaTests(unittest.TestCase):
    def test_post_format_and_limits(self):
        for kind, (label, _) in zero_area.KINDS.items():
            with self.subTest(kind=kind):
                post = zero_area.make_post(kind, " Update ", " **Hello** @everyone ")
                self.assertEqual(post["allowed_mentions"], {"parse": []})
                embed = post["embeds"][0]
                self.assertEqual(embed["title"], "Update")
                self.assertEqual(embed["description"], "**Hello** @everyone")
                self.assertEqual(embed["footer"]["text"], f"Zero Area · {label}")
        for title, body in [(" ", "Body"), ("a" * 257, "Body"), ("Title", ""), ("Title", "😀" * 2049)]:
            with self.assertRaises(zero_area.BotError):
                zero_area.make_post("teaser", title, body)
        zero_area.make_post("dev-blog", "t" * 256, "😀" * 2048)

    @patch.object(zero_area, "discord_request")
    def test_publish_checks_channel_and_returns_receipt(self, request):
        channel = {"guild_id": GUILD, "type": 0}
        message = {"id": MESSAGE, "channel_id": CHANNEL}
        request.side_effect = [channel, message, channel, message]
        post = zero_area.make_post("teaser", "Preview", "Coming soon")
        for _ in range(2):
            self.assertEqual(
                zero_area.publish(CHANNEL, "fake-token", post),
                f"https://discord.com/channels/{GUILD}/{CHANNEL}/{MESSAGE}",
            )
        checks = request.call_args_list
        self.assertEqual(checks[0].args, (f"/channels/{CHANNEL}", "fake-token"))
        endpoint, _, payload = checks[1].args
        self.assertEqual(endpoint, f"/channels/{CHANNEL}/messages")
        self.assertEqual(payload["embeds"], post["embeds"])
        self.assertEqual(payload["nonce"], checks[3].args[2]["nonce"])
        self.assertTrue(payload["enforce_nonce"])

    @patch.object(zero_area, "discord_request")
    def test_publish_rejects_dm_before_sending(self, request):
        request.return_value = {"type": 1}
        with self.assertRaises(zero_area.BotError):
            zero_area.publish(CHANNEL, "fake-token", {})
        request.assert_called_once()

    @patch.object(zero_area, "build_opener")
    def test_failed_publish_is_not_retried(self, opener):
        send = opener.return_value.open
        send.side_effect = HTTPError(zero_area.API, 503, "unavailable", {}, None)
        with self.assertRaisesRegex(zero_area.BotError, "Check the channel before retrying"):
            zero_area.discord_request(f"/channels/{CHANNEL}/messages", "fake-token", {})
        send.assert_called_once()


if __name__ == "__main__":
    unittest.main()
