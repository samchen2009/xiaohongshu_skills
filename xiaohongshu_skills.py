"""
xiaohongshu_skills：小红书定制能力（XHSAgent 继承 MobileAgent）。
- open_app / search：通过 XHSAgent 定制。
- 搜索关键词 → 筛选（排序/笔记类型=图文/发布时间）→ 解析结果列表 → 进笔记详情抓取 → 分享复制链接 → 输出 JSON。

命令行入口见 xiaohongshu_skills_cli.py。
"""

import json
import re
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from mobile_agent import MobileAgent

# 小红书 Android 包名
XHS_PACKAGE = "com.xingin.xhs"

# 排序选项
SORT_综合 = "综合"
SORT_最新 = "最新"
SORT_最多点赞 = "最多点赞"
SORT_最多评论 = "最多评论"

# 发布时间选项
PUBLISH_不限 = "不限"
PUBLISH_一天内 = "一天内"
PUBLISH_一周内 = "一周内"
PUBLISH_半年内 = "半年内"


def _log(msg: str) -> None:
    print(f"[xhs] {msg}", flush=True)


def _u():
    """获取当前设备单例（mobile_agent UIAutomator）。"""
    from mobile_agent.uiautomator import UIAutomator
    return UIAutomator.get_instance()


def _parse_bounds(bounds: Optional[str]) -> Optional[Tuple[int, int, int, int]]:
    if not bounds:
        return None
    m = re.match(r"\[(\d+),(\d+)\]\[(\d+),(\d+)\]", (bounds or "").strip())
    if not m:
        return None
    return (int(m.group(1)), int(m.group(2)), int(m.group(3)), int(m.group(4)))


# ----- XHSAgent -----

class XHSAgent(MobileAgent):
    """
    小红书定制扩展：继承 MobileAgent，定制 search()（默认搜索按钮「搜索」）、open()（无参打开小红书）。
    """
    _instance: Optional["XHSAgent"] = None

    @classmethod
    def init(cls, device: Optional[str] = None) -> MobileAgent:
        if cls._instance is not None:
            return cls._instance
        base = MobileAgent.init(device=device)
        cls._instance = cls(base.getUIAutomator())
        return cls._instance

    @classmethod
    def reset(cls) -> None:
        cls._instance = None

    def search(
        self,
        keyword: Optional[str] = None,
        *,
        input_resource_id: Optional[str] = None,
        search_button_text: Optional[str] = None,
        clear: bool = False,
        keyboard_done_text: Optional[str] = None,
        search_input: Optional[Dict[str, Any]] = None,
        search_button: Optional[Dict[str, Any]] = None,
    ) -> dict:
        return super().search(
            keyword,
            input_resource_id=input_resource_id,
            search_button_text=search_button_text or "搜索",
            clear=clear,
            keyboard_done_text=keyboard_done_text,
            search_input=search_input,
            search_button=search_button,
        )

    def open(
        self,
        app: str = XHS_PACKAGE,
        *,
        uri: Optional[str] = None,
        stop: bool = False,
        activity: Optional[str] = None,
    ) -> dict:
        return self.open_app(app, uri=uri, stop=stop, activity=activity)


def open_app(stop: bool = False) -> dict:
    """打开小红书。"""
    return XHSAgent.init().open(XHS_PACKAGE, stop=stop)


def search(
    keyword: str,
    input_resource_id: Optional[str] = None,
    search_button_text: Optional[str] = None,
    clear: bool = False,
    keyboard_done_text: Optional[str] = None,
    search_input: Optional[Dict[str, Any]] = None,
    search_button: Optional[Dict[str, Any]] = None,
) -> dict:
    """在小红书内执行搜索。"""
    return XHSAgent.init().search(
        keyword,
        input_resource_id=input_resource_id,
        search_button_text=search_button_text or "搜索",
        clear=clear,
        keyboard_done_text=keyboard_done_text,
        search_input=search_input,
        search_button=search_button,
    )


def ensure_search_page() -> dict:
    """
    打开小红书并进入搜索页，dump 解析后返回搜索框、搜索按钮位置。
    返回 {"ok": True, "result": {"search_input": {...}, "search_button": {...}}} 或错误 dict。
    """
    _log("ensure_search_page: 调用通用 ensure_search_page...")
    from mobile_agent import ensure_search_page as ma_ensure_search_page
    out = ma_ensure_search_page(app=XHS_PACKAGE, package=XHS_PACKAGE)
    r = out.get("result") or out.get("parsed") or {}
    _log(f"ensure_search_page: search_input={bool(r.get('search_input'))} search_button={bool(r.get('search_button'))}")
    return out


