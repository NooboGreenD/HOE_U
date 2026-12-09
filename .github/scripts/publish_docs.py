
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode


# ============================================================
# HOE Documentation Publisher
# GitHub Actions -> Discord Webhook
# ============================================================

WEBHOOK = os.environ.get("DISCORD_DOCS_WEBHOOK", "").strip()

BEFORE = os.environ.get("BEFORE_SHA", "").strip()
AFTER = os.environ.get("AFTER_SHA", "").strip()

PUBLISH_ALL = (
    os.environ.get("PUBLISH_ALL", "false").lower() == "true"
)

COMMIT = os.environ.get("COMMIT_SHA", "")[:7]
REPOSITORY = os.environ.get("REPOSITORY", "NooboGreenD/HOE_U")
ACTOR = os.environ.get("ACTOR", "GitHub Actions")

# Discord allows up to 2000 characters per message.
# Leave room for the document header and link.
MAX_BODY = 1450

# Conservative delay between messages.
MESSAGE_DELAY = 2.1

# Network timeout in seconds.
REQUEST_TIMEOUT = 30

# Retry settings.
MAX_RETRIES = 5


# ============================================================
# Git helpers
# ============================================================

def git_output(*args):
    return subprocess.check_output(
        ["git", *args],
        text=True,
        stderr=subprocess.STDOUT
    ).strip()


def get_documents():
    if PUBLISH_ALL or not BEFORE or set(BEFORE) == {"0"}:
        output = git_output(
            "ls-tree",
            "-r",
            "--name-only",
            AFTER,
            "--",
            "docs/"
        )
    else:
        output = git_output(
            "diff",
            "--no-renames",
            "--name-only",
            "--diff-filter=ACM",
            BEFORE,
            AFTER,
            "--",
            "docs/"
        )

    documents = []

    for item in output.splitlines():
        path = Path(item)

        if (
            item.startswith("docs/")
            and item.lower().endswith(".md")
            and path.is_file()
        ):
            documents.append(item)

    return sorted(documents)


# ============================================================
# Webhook validation
# ============================================================

def validate_webhook():
    if not WEBHOOK:
        raise RuntimeError(
            "DISCORD_DOCS_WEBHOOK secret is not configured."
        )

    parts = urlsplit(WEBHOOK)

    if parts.scheme != "https":
        raise RuntimeError(
            "Webhook URL must use HTTPS."
        )

    if parts.hostname not in (
        "discord.com",
        "discordapp.com"
    ):
        raise RuntimeError(
            "Invalid Discord webhook host."
        )

    if not parts.path.startswith("/api/webhooks/"):
        raise RuntimeError(
            "Invalid webhook path. "
            "Use the normal Discord Webhook URL, "
            "without the /github suffix."
        )

    if "/github" in parts.path.lower():
        raise RuntimeError(
            "The /github suffix must not be used "
            "with this Python publisher."
        )

    if len(parts.path.strip("/").split("/")) < 3:
        raise RuntimeError(
            "Webhook URL is incomplete."
        )


def webhook_url():
    parts = urlsplit(WEBHOOK)

    query = dict(parse_qsl(parts.query))
    query["wait"] = "true"

    return urlunsplit((
        parts.scheme,
        parts.netloc,
        parts.path,
        urlencode(query),
        ""
    ))


# ============================================================
# Message splitting
# ============================================================

def split_text(text, limit):
    chunks = []
    current = ""

    for line in text.splitlines(keepends=True):
        while len(line) > limit:
            if current:
                chunks.append(current)
                current = ""

            chunks.append(line[:limit])
            line = line[limit:]

        if len(current) + len(line) > limit:
            if current:
                chunks.append(current)

            current = line
        else:
            current += line

    if current:
        chunks.append(current)

    return chunks or ["Документ пуст."]


# ============================================================
# Discord request
# ============================================================

