
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode


WEBHOOK = os.environ.get("DISCORD_DOCS_WEBHOOK", "")
BEFORE = os.environ.get("BEFORE_SHA", "")
AFTER = os.environ.get("AFTER_SHA", "")
PUBLISH_ALL = os.environ.get("PUBLISH_ALL", "false").lower() == "true"
COMMIT = os.environ.get("COMMIT_SHA", "")[:7]
REPOSITORY = os.environ.get("REPOSITORY", "NooboGreenD/HOE_U")
ACTOR = os.environ.get("ACTOR", "GitHub Actions")

MAX_BODY = 1450
MESSAGE_DELAY = 2.1


def git_output(*args):
    return subprocess.check_output(
        ["git", *args],
        text=True
    ).strip()


def get_documents():
    if PUBLISH_ALL or not BEFORE or set(BEFORE) == {"0"}:
        output = git_output(
            "ls-tree", "-r", "--name-only", AFTER, "--", "docs/"
        )
    else:
        output = git_output(
            "diff", "--no-renames", "--name-only",
            "--diff-filter=ACM", BEFORE, AFTER, "--", "docs/"
        )

    return sorted(
        p for p in output.splitlines()
        if p.startswith("docs/") and p.lower().endswith(".md")
        and Path(p).is_file()
    )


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


def webhook_url():
    parts = urlsplit(WEBHOOK)
    query = dict(parse_qsl(parts.query))
    query["wait"] = "true"
    return urlunsplit((
        parts.scheme,
        parts.netloc,
        parts.path,
        urlencode(query),
        parts.fragment
    ))


def send_message(content):
    payload = {
        "content": content,
        "allowed_mentions": {"parse": []}
    }

    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        webhook_url(),
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    for attempt in range(5):
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                if response.status not in (200, 204):
                    raise RuntimeError(
                        f"Discord returned HTTP {response.status}"
                    )
            time.sleep(MESSAGE_DELAY)
            return

        except urllib.error.HTTPError as error:
            body = error.read().decode("utf-8", errors="replace")

            if error.code == 429:
                try:
                    retry = float(
                        json.loads(body).get("retry_after", 3)
                    )
                except (ValueError, TypeError):
                    retry = 3
                time.sleep(retry + 1)
                continue

            if error.code >= 500 and attempt < 4:
                time.sleep(3 * (attempt + 1))
                continue

            raise RuntimeError(
                f"Discord HTTP {error.code}: {body[:500]}"
            )

        except urllib.error.URLError as error:
            if attempt == 4:
                raise RuntimeError(
                    f"Discord connection failed: {error}"
                )
            time.sleep(3 * (attempt + 1))


def publish_document(path):
    text = Path(path).read_text(encoding="utf-8")
    chunks = split_text(text, MAX_BODY)
    source_url = (
        f"https://github.com/{REPOSITORY}/blob/{AFTER}/{path}"
    )

    print(f"Publishing {path}: {len(chunks)} message(s)")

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
                f"Discord message too long for {path}"
            )

        send_message(message)


def main():
    if not WEBHOOK:
        raise RuntimeError(
            "DISCORD_DOCS_WEBHOOK secret is not configured."
        )

    if not AFTER:
        raise RuntimeError("Missing target commit SHA.")

    documents = get_documents()

    if not documents:
        print("No changed Markdown documents found.")
        return

    print(f"Found {len(documents)} document(s).")

    for path in documents:
        publish_document(path)

    print("HOE documentation publication completed.")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"ERROR: {error}", file=sys.stderr)
        sys.exit(1)