# ----- 筛选：排序 / 笔记类型 / 发布时间 -----

def apply_filters(
    sort_by: str = SORT_综合,
    publish_time: str = PUBLISH_不限,
) -> dict:
    """
    在搜索结果页打开筛选面板并设置：排序依据、笔记类型固定为「图文」、发布时间。
    若当前已为综合+不限，可先尝试点击「全部」或筛选图标打开面板，再按需点击。
    """
    u = _u()
    # 打开筛选面板：点击「全部」tab（搜索结果的顶部 tab）
    _log("apply_filters: 点击「全部」打开筛选...")
    u.click(text="全部")
    if not u.last_result.get("ok"):
        u.click(description="全部")
    time.sleep(0.8)
    # 排序依据
    if sort_by != SORT_综合:
        _log(f"apply_filters: 选择排序 {sort_by!r}")
        u.click(text=sort_by)
        if not u.last_result.get("ok"):
            u.click(description=sort_by)
        time.sleep(0.5)
    # 笔记类型：固定选「图文」
    _log("apply_filters: 选择笔记类型「图文」")
    u.click(text="图文")
    if not u.last_result.get("ok"):
        u.click(description="图文")
    time.sleep(0.5)
    # 发布时间
    if publish_time != PUBLISH_不限:
        _log(f"apply_filters: 选择发布时间 {publish_time!r}")
        u.click(text=publish_time)
        if not u.last_result.get("ok"):
            u.click(description=publish_time)
        time.sleep(0.5)
    # 点击「收起」关闭筛选面板，再进行内容 dump
    _log("apply_filters: 点击「收起」关闭筛选面板")
    u.click(text="收起")
    if not u.last_result.get("ok"):
        u.click(description="收起")
    time.sleep(0.8)
    return {"ok": True}


# ----- 结果页列表解析 -----

