# xiaohongshu_skills

小红书应用定制能力，基于 mobile_agent 单例设备。支持搜索、筛选（图文/排序/发布时间）、解析笔记列表与详情、分享复制链接并输出 JSON。

## 能力

- **open_app()**：打开小红书
- **ensure_search_page()**：打开并进入搜索页，返回搜索框/搜索按钮位置
- **search(keyword, ...)**：在应用内搜索
- **apply_filters(sort_by, publish_time)**：筛选（排序、笔记类型=图文、发布时间）
- **get_note_click_targets(limit)**：从当前搜索结果页解析可点击笔记位置（海报中心）
- **dump_notes(keyword, sort_by, publish_time, limit, output_json)**：完整流程：搜索 → 筛选 → 逐条进详情 → 分享复制链接 → 返回 → 输出 JSON
- **open_share_and_copy_link()**：当前在笔记详情时，点击分享 → 复制链接 → 读剪贴板
- **parse_search_result_xml(xml_str)** / **parse_note_detail_xml(xml_str)**：解析本地 XML（无需设备）

## 依赖

- 已连接 Android 设备（uiautomator2 + atx-agent）
- 本仓库中 `mobile_agent`、`uiautomator_android` 在 Python 路径下（从 skills 根目录运行或设置 PYTHONPATH）

## 运行

在仓库根目录（skills）或 xiaohongshu_skills 目录下：

```bash
# 打开小红书
python xiaohongshu_skills/xiaohongshu_skills_cli.py open

# 搜索并抓取笔记（默认 20 条，输出 JSON）
python xiaohongshu_skills/xiaohongshu_skills_cli.py dump-notes "3CE" --limit 20 --output notes.json

# 解析本地搜索结果/笔记 XML（无需设备）
python xiaohongshu_skills/xiaohongshu_skills_cli.py parse-search-result-xml mocks/search_result.xml
python xiaohongshu_skills/xiaohongshu_skills_cli.py parse-note-xml mocks/note.xml
```

详见 **SKILL.md**。