def send_message(content):
    if len(content) > 2000:
        raise RuntimeError(
            f"Message exceeds Discord limit: {len(content)} characters."
        )

    payload = {
        "content": content,
        "allowed_mentions": {
            "parse": []
        }
    }

    data = json.dumps(
        payload,
        ensure_ascii=False
    ).encode("utf-8")

    url = webhook_url()

    for attempt in range(MAX_RETRIES):
        request = urllib.request.Request(
            url,
            data=data,
            headers={
                "Content-Type": "application/json",
                "User-Agent": "HOE-Documentation-Publisher/1.0"
            },
            method="POST"
        )

        try:
            with urllib.request.urlopen(
                request,
                timeout=REQUEST_TIMEOUT
            ) as response:

                if response.status not in (200, 204):
                    raise RuntimeError(
                        f"Unexpected Discord HTTP status: "
                        f"{response.status}"
                    )

            time.sleep(MESSAGE_DELAY)
            return

        except urllib.error.HTTPError as error:
            response_body = error.read().decode(
                "utf-8",
                errors="replace"
            )

            # Rate limit.
            if error.code == 429:
                retry_after = error.headers.get(
                    "Retry-After"
                )

                try:
                    wait_time = float(retry_after)
                except (TypeError, ValueError):
                    try:
                        wait_time = float(
                            json.loads(response_body).get(
                                "retry_after",
                                3
                            )
                        )
                    except (ValueError, TypeError):
                        wait_time = 3

                wait_time = max(1, wait_time)

                print(
                    f"Discord rate limit. "
                    f"Waiting {wait_time:.1f} seconds."
                )

                time.sleep(wait_time + 1)
                continue

            # Temporary Discord/server errors.
            if error.code >= 500 and attempt < MAX_RETRIES - 1:
                wait_time = 3 * (attempt + 1)

                print(
                    f"Discord HTTP {error.code}. "
                    f"Retrying in {wait_time} seconds."
                )

                time.sleep(wait_time)
                continue

            # Cloudflare security block.
            if (
                error.code == 403
                and (
                    "1010" in response_body
                    or "error code: 1010" in response_body.lower()
                )
            ):
                raise RuntimeError(
                    "Discord/Cloudflare blocked the request "
                    "(HTTP 403, error 1010). "
                    "The request was rejected before the webhook "
                    "could publish the message. "
                    "Check the webhook URL and GitHub Actions "
                    "network restrictions. Changing Markdown "
                    "or document permissions will not fix this."
                )

            raise RuntimeError(
                f"Discord HTTP {error.code}: "
                f"{response_body[:700]}"
            )

        except urllib.error.URLError as error:
            if attempt == MAX_RETRIES - 1:
                raise RuntimeError(
                    f"Discord connection failed: {error.reason}"
                )

            wait_time = 3 * (attempt + 1)

            print(
                f"Connection error. "
                f"Retrying in {wait_time} seconds."
            )

            time.sleep(wait_time)


# ============================================================
# Document publishing
# ============================================================

def publish_document(path):
    document = Path(path).read_text(
        encoding="utf-8"
    )

    chunks = split_text(
        document,
        MAX_BODY
    )

    source_url = (
        f"https://github.com/{REPOSITORY}/blob/"
        f"{AFTER}/{path}"
    )

    print(
        f"Publishing {path}: "
        f"{len(chunks)} message(s)"
    )

    for index, chunk in enumerate(chunks, start=1):
        header = (
            f"📘 **HOE DOCUMENTATION**\n"
            f"**Документ:** `{path}`\n"
            f"**Часть:** {index}/{len(chunks)}\n"
            f"**Автор изменения:** {ACTOR}\n"
            f"**Commit:** `{COMMIT}`\n"
            f"<{source_url}>\n"
            f"━━━━━━━━━━━━━━━━━━\n"
        )

        message = header + chunk

        if len(message) > 2000:
            raise RuntimeError(
                f"Message too long for {path}, "
                f"part {index}: {len(message)} characters."
            )

        print(
            f"Sending {path}, "
            f"part {index}/{len(chunks)}..."
        )

        send_message(message)


# ============================================================
# Main
# ============================================================

def main():
    validate_webhook()

    if not AFTER:
        raise RuntimeError(
            "Missing target commit SHA."
        )

    print("HOE Documentation Publisher started.")
    print(f"Repository: {REPOSITORY}")
    print(f"Commit: {COMMIT}")
    print(f"Publish all: {PUBLISH_ALL}")

    documents = get_documents()

    if not documents:
        print("No changed Markdown documents found.")
        return

    print(
        f"Found {len(documents)} document(s)."
    )

    total_messages = 0

    for path in documents:
        document_text = Path(path).read_text(
            encoding="utf-8"
        )

        total_messages += len(
            split_text(document_text, MAX_BODY)
        )

    print(
        f"Estimated Discord messages: {total_messages}"
    )

    for document_index, path in enumerate(
        documents,
        start=1
    ):
        print(
            f"\nDocument {document_index}/{len(documents)}"
        )

        publish_document(path)

    print("\n===================================")
    print("HOE documentation publication completed.")
    print(f"Documents published: {len(documents)}")
    print(f"Messages sent: {total_messages}")
    print("===================================")


if __name__ == "__main__":
    try:
        main()

    except Exception as error:
        print(
            f"\nERROR: {error}",
            file=sys.stderr
        )
        sys.exit(1)