def _parse_search_result_xml(xml_str: str) -> List[Dict[str, Any]]:
    """
    解析搜索结果页 XML：识别笔记卡片（图片+标题+作者+点赞），仅保留图文笔记（content-desc 含「笔记」或不含「视频」）。
    返回 [{"title": str, "author": str, "likes": str, "center": (x,y), "bounds": ...}, ...]。
    """
    result: List[Dict[str, Any]] = []
    try:
        root = ET.fromstring(xml_str)
    except ET.ParseError:
        return result
    pkg = XHS_PACKAGE
    # 找 RecyclerView 下的 FrameLayout 卡片：含 ImageView + 标题 TextView + 作者 + 点赞数字
    # 卡片特征：RelativeLayout/FrameLayout 内 ImageView 较大，下方有标题、作者名、数字（赞）
    for node in root.iter():
        if (node.get("package") or "").strip() != pkg:
            continue
        cls = (node.get("class") or "").strip()
        if cls != "android.widget.FrameLayout" and "RelativeLayout" not in cls:
            continue
        b = _parse_bounds(node.get("bounds") or "")
        if not b or len(b) < 4:
            continue
        h = b[3] - b[1]
        w = b[2] - b[0]
        if h < 400 or h > 2200 or w < 300:
            continue
        # 排除顶部筛选、用户卡等：卡片内应有 ImageView + 标题 + 作者 + 点赞数
        # 使用海报大图（最大 ImageView）中心作为点击位置，避免点到错误区域
        has_image = False
        poster_bounds: Optional[List[int]] = None  # 最大封面图 bounds
        max_area = 0
        title = ""
        author = ""
        likes = ""
        desc = (node.get("content-desc") or "").strip()
        if "视频" in desc and "笔记" not in desc:
            continue
        for child in node.iter():
            if child.get("package") != pkg:
                continue
            ccls = (child.get("class") or "").strip()
            text = (child.get("text") or "").strip()
            cdesc = (child.get("content-desc") or "").strip()
            if "ImageView" in ccls:
                cb = _parse_bounds(child.get("bounds") or "")
                if cb and len(cb) >= 4:
                    area = (cb[2] - cb[0]) * (cb[3] - cb[1])
                    if area > 200000 and area > max_area:
                        max_area = area
                        has_image = True
                        poster_bounds = cb
            if ccls == "android.widget.TextView" and text:
                if text == "赞":
                    continue
                if re.match(r"^\d+$", text) and len(text) <= 6:
                    likes = text
                elif "天前" in text or "昨天" in text or "小时" in text:
                    pass
                elif len(text) > len(author) and len(text) < 30 and not author:
                    author = text
                elif len(text) > len(title) and len(text) > 10 and "笔记" not in text and "粉丝" not in text:
                    title = text
        if has_image and (title or author):
            if poster_bounds and len(poster_bounds) >= 4:
                cx = (poster_bounds[0] + poster_bounds[2]) // 2
                cy = (poster_bounds[1] + poster_bounds[3]) // 2
            else:
                cx = (b[0] + b[2]) // 2
                cy = (b[1] + b[3]) // 2
            result.append({
                "title": title or "",
                "author": author or "",
                "likes": likes or "",
                "center": (cx, cy),
                "bounds": b,
            })
    # 按 y 排序去重（同卡片可能被多层级匹配）
    seen_centers: set = set()
    unique: List[Dict[str, Any]] = []
    for item in sorted(result, key=lambda x: (x["center"][1], x["center"][0])):
        key = (item["center"][0] // 100, item["center"][1] // 100)
        if key in seen_centers:
            continue
        seen_centers.add(key)
        unique.append(item)
    return unique


def _find_click_by_title_in_xml(
    xml_str: str, target_title: str, target_author: str = ""
) -> Optional[Tuple[int, int]]:
    """
    在搜索结果页 XML 中根据标题（和可选作者）找到对应笔记卡片的可点击位置（海报中心）。
    用于返回列表后根据标题精确点击，避免点到搜索中间页或错位。
    匹配规则：卡片内标题与 target_title 有包含关系或一致即视为匹配；有 target_author 时也需一致或包含。
    """
    cards = _parse_search_result_xml(xml_str)
    t_title = (target_title or "").strip()
    t_author = (target_author or "").strip()
    for card in cards:
        c_title = (card.get("title") or "").strip()
        c_author = (card.get("author") or "").strip()
        if not t_title and not t_author:
            continue
        title_ok = (not t_title) or (t_title in c_title or c_title in t_title or t_title == c_title)
        author_ok = (not t_author) or (t_author in c_author or c_author in t_author or t_author == c_author)
        if title_ok and author_ok:
            center = card.get("center")
            if center and len(center) >= 2:
                return (int(center[0]), int(center[1]))
    # 未匹配时打日志：目标与当前页卡片标题列表，便于排查
    current_titles = [(c.get("title") or "")[:50] for c in cards[:8]]
    _log(
        f"_find_click_by_title_in_xml: 未匹配到卡片 | 目标 title={t_title[:50]!r} author={t_author[:20]!r} | "
        f"当前页卡片数={len(cards)} 前几条 title={current_titles!r}"
    )
    return None


def get_note_click_targets(limit: int = 20) -> dict:
    """
    从当前搜索结果页 dump 解析笔记卡片，返回前 limit 条可点击位置。
    若一屏不足则下滑再解析合并去重。
    """
    _log(f"get_note_click_targets: limit={limit}")
    u = _u()
    all_items: List[Dict[str, Any]] = []
    seen_keys: set = set()
    win = u.window_size()
    w = (win.get("result") or {}).get("width") or 540
    h = (win.get("result") or {}).get("height") or 960
    for _ in range(5):
        u.dump()
        out = u.last_result
        if not out.get("ok"):
            _log("get_note_click_targets: dump 失败")
            return out
        xml_str = (out.get("result") or {}).get("xml") or ""
        if not xml_str:
            return {"ok": False, "error": "no_xml", "detail": "dump 无 xml"}
        items = _parse_search_result_xml(xml_str)
        added = 0
        for item in items:
            key = (item["center"][0], item["center"][1])
            if key in seen_keys:
                continue
            seen_keys.add(key)
            all_items.append(item)
            added += 1
            if len(all_items) >= limit:
                break
        _log(f"get_note_click_targets: 本屏 {len(items)} 条，累计 {len(all_items)} 条")
        if len(all_items) >= limit:
            break
        u.swipe(w // 2, int(h * 0.7), w // 2, int(h * 0.3), duration=0.25)
        time.sleep(1.0)
    targets = all_items[:limit]
    _log(f"get_note_click_targets: 返回 {len(targets)} 条")
    return {"ok": True, "result": targets}


# ----- 笔记详情解析 -----

def _parse_note_detail_xml(xml_str: str) -> Dict[str, Any]:
    """
    解析笔记详情页 XML：标题、正文、作者、地点、点赞数、收藏数、评论数。
    返回 {"title": "", "content": "", "author": "", "location": "", "like_count": "", "collect_count": "", "comment_count": ""}。
    """
    out: Dict[str, Any] = {
        "title": "",
        "content": "",
        "author": "",
        "location": "",
        "like_count": "",
        "collect_count": "",
        "comment_count": "",
    }
    try:
        root = ET.fromstring(xml_str)
    except ET.ParseError:
        return out
    pkg = XHS_PACKAGE
    content_texts: List[Tuple[int, str]] = []  # (y, text) for noteContentLayout area
    for node in root.iter():
        if (node.get("package") or "").strip() != pkg:
            continue
        rid = (node.get("resource-id") or "").strip()
        text = (node.get("text") or "").strip()
        desc = (node.get("content-desc") or "").strip()
        b = _parse_bounds(node.get("bounds") or "")
        y = b[1] if b and len(b) >= 4 else 0
        if "nickNameTV" in rid and text:
            out["author"] = text
        if desc and ("昨天" in desc or "天前" in desc or "今天" in desc or "分钟" in desc) and not out["location"]:
            out["location"] = desc
        if desc:
            if desc.startswith("点赞 ") and not out["like_count"]:
                out["like_count"] = desc.replace("点赞 ", "").strip()
            elif desc.startswith("收藏 ") and not out["collect_count"]:
                out["collect_count"] = desc.replace("收藏 ", "").strip()
            elif desc.startswith("评论 ") and not out["comment_count"]:
                out["comment_count"] = desc.replace("评论 ", "").strip()
        if node.get("class") != "android.widget.TextView":
            continue
        if "猜你想搜" in text or "说点什么" in text or "不喜欢" in text:
            continue
        if 1700 <= y <= 2200:
            content_texts.append((y, text.replace("&#10;", "\n").strip()))
    content_texts.sort(key=lambda x: x[0])
    for _, t in content_texts:
        if not out["title"] and len(t) >= 3 and len(t) <= 200:
            out["title"] = t
        elif len(t) > len(out["content"] or ""):
            out["content"] = t
    if not out["title"] and out["content"]:
        first_line = out["content"].split("\n")[0][:100]
        out["title"] = first_line + ("..." if len(out["content"].split("\n")[0]) > 100 else "")
    return out


def parse_note_detail_xml(xml_str: str) -> Dict[str, Any]:
    """公开：解析笔记详情页 XML。"""
    return _parse_note_detail_xml(xml_str)


def _parse_note_detail_from_xml_list(xml_list: List[str]) -> Dict[str, Any]:
    """
    从滑到底后的多屏 xml_list 解析笔记详情，合并全文。
    首屏用于 title/author/点赞等；每屏的正文区域文本拼接为 content。
    """
    if not xml_list:
        return _parse_note_detail_xml("")
    first = _parse_note_detail_xml(xml_list[0])
    if len(xml_list) == 1:
        return first
    content_parts: List[str] = []
    pkg = XHS_PACKAGE
    for xml_str in xml_list:
        try:
            root = ET.fromstring(xml_str)
        except ET.ParseError:
            continue
        content_texts: List[Tuple[int, str]] = []
        for node in root.iter():
            if (node.get("package") or "").strip() != pkg:
                continue
            if node.get("class") != "android.widget.TextView":
                continue
            text = (node.get("text") or "").strip().replace("&#10;", "\n")
            if not text or "猜你想搜" in text or "说点什么" in text or "不喜欢" in text:
                continue
            b = _parse_bounds(node.get("bounds") or "")
            y = b[1] if b and len(b) >= 4 else 0
            if 400 <= y <= 2200:
                content_texts.append((y, text))
        content_texts.sort(key=lambda x: x[0])
        part = "\n".join(t for _, t in content_texts)
        if part.strip():
            content_parts.append(part.strip())
    if content_parts:
        first["content"] = "\n\n".join(content_parts)
    return first


def _is_note_image_text(detail_xml: str) -> bool:
    """
    根据详情页 XML 判断是否为图文笔记；若为视频/直播等则返回 False，调用方应 press(back) 退出。
    非图文特征：VideoView/TextureView、播放控件、直播页（直播介绍/直播间/人气榜）等。
    """
    if not (detail_xml or detail_xml.strip()):
        return True
    try:
        root = ET.fromstring(detail_xml)
    except ET.ParseError:
        return True
    pkg = XHS_PACKAGE
    for node in root.iter():
        if (node.get("package") or "").strip() != pkg:
            continue
        cls = (node.get("class") or "").strip()
        rid = (node.get("resource-id") or "").strip().lower()
        desc = (node.get("content-desc") or "").strip()
        text = (node.get("text") or "").strip()
        # 视频页典型控件
        if "videoview" in cls or "textureview" in cls or "surfaceview" in cls:
            return False
        if "video" in rid or "player" in rid or "play" in rid or "exoplayer" in rid:
            return False
        if desc in ("播放", "暂停", "视频", "全屏") or text in ("播放", "暂停", "全屏"):
            return False
        if rid and ("video" in rid or "play" in rid) and (desc == "视频" or text == "播放"):
            return False
        # 直播页：直播介绍、欢迎来到直播间、人气榜 等（见 mocks/live.xml）
        if "直播" in text or "直播" in desc or "直播间" in text or "直播间" in desc:
            return False
        if desc == "人气榜" or text == "人气榜":
            return False
    return True


# ----- 分享面板与剪贴板 -----

def _get_clipboard() -> str:
    """
    通过 adb shell 读取系统剪贴板内容。
    正确命令为：adb shell cmd clipboard get-primary（注意是 cmd 空格 clipboard，不是直接 clipboard）。
    部分机型/ROM 会限制 shell 访问剪贴板，返回 inaccessible or not found，此时需借助剪贴板类应用或其它方式。
    """
    u = _u()

    def try_cmd(cmd: str) -> str:
        u.shell(cmd)
        res = u.last_result
        if not res.get("ok"):
            return ""
        raw = (res.get("result") or {}).get("output") or ""
        raw = raw.strip()
        if not raw:
            return ""
        # 设备限制或命令不存在时的常见输出，不要当作剪贴板内容
        _err = raw.lower()
        if "inaccessible or not found" in _err or "no shell command implementation" in _err:
            return ""
        if "not found" in raw and "clipboard" in _err:
            return ""
        # 输出可能带 "Clipboard primary clip: ..." 或 "Primary clip: ..." 或直接是内容
        for sep in ("Clipboard primary clip:", "Primary clip:", "clipboard:", ":"):
            if sep in raw:
                for line in raw.split("\n"):
                    if sep in line:
                        out = line.split(sep, 1)[-1].strip()
                        if out and not out.startswith("null"):
                            if "no shell command implementation" not in out.lower():
                                return out
                        break
        if "no shell command implementation" in raw.lower():
            return ""
        return raw

    # 1) Android 10+ 官方：cmd clipboard get-primary（部分机型返回 No shell command implementation）
    out = try_cmd("cmd clipboard get-primary")
    if out:
        return out
    out = try_cmd("cmd clipboard get-primary 2>&1")
    if out:
        return out

    # 2) 备用：content provider（部分 ROM 可用）
    u.shell("content query --uri content://clipboard/clip")
    res = u.last_result
    if res.get("ok"):
        raw = (res.get("result") or {}).get("output") or ""
        for line in raw.split("\n"):
            if "text=" in line:
                parts = line.split("text=", 1)
                if len(parts) > 1:
                    text = parts[1].split(",")[0].strip()
                    if text.startswith("'") and text.endswith("'"):
                        text = text[1:-1]
                    if text and not text.startswith("null"):
                        return text

    # 3) uiautomator2：直接 d.clipboard 读取
    try:
        dev = getattr(u, "_dev", None)
        d = getattr(dev, "_d", None) if dev else None
        if d is not None and hasattr(d, "clipboard"):
            text = d.clipboard
            if isinstance(text, str) and text.strip():
                if "no shell command implementation" not in text.lower() and "inaccessible" not in text.lower():
                    _log("_get_clipboard: 通过 u2 d.clipboard 读取成功")
                    return text.strip()
    except Exception as e:
        _log("_get_clipboard: u2 clipboard 失败: %s" % (e,))

    _log(
        "_get_clipboard: 未能读取剪贴板（已尝试 cmd clipboard、content provider、u2 d.clipboard）。"
    )
    return ""


def open_share_and_copy_link() -> dict:
    """
    当前页为笔记详情时：点击右上角分享(moreOperateIV) → 点击「复制链接」→ 读取剪贴板。
    点击「复制链接」后分享面板会自动关闭。
    返回 {"ok": True, "result": {"link": str}} 或 {"ok": False, ...}。
    """
    u = _u()
    _log("open_share_and_copy_link: 点击分享...")
    u.click(resource_id="com.xingin.xhs:id/moreOperateIV")
    if not u.last_result.get("ok"):
        u.click(description="分享")
    time.sleep(1.0)
    _log("open_share_and_copy_link: 点击复制链接...")
    u.click(text="复制链接")
    if not u.last_result.get("ok"):
        u.click(description="复制链接")
    time.sleep(0.8)
    link = _get_clipboard()
    if link:
        _log(f"open_share_and_copy_link: 剪贴板读取成功 长度={len(link)} 前80字={link[:80]!r}")
    else:
        _log("open_share_and_copy_link: 剪贴板为空或读取失败")
    # 若剪贴板内容是 shell 报错等，不当作有效链接
    if link and ("no shell command implementation" in link.lower() or "inaccessible or not found" in link.lower() or "not found" in link.lower() and "clipboard" in link.lower()):
        _log("open_share_and_copy_link: 剪贴板内容疑似错误信息，已忽略")
        link = ""
    # 点击「复制链接」后分享面板会自动关闭，无需再点关闭
    return {"ok": True, "result": {"link": link or ""}}


# ----- 主流程 dump_notes -----

def dump_notes(
    keyword: str,
    *,
    sort_by: str = SORT_综合,
    publish_time: str = PUBLISH_不限,
    limit: int = 20,
    output_json: Optional[str] = None,
) -> dict:
    """
    完整流程：
    1. 搜索结果出来
    2. dump 当前页，解析本屏笔记卡片
    3. 逐条：点击笔记 → 进入详情 → 获取分享链接 → 返回上一页 → 点击下一条
    4. 当前页所有笔记抓完后，滑动下一页，重复 2～5，笔记按 link 去重
    5. 直到抓满 limit 条（默认 20）。
    """
    _log(f"dump_notes: keyword={keyword!r} sort_by={sort_by} publish_time={publish_time} limit={limit}")
    open_app()
    time.sleep(2)
    page_out = ensure_search_page()
    if not page_out.get("ok"):
        _log(f"dump_notes: ensure_search_page 失败 {page_out}")
        return page_out
    page_el = page_out.get("result") or {}
    search(keyword, search_input=page_el.get("search_input"), search_button=page_el.get("search_button"))
    time.sleep(2.5)
    apply_filters(sort_by=sort_by, publish_time=publish_time)
    time.sleep(1.5)

    u = _u()
    win = u.window_size()
    w = (win.get("result") or {}).get("width") or 540
    h = (win.get("result") or {}).get("height") or 960
    notes: List[Dict[str, Any]] = []
    seen_links: set = set()
    seen_card_key: set = set()  # (author, title[:80]) 用于本屏/跨屏去重，避免重复点击同一笔记
    max_swipes = 15

    for _ in range(max_swipes):
        if len(notes) >= limit:
            break
        # 2. dump 当前页
        _log("dump_notes: dump 当前页")
        u.dump()
        dump_out = u.last_result
        if not dump_out.get("ok"):
            _log("dump_notes: dump 失败")
            break
        xml_str = (dump_out.get("result") or {}).get("xml") or ""
        if not xml_str:
            break
        cards = _parse_search_result_xml(xml_str)
        if not cards:
            _log("dump_notes: 本屏无新笔记，滑动下一页")
            u.swipe(w // 2, int(h * 0.7), w // 2, int(h * 0.3), duration=0.25)
            time.sleep(1.2)
            continue
        first_titles = [(c.get("title") or "")[:35] for c in cards[:5]]
        _log(f"dump_notes: 本屏解析到 {len(cards)} 条卡片，前几条 title={first_titles!r}")

        # 当前页 XML：首次用上面 dump 的；每次返回后重新 dump，再根据标题找可点击位置，避免点到搜索中间页
        current_xml = xml_str

        # 3～4. 逐条点击进入详情、取链接、返回、再点下一条
        for card in cards:
            if len(notes) >= limit:
                break
            # 去重：同一笔记可能在不同屏出现，用列表上的 title+author 粗判
            card_key = ((card.get("author") or "").strip(), (card.get("title") or "")[:80])
            if card_key in seen_card_key:
                continue
            # 根据标题（和作者）在当前页 XML 中查找可点击位置，避免返回后坐标错乱或进入搜索中间页
            xy = _find_click_by_title_in_xml(
                current_xml,
                card.get("title") or "",
                card.get("author") or "",
            )
            if xy is None:
                _log(f"dump_notes: 未找到标题匹配的卡片，跳过 title={((card.get('title') or '')[:50])!r} author={((card.get('author') or '')[:20])!r}")
                continue
            cx, cy = xy
            _log(f"dump_notes: 点击笔记进入详情（当前已抓 {len(notes)}/{limit}）")
            u.click(x=cx, y=cy)
            time.sleep(2.0)
            u.dump()
            detail_dump = u.last_result
            detail: Dict[str, Any] = {
                "title": "",
                "content": "",
                "author": "",
                "location": "",
                "comment_count": "",
                "collect_count": "",
                "like_count": "",
                "link": None,
                "error": None,
            }
            if detail_dump.get("ok"):
                detail_xml = (detail_dump.get("result") or {}).get("xml") or ""
                if detail_xml:
                    if not _is_note_image_text(detail_xml):
                        _log("dump_notes: 非图文笔记（视频/直播等），press(back) 退出")
                        seen_card_key.add(card_key)
                        u.press(key="back")
                        time.sleep(1.0)
                        u.dump()
                        if u.last_result.get("ok"):
                            current_xml = (u.last_result.get("result") or {}).get("xml") or current_xml
                        continue
                    # 图文笔记：仅用当前屏解析，不滑到底
                    parsed = _parse_note_detail_xml(detail_xml)
                    detail["title"] = parsed.get("title") or ""
                    detail["content"] = parsed.get("content") or ""
                    detail["author"] = parsed.get("author") or ""
                    detail["location"] = parsed.get("location") or ""
                    detail["like_count"] = parsed.get("like_count") or ""
                    detail["collect_count"] = parsed.get("collect_count") or ""
                    detail["comment_count"] = parsed.get("comment_count") or ""
            link_out = open_share_and_copy_link()
            if link_out.get("ok"):
                detail["link"] = (link_out.get("result") or {}).get("link") or ""
            else:
                detail["error"] = "copy_link_failed"

            link = detail.get("link") or ""

            # 按 link 去重：若链接已存在则不加入；无论是否加入，该卡片都视为已点过，下滑后不再点
            if link and link in seen_links:
                _log("dump_notes: 跳过重复链接")
                seen_card_key.add(card_key)
            else:
                if link:
                    seen_links.add(link)
                seen_card_key.add(card_key)
                notes.append(detail)
                # 打印抓取到的分享链接
                if link:
                    _log(f"dump_notes: 分享链接 [{len(notes)}] {link}")
                else:
                    _log(f"dump_notes: 分享链接 [{len(notes)}] (未获取到)")

            # 复制链接后仍在详情页，用 press(back) 返回列表（与 uiautomator_android_cli press/back 一致）
            _log("dump_notes: press(back) 返回列表...")
            u.press(key="back")
            time.sleep(1.0)
            u.dump()
            dump_after = u.last_result
            if dump_after.get("ok"):
                current_xml = (dump_after.get("result") or {}).get("xml") or current_xml
                cards_after = _parse_search_result_xml(current_xml)
                _log(f"dump_notes: 回到列表后解析到 {len(cards_after)} 条卡片，前几条 title={[(c.get('title') or '')[:35] for c in cards_after[:5]]!r}")
            else:
                _log("dump_notes: 回到列表后 dump 失败，沿用上一帧 XML")

        if len(notes) >= limit:
            break
        # 6. 滑动下一页，继续 2～5
        _log("dump_notes: 滑动下一页")
        u.swipe(w // 2, int(h * 0.7), w // 2, int(h * 0.3), duration=0.25)
        time.sleep(1.2)

    if output_json:
        Path(output_json).write_text(json.dumps(notes, ensure_ascii=False, indent=2), encoding="utf-8")
        _log(f"dump_notes: 已写入 {output_json}，共 {len(notes)} 条")
    return {"ok": True, "result": {"notes": notes}}


def parse_search_result_xml(xml_str: str) -> List[Dict[str, Any]]:
    """公开：解析搜索结果页 XML（可用于离线 mock 文件）。"""
    return _parse_search_result_xml(xml_str)
