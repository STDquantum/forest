import argparse
import json
import sys
from datetime import datetime, timezone

import requests

BASE_URL = 'https://forest-china.upwardsware.com/api/v1/'
AUTHORIZATION = 'Bearer eyJraWQiOiIxZGQ3YzRjYi03ZmMwLTRhYWEtODhkMC0zMDE2NDgwNzkwZjciLCJhbGciOiJFUzI1NiJ9.eyJpc3MiOiJ1cHdhcmRzd2FyZS5zZWVrcmF1dGgiLCJhdWQiOiJ1cHdhcmRzd2FyZS5mb3Jlc3QiLCJzdWIiOiIyMjhjZWFkOS1mMmFkLTQ4MzgtYWFjMS1jNzBhMzNkOWMwOTYiLCJleHAiOjE3OTY0OTYyNTMsIm5iZiI6MTc5NjQ5MjY1MywiaWF0IjoxNzk2NDkyNjUzLCJqdGkiOiI4NzI4YWMxMi1hZDJmLTQ5NWQtOGJkNi1jMGY5ZDRmNWQ5OTYiLCJzZXNzaW9uX2lkIjoiNTU3N2QzNWItMmRlOC00N2JlLTgxNWMtNGE5OWZkYmNiMmI2IiwibmFtZSI6IuaYr-Wwj-eskeS6hiIsImVtYWlsIjoiNDA1NzIwMzI5QHFxLmNvbSIsImJpcnRoZGF5IjoiMjAwNC0xMi0xMiAwMDowMDowMCBVVEMiLCJzc29fcHJvdmlkZXIiOiJzZWVrcmF1dGgiLCJzY29wZSI6Ii8ifQ.E0F42mDcQvdYfcj0VWKAyAcxiZg-OddnB57V0LpiP8gAp2oZXBN1rWUpy68DPP6yROJb7wd9c-3_196WNOGiWA'
COOKIE = 'intercom-id-y1kzl408=1e27ac7c-76b2-47bb-8993-a0787d4b0916; intercom-device-id-y1kzl408=260d60b3-e173-4152-83c6-525644066c02'


def parse_time(value):
    try:
        timestamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise argparse.ArgumentTypeError("请使用 ISO 8601 时间") from exc
    if timestamp.utcoffset() is None:
        raise argparse.ArgumentTypeError("时间需要包含时区，例如 +08:00")
    return timestamp.astimezone(timezone.utc)


def format_time(timestamp):
    return timestamp.isoformat(timespec="milliseconds").replace("+00:00", "Z")


def make_payload(tree_type, start, end, tag, note, now):
    duration = (end - start).total_seconds()
    # Match the Chrome extension's tree count and phases for a completed session.
    tree_count = min(4, max(1, int(duration // 1800)))
    return {
        "plant": {
            "tree_type_gid": tree_type,
            "start_time": format_time(start),
            "end_time": format_time(end),
            "tag": tag,
            "note": note,
            "is_success": True,
            "updated_at": format_time(now),
            "trees": [
                {"tree_type": tree_type, "is_dead": False, "phase": 4 + index}
                for index in range(tree_count)
            ],
        }
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="按 Forest 扩展格式上传一条成功种植记录")
    parser.add_argument("--tree-type", required=True, type=int, help="树种 GID")
    parser.add_argument("--start", required=True, type=parse_time, help="带时区的开始时间")
    parser.add_argument("--end", required=True, type=parse_time, help="带时区的结束时间")
    parser.add_argument(
        "--updated-at", type=parse_time,
        help="带时区的记录更新时间，默认当前时间，可早于计划结束时间",
    )
    parser.add_argument("--tag", type=int, default=0, help="标签 ID，默认 0")
    parser.add_argument("--note", default="", help="备注")
    parser.add_argument("--dry-run", action="store_true", help="显示请求体，不联网")
    args = parser.parse_args(argv)

    now = datetime.now(timezone.utc)
    if args.tree_type < 0 or args.tag < 0:
        parser.error("树种 GID 和标签 ID 必须是非负整数")
    if args.start >= args.end:
        parser.error("开始时间须早于结束时间")
    if args.end >= now:
        parser.error("结束时间须早于当前提交时间")

    updated_at = args.updated_at if args.updated_at is not None else now
    payload = make_payload(
        args.tree_type, args.start, args.end, args.tag, args.note, updated_at,
    )
    if args.dry_run:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0

    try:
        response = requests.post(
            BASE_URL.rstrip("/") + "/plants",
            headers={
                "Accept": "application/json",
                "Authorization": AUTHORIZATION,
                "Cookie": COOKIE,
                "Origin": "chrome-extension://kjacjjdnoddnpbbcjilcajfhhbdhkpgk",
            },
            json=payload,
            timeout=30,
            allow_redirects=False,
        )
    except requests.RequestException:
        print("未收到服务器响应，上传结果未知。请先核对账户记录再重试。", file=sys.stderr)
        return 1

    if not 200 <= response.status_code < 300:
        print(f"服务器返回 HTTP {response.status_code}。", file=sys.stderr)
        return 1

    try:
        result = response.json()
    except ValueError:
        result = None
    plant_id = result.get("id") if isinstance(result, dict) else None
    if plant_id is None:
        print(f"上传成功，HTTP {response.status_code}。")
    else:
        print(f"上传成功，种植记录 ID 为 {plant_id}。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
