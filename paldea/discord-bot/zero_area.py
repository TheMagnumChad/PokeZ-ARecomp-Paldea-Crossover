"""Publish user-approved Zero Area posts to Discord from the local workspace."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener


PRIVATE_DIR = Path("D:/Games/Paldea/discord-bot")
API = "https://discord.com/api/v10"
KINDS = {
    "announcement": ("Project update", 0x5865F2),
    "dev-blog": ("Development blog", 0x2F9C95),
    "teaser": ("Teaser", 0xD58D39),
}


class BotError(Exception):
    pass


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def is_discord_id(value):
    return isinstance(value, str) and re.fullmatch(r"[1-9][0-9]{16,19}", value)


def load_channels():
    data = json.loads((PRIVATE_DIR / "channels.json").read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict) or data.keys() != KINDS.keys():
        raise BotError("channels.json must map each of the three post types to a channel ID.")
    if not all(is_discord_id(channel) for channel in data.values()):
        raise BotError("Use quoted Discord channel IDs in channels.json.")
    return data


def load_token():
    token = (PRIVATE_DIR / "bot-token.txt").read_text(encoding="utf-8-sig").strip()
    if not re.fullmatch(r"[A-Za-z0-9._-]+", token):
        raise BotError("bot-token.txt must contain the Discord bot token by itself.")
    return token


def make_post(kind, title, body):
    title, body = title.strip(), body.strip()
    # Count UTF-16 units so emoji-heavy drafts stay within Discord's limits.
    if not 1 <= len(title.encode("utf-16-le")) // 2 <= 256:
        raise BotError("Use a title of 1 to 256 characters.")
    if not 1 <= len(body.encode("utf-16-le")) // 2 <= 4096:
        raise BotError("Use a Markdown body of 1 to 4096 characters.")
    label, color = KINDS[kind]
    return {
        "embeds": [{
            "title": title,
            "description": body,
            "color": color,
            "footer": {"text": f"Zero Area · {label}"},
        }],
        "allowed_mentions": {"parse": []},
    }


def discord_request(path, token, post=None):
    request = Request(
        API + path,
        data=None if post is None else json.dumps(post).encode("utf-8"),
        headers={
            "Authorization": f"Bot {token}",
            "Content-Type": "application/json",
            "User-Agent": "DiscordBot (https://discord.com/developers/docs, ZeroArea/1.0)",
        },
    )
    try:
        with build_opener(NoRedirect()).open(request, timeout=15) as response:
            return json.load(response)
    except HTTPError as error:
        with error:
            status = error.code
        if status == 429:
            raise BotError("Discord rate limited the request. Wait before trying again.") from None
        if post is not None and status >= 500:
            raise BotError("Discord returned a server error. Check the channel before retrying.") from None
        raise BotError(f"Discord returned HTTP {status}. Check the bot token, channel and permissions.") from None
    except (URLError, OSError, ValueError):
        if post is not None:
            raise BotError("Delivery could not be confirmed. Check the channel before retrying.") from None
        raise BotError("Could not read a response from Discord.") from None


def check_channel(channel_id, token):
    channel = discord_request(f"/channels/{channel_id}", token)
    if channel.get("type") not in (0, 5) or not is_discord_id(channel.get("guild_id")):
        raise BotError(f"Channel {channel_id} must be a server text or announcement channel.")
    return channel


def publish(channel_id, token, post):
    channel = check_channel(channel_id, token)
    # Discord enforces nonce uniqueness for the same sender for the past few minutes.
    nonce = hashlib.sha256(
        json.dumps([channel_id, post], sort_keys=True).encode("utf-8")
    ).hexdigest()[:24]
    message = discord_request(
        f"/channels/{channel_id}/messages",
        token,
        {**post, "nonce": nonce, "enforce_nonce": True},
    )
    if message.get("channel_id") != channel_id or not is_discord_id(message.get("id")):
        raise BotError("Discord returned an unexpected receipt. Check the channel before retrying.")
    return f"https://discord.com/channels/{channel['guild_id']}/{channel_id}/{message['id']}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("check", help="check the bot identity and channel access")
    for name in ("preview", "publish"):
        command = commands.add_parser(name)
        command.add_argument("kind", choices=KINDS)
        command.add_argument("--title", required=True)
        command.add_argument("--body-file", type=Path, required=True, help="UTF-8 Markdown draft")
    args = parser.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        if args.command != "check":
            draft = args.body_file.resolve()
            if draft.suffix.lower() != ".md":
                raise BotError("Provide a .md draft containing the public post.")
            post = make_post(
                args.kind, args.title, draft.read_text(encoding="utf-8-sig")
            )
        if args.command == "preview":
            config_path = PRIVATE_DIR / "channels.json"
            channel = load_channels()[args.kind] if config_path.exists() else "unconfigured"
            print(f"Destination: {channel}")
            print(json.dumps(post, ensure_ascii=False, indent=2))
            return 0

        channels = load_channels()
        token = load_token()
        if args.command == "check":
            bot = discord_request("/users/@me", token)
            print(f"Authenticated as {bot['username']}.")
            for kind, channel_id in channels.items():
                channel = check_channel(channel_id, token)
                print(f"{kind}: #{channel['name']} ({channel_id})")
        else:
            print(publish(channels[args.kind], token, post))
        return 0
    except UnicodeError:
        print("Zero Area: Save the draft and configuration as UTF-8.", file=sys.stderr)
    except (BotError, OSError, json.JSONDecodeError) as error:
        print(f"Zero Area: {error}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
