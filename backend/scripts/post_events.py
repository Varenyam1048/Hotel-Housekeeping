import argparse
import json
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

DEFAULT_FILE = Path(__file__).resolve().parents[2] / "sample" / "events.jsonl"


def post_event(api_url: str, line: str) -> tuple[int, str]:
    request = Request(
        f"{api_url.rstrip('/')}/api/booking-events",
        data=line.encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=10) as response:  # noqa: S310 - URL is supplied by staff.
            return response.status, response.read().decode("utf-8")
    except HTTPError as error:
        return error.code, error.read().decode("utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Post booking events one line at a time.")
    parser.add_argument("--file", type=Path, default=DEFAULT_FILE)
    parser.add_argument("--url", default="http://localhost:8000")
    args = parser.parse_args()

    for line_number, line in enumerate(args.file.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        event_id = json.loads(line)["event_id"]
        status, body = post_event(args.url, line)
        print(f"line {line_number} ({event_id}): HTTP {status} {body}")


if __name__ == "__main__":
    main()
