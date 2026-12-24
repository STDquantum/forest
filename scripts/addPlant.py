"""Forest 单条种植记录上传脚本。

用法
    python scripts/addPlant.py --help
    python scripts/addPlant.py --tree-type 177 \
        --start "2026-12-06T08:00:00+08:00" \
        --end "2026-12-06T10:00:00+08:00" --dry-run
    去掉 --dry-run 后提交。时间须带时区，结束时间必须早于提交时间。

取得当前账户凭证
    Chrome 扩展 ID 为 kjacjjdnoddnpbbcjilcajfhhbdhkpgk。
    在 Chrome 打开下列 Forest 设置页，然后打开该页的 DevTools Console
        chrome-extension://kjacjjdnoddnpbbcjilcajfhhbdhkpgk/src/options/index.html
    在这个扩展页面的 Console 中执行
        chrome.storage.local.get(["accessToken", "serverRegion", "user"])
            .then(({accessToken, serverRegion, user}) => console.log({
                authorization: "Bearer " + accessToken,
                serverRegion, userId: user?.id, name: user?.name
            }))
    上面的 JavaScript 是一条表达式，执行时把换行连接起来。
    accessToken 位于该扩展的 chrome.storage.local 中。
    将结果的 authorization 值写入本文件 AUTHORIZATION。
    scripts/updateJson.py 的 load_config() 内 Authorization 使用同一值。
    本文件 BASE_URL 对应中国区，取到凭证后核对 serverRegion 和账户 ID。
    如请求返回 401 或 403，先在 Forest 设置页正常刷新账户资料，
    待扩展完成令牌刷新后再次读取。需要重新登录时由用户完成登录。
    也可在该扩展 DevTools Network 中查看成功请求的 Authorization 请求头。
    用户在 2026-12-06 的原始对话中明确授权读取 Forest 当前 accessToken 并更新脚本。
    后续会话的代理应遵守其当前权限与审批要求。

种植接口及核对
    GET tree_types/unlocked 返回账户当前已解锁的树种，gid 是树种编号。
    POST plants 提交本脚本构造的 JSON，Authorization 使用 Bearer 令牌。
    提交前按目标月份传 from_date 和 to_date 读取 GET plants，避开已有种植时间。
    跨月时分月查询并按 id 合并。宽时间跨度的默认查询曾遗漏部分已有记录。
    提交后用同一月度范围按记录 ID 回查，核对 is_success、deleted、cheating。
    本脚本的命令行只上传单条记录，批量排期和服务端回查需另行执行。
"""

import argparse
import json
import re
import sys
from datetime import datetime, timezone

import requests

BASE_URL = 'https://forest-china.upwardsware.com/api/v1/'
AUTHORIZATION = "Bearer eyJraWQiOiIxZGQ3YzRjYi03ZmMwLTRhYWEtODhkMC0zMDE2NDgwNzkwZjciLCJhbGciOiJFUzI1NiJ9.eyJpc3MiOiJ1cHdhcmRzd2FyZS5zZWVrcmF1dGgiLCJhdWQiOiJ1cHdhcmRzd2FyZS5mb3Jlc3QiLCJzdWIiOiIyMjhjZWFkOS1mMmFkLTQ4MzgtYWFjMS1jNzBhMzNkOWMwOTYiLCJleHAiOjE3OTgxMTUwNTAsIm5iZiI6MTc5ODExMTQ1MCwiaWF0IjoxNzk4MTExNDUwLCJqdGkiOiIzNWQ4ZTMxNy1mZjA3LTQzNjktOTdhMC1iYzI3MmEwZTVkNjMiLCJzZXNzaW9uX2lkIjoiNTU3N2QzNWItMmRlOC00N2JlLTgxNWMtNGE5OWZkYmNiMmI2IiwibmFtZSI6IuaYr-Wwj-eskeS6hiIsImVtYWlsIjoiNDA1NzIwMzI5QHFxLmNvbSIsImJpcnRoZGF5IjoiMjAwNC0xMi0xMiAwMDowMDowMCBVVEMiLCJzc29fcHJvdmlkZXIiOiJzZWVrcmF1dGgiLCJzY29wZSI6Ii8ifQ.t2yD70Oe60Dm5VcQTdQM8XT4qPiNfd5UzqezAy7KnFYK-BWv6CmrYiSPVdez91vopza-DHLzwyZ0NKkH0DbAgg"
COOKIE = 'intercom-id-y1kzl408=1e27ac7c-76b2-47bb-8993-a0787d4b0916; intercom-device-id-y1kzl408=260d60b3-e173-4152-83c6-525644066c02'


def parse_time(value):
    # Python 3.10 accepts only 3 or 6 fractional digits. Forest trims trailing zeros.
    value = re.sub(r"(T\d\d:\d\d:\d\d\.)(\d+)", lambda m: m[1] + m[2][:6].ljust(6, "0"), value)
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
