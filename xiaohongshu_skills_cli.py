#!/usr/bin/env python3
"""
XHSAgent 命令行入口：调用小红书定制能力（open、search、dump-notes、parse-search-result-xml、parse-note-xml）。
依赖：mobile_agent、uiautomator_android（与 pdd_skills 相同）。
"""
import argparse
import json
import sys
from pathlib import Path
from typing import Any

_repo = Path(__file__).resolve().parent.parent
if str(_repo) not in sys.path:
    sys.path.insert(0, str(_repo))

from xiaohongshu_skills import (
    PUBLISH_不限,
    PUBLISH_一天内,
    PUBLISH_一周内,
    PUBLISH_半年内,
    SORT_综合,
    SORT_最新,
    SORT_最多点赞,
    SORT_最多评论,
    dump_notes,
    ensure_search_page,
    get_note_click_targets,
    open_app,
    parse_note_detail_xml,
    parse_search_result_xml,
    search,
)


def main() -> int:
    parser = argparse.ArgumentParser(description="xiaohongshu_skills 命令行（XHSAgent）")
    parser.add_argument("--json", action="store_true", help="输出 JSON")
    parser.add_argument("--device", "-d", default=None, help="设备：Android 序列号或 IP:port，省略则自动检测")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("open", help="打开小红书").add_argument("--stop", action="store_true", help="先结束再启动")
    sub.add_parser("ensure-search-page", help="打开小红书并进入搜索页")
    p_search = sub.add_parser("search", help="在应用内搜索")
    p_search.add_argument("keyword", help="搜索关键词")
    p_dump = sub.add_parser("dump-notes", help="搜索关键词并 dump 前 N 条笔记到 JSON")
    p_dump.add_argument("keyword", help="搜索关键词")
    p_dump.add_argument("--sort-by", dest="sort_by", default=SORT_综合,
                        choices=[SORT_综合, SORT_最新, SORT_最多点赞, SORT_最多评论],
                        help="排序依据，默认综合")
    p_dump.add_argument("--publish-time", dest="publish_time", default=PUBLISH_不限,
                        choices=[PUBLISH_不限, PUBLISH_一天内, PUBLISH_一周内, PUBLISH_半年内],
                        help="发布时间，默认不限")
    p_dump.add_argument("--limit", type=int, default=20, help="最多抓取条数")
    p_dump.add_argument("--output", "-o", dest="output", default=None, help="输出 JSON 文件路径")
    p_click = sub.add_parser("get-note-click-targets", help="从当前搜索结果页解析可点击笔记位置")
    p_click.add_argument("--limit", type=int, default=20, help="最多返回条数")
    p_parse_sr = sub.add_parser("parse-search-result-xml", help="解析本地搜索结果页 XML（无需设备）")
    p_parse_sr.add_argument("file", help="search_result.xml 文件路径")
    p_parse_note = sub.add_parser("parse-note-xml", help="解析本地笔记详情 XML（无需设备）")
    p_parse_note.add_argument("file", help="note.xml 文件路径")

    args = parser.parse_args()
    use_json = args.json

    def out(obj: Any) -> None:
        if use_json:
            print(json.dumps(obj, ensure_ascii=False, indent=2))
        else:
            if isinstance(obj, dict) and "ok" in obj:
                if not obj.get("ok"):
                    print("error:", obj.get("error"), obj.get("detail", ""), file=sys.stderr)
                    return
                obj = obj.get("result")
            if obj is not None:
                print(json.dumps(obj, ensure_ascii=False, indent=2))
            else:
                print("ok")

    try:
        need_device = args.command in (
            "open", "ensure-search-page", "search", "dump-notes", "get-note-click-targets",
        )
        if need_device:
            from mobile_agent import init as mobile_init
            mobile_init(device=args.device)
        if args.command == "open":
            out(open_app(stop=getattr(args, "stop", False)))
        elif args.command == "ensure-search-page":
            out(ensure_search_page())
        elif args.command == "search":
            page_out = ensure_search_page()
            if not page_out.get("ok"):
                out(page_out)
                return 1
            page_el = page_out.get("result") or {}
            out(search(args.keyword, search_input=page_el.get("search_input"), search_button=page_el.get("search_button")))
        elif args.command == "dump-notes":
            out(dump_notes(
                args.keyword,
                sort_by=getattr(args, "sort_by", SORT_综合),
                publish_time=getattr(args, "publish_time", PUBLISH_不限),
                limit=getattr(args, "limit", 20),
                output_json=getattr(args, "output", None),
            ))
        elif args.command == "get-note-click-targets":
            out(get_note_click_targets(limit=getattr(args, "limit", 20)))
        elif args.command == "parse-search-result-xml":
            xml_str = Path(args.file).read_text(encoding="utf-8")
            out(parse_search_result_xml(xml_str))
        elif args.command == "parse-note-xml":
            xml_str = Path(args.file).read_text(encoding="utf-8")
            out(parse_note_detail_xml(xml_str))
    except Exception as e:
        err = {"ok": False, "error": type(e).__name__, "detail": str(e)}
        if use_json:
            print(json.dumps(err, ensure_ascii=False, indent=2))
        else:
            print("error:", e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
