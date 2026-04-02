"""一键运行 pipeline：fetch → classify_and_score → build_weekly_digest"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import subprocess
import sys
import time
from typing import Any, Dict, List

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPTS_DIR = ROOT / "scripts"
LOGS_DIR = ROOT / "logs"


def today_str() -> str:
    return dt.date.today().isoformat()


def run_step(name: str, cmd: List[str], desc: str) -> Dict[str, Any]:
    """运行单步脚本"""
    result = {
        "name": name,
        "desc": desc,
        "status": "pending",
        "duration_s": 0,
        "output": "",
        "error": "",
    }

    print(f"\n{'='*60}")
    print(f"[STEP] {name} — {desc}")
    print(f"{'='*60}")

    start = time.time()
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=1200,
            cwd=str(ROOT),
            encoding="utf-8",
            errors="replace",
        )
        result["duration_s"] = round(time.time() - start, 2)
        result["output"] = proc.stdout
        result["error"] = proc.stderr

        if proc.returncode == 0:
            result["status"] = "success"
            print(proc.stdout)
        else:
            result["status"] = "failed"
            print(f"[STDERR] {proc.stderr}")
            print(f"[STDOUT] {proc.stdout}")

    except subprocess.TimeoutExpired:
        result["status"] = "timeout"
        result["duration_s"] = round(time.time() - start, 2)
        result["error"] = "超时 (>1200s)"
        print(f"[TIMEOUT] {name}")
    except Exception as e:
        result["status"] = "error"
        result["duration_s"] = round(time.time() - start, 2)
        result["error"] = str(e)
        print(f"[ERROR] {e}")

    return result


def save_status(results: List[Dict[str, Any]], label: str) -> pathlib.Path:
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    status = {
        "label": label,
        "timestamp": dt.datetime.now().isoformat(),
        "steps": results,
        "summary": {
            "total": len(results),
            "success": sum(1 for r in results if r["status"] == "success"),
            "failed": sum(1 for r in results if r["status"] in ("failed", "error", "timeout")),
        },
    }
    out_path = LOGS_DIR / f"pipeline_{label}.json"
    out_path.write_text(json.dumps(status, ensure_ascii=False, indent=2), encoding="utf-8")
    return out_path


def main() -> int:
    parser = argparse.ArgumentParser(description="AI Intel — 周刊 Pipeline")
    parser.add_argument("--week", default=None, help="周次: 2026-W14 或 W14")
    parser.add_argument("--from", dest="from_date", default=None, help="起始日期: 2026-03-30")
    parser.add_argument("--to", dest="to_date", default=None, help="结束日期: 2026-04-05")
    parser.add_argument("--days", type=int, default=None, help="回看天数: 30 (近一个月)")
    parser.add_argument("--step", default=None, choices=["fetch", "score", "digest"],
                        help="只运行某一步")
    args = parser.parse_args()

    # --days 转换为 --from / --to
    if args.days and not args.from_date:
        end = dt.date.today()
        start = end - dt.timedelta(days=args.days - 1)
        args.from_date = start.isoformat()
        args.to_date = end.isoformat()

    # 构建子命令参数
    extra_args = []
    if args.week:
        extra_args += ["--week", args.week]
    if args.from_date:
        extra_args += ["--from", args.from_date]
    if args.to_date:
        extra_args += ["--to", args.to_date]

    label = args.week or today_str()

    print(f"{'#'*60}")
    print(f"  AI Intel Weekly Pipeline — {label}")
    print(f"{'#'*60}")

    steps = [
        ("fetch", [sys.executable, str(SCRIPTS_DIR / "fetch_feeds.py")], "抓取 RSS 数据"),
        ("score", [sys.executable, str(SCRIPTS_DIR / "classify_and_score.py")] + extra_args, "分类 + LLM 评分"),
        ("digest", [sys.executable, str(SCRIPTS_DIR / "build_weekly_digest.py")] + extra_args, "生成周刊 (Markdown + HTML)"),
    ]

    # 如果指定了 --step，只运行那一步
    if args.step:
        steps = [(n, c, d) for n, c, d in steps if n == args.step]

    results = []
    for name, cmd, desc in steps:
        result = run_step(name, cmd, desc)
        results.append(result)

        if result["status"] in ("failed", "error", "timeout"):
            if name in ("fetch", "score"):
                print(f"\n[WARN] {name} 失败，跳过后续步骤")
                break
            print(f"[WARN] {name} 失败，继续")

    status_path = save_status(results, label)

    print(f"\n{'='*60}")
    print(f"  Pipeline 完毕")
    print(f"{'='*60}")
    for r in results:
        icon = {"success": "OK", "failed": "FAIL", "error": "ERR", "timeout": "TIME"}.get(r["status"], "??")
        print(f"  [{icon}] {r['name']:12s} {r['desc']:24s} ({r['duration_s']}s)")
    print(f"\n  日志: {status_path}")

    return 1 if any(r["status"] != "success" for r in results) else 0


if __name__ == "__main__":
    sys.exit(main())
