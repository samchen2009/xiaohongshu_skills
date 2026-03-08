# xiaohongshu_skills（小红书 XHSAgent）

本技能描述 **xiaohongshu_skills_cli.py** 的用法，用于在小红书 App 上执行打开、搜索、筛选、**抓取图文笔记列表与分享链接并输出 JSON**。

## 架构

- **XHSAgent** 继承 **MobileAgent**，使用 **UIAutomator**（底层为 **UIAutomatorAndroid**）。
- 命令行入口：`xiaohongshu_skills_cli.py`；依赖见 `requirements.txt`（含 mobile_agent、uiautomator_android）。

## 运行方式

在仓库根目录（skills）或 xiaohongshu_skills 目录下均可（需保证 PYTHONPATH 含父目录或 mobile_agent/uiautomator_android）：

```bash
python xiaohongshu_skills/xiaohongshu_skills_cli.py <command> [args]
# 或
PYTHONPATH=. python xiaohongshu_skills/xiaohongshu_skills_cli.py <command> [args]
```

## 命令

| 命令 | 说明 |
|------|------|
| `open` | 打开小红书（可选 `--stop` 先结束再启动） |
| `ensure-search-page` | 打开小红书并进入搜索页 |
| `search KEYWORD` | 在应用内搜索关键词 |
| `dump-notes KEYWORD` | **完整流程**：搜索 → 筛选(图文/排序/发布时间) → 逐条进详情 → 分享复制链接 → press(back) 返回 → 输出 JSON（见下方参数） |
| `get-note-click-targets` | 从当前搜索结果页解析可点击笔记位置（`--limit N`） |
| `parse-search-result-xml FILE` | 解析本地搜索结果页 XML（无需设备） |
| `parse-note-xml FILE` | 解析本地笔记详情 XML（无需设备） |

## dump-notes 流程说明

1. **open_app** → **ensure_search_page** → **search(keyword)** → **apply_filters**（排序、笔记类型=图文、发布时间，点击「收起」）。
2. 本屏 **dump** 解析笔记卡片；按**海报大图中心**点击进入详情。
3. 进入详情后：若**非图文**（视频/直播等，通过 XML 识别）则 **press(back)** 退出，不取链接。
4. 图文笔记：**open_share_and_copy_link**（点击分享 → 复制链接）；剪贴板读取依次尝试：`cmd clipboard get-primary`、`content query --uri content://clipboard/clip`、**u2 d.clipboard**。
5. **press(back)** 返回列表；重新 dump，按**标题**在当前页 XML 中查找下一条可点击位置，避免错点。
6. 已点过的笔记（含重复链接、非图文）记入去重，下滑后不再点；当前页处理完后下滑，循环直到抓满 `--limit` 条或无新内容。

## 通用参数

- `--device` / `-d`：设备（Android 序列号或 `IP:port`），省略则自动检测。
- `--json`：输出完整 JSON（含 `ok`/`result` 等），否则仅打印 result 或 ok。

## dump-notes 专用参数

- `keyword`：搜索关键词（必填）。
- `--sort-by`：排序（综合 / 最新 / 最多点赞 / 最多评论），默认综合。
- `--publish-time`：发布时间（不限 / 一天内 / 一周内 / 半年内），默认不限。
- `--limit`：最多抓取条数，默认 20。
- `--output` / `-o`：输出 JSON 文件路径。

## 示例

```bash
# 打开小红书
python xiaohongshu_skills/xiaohongshu_skills_cli.py open

# 进入搜索页
python xiaohongshu_skills/xiaohongshu_skills_cli.py ensure-search-page

# 搜索
python xiaohongshu_skills/xiaohongshu_skills_cli.py search 3CE

# 完整流程：搜索「3CE」→ 筛选图文 → 抓取 20 条笔记 → 输出 notes.json
python xiaohongshu_skills/xiaohongshu_skills_cli.py dump-notes 3CE --limit 20 --output notes.json

# 仅解析当前页可点击笔记位置
python xiaohongshu_skills/xiaohongshu_skills_cli.py get-note-click-targets --limit 10

# 解析本地 XML（无需设备）
python xiaohongshu_skills/xiaohongshu_skills_cli.py parse-search-result-xml xiaohongshu_skills/mocks/search_result.xml
python xiaohongshu_skills/xiaohongshu_skills_cli.py parse-note-xml xiaohongshu_skills/mocks/note.xml
```

## 依赖

见 `requirements.txt`（含 mobile_agent、uiautomator_android 等）。设备需已运行 atx-agent（通常 `python -m uiautomator2 init` 一次即可）。
