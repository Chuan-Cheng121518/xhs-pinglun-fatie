---
name: xhs-publish
description: 小红书图文/视频发布。处理登录、封面图生成、发布和验证全流程。
---

# 小红书发布工具

通过 `xhs` CLI (redbook-cli) 完成小红书笔记的发布。

## 前置条件

- `redbook-cli` 已安装（`pip install redbook-cli`）
- Pillow 可用（`python -c "from PIL import Image"`）
- Windows 系统下 Edge 浏览器即可（无需 Chrome）

## 环境修复（首次使用或出错时必须执行）

Windows 下有两个已知问题需要修复：

### 1. Edge 浏览器支持

修改 `C:\Users\s'g\AppData\Local\Programs\Python\Python312\Lib\site-packages\scripts\chrome_launcher.py`：

在 `get_chrome_path()` 的 `if sys.platform == "win32":` 块末尾，`for env_var` 循环之后添加 Edge 搜索路径：

```python
# Also search for Microsoft Edge (Chromium-based, CDP-compatible)
for env_var in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
    base = os.environ.get(env_var, "")
    if base:
        candidates.append(
            os.path.join(base, "Microsoft", "Edge", "Application", "msedge.exe")
        )
```

并在 `shutil.which` 链末尾添加 `shutil.which("msedge")` 和 `shutil.which("msedge.exe")`。

### 2. UTF-8 编码修复

修改 `C:\Users\s'g\AppData\Local\Programs\Python\Python312\Lib\site-packages\xhs_cli\engines\cdp_client.py`：

在 `subprocess.run()` 调用中添加 `encoding="utf-8", errors="replace"`。

## 发布流程

### 方式一：一体化流水线（推荐）

```bash
# 预览模式
python .claude/scripts/xhs_pipeline.py \
  -t "标题(≤20字)" -c "正文内容" \
  --subtitle "封面副标题" \
  --points "要点1|要点2|要点3" \
  --dry-run

# 正式发布
python .claude/scripts/xhs_pipeline.py \
  -t "标题(≤20字)" -c "正文内容" \
  --subtitle "封面副标题" \
  --points "要点1|要点2|要点3"
```

**自动完成：** 封面生成 → 浏览器启动 → 登录检查 → 填表 → 发布

或提供已有图片跳过封面生成：
```bash
python .claude/scripts/xhs_pipeline.py -t "标题" -c "正文" -i "已有封面.png"
```

### 方式二：手动分步

### 验证

新发布的笔记可能进入审核队列，搜索不一定立即可见。建议在 App 中 "我的 → 笔记" 确认。

## 对话式操作

在对话中直接说"帮我发一篇关于 XXX 的小红书"，Claude 会自动：
1. 生成爆款标题 + 正文 + 标签
2. 生成封面图
3. 调用流水线发布

## 常见问题

| 问题 | 解决方案 |
|---|---|
| `Failed to start Chrome` | Edge 浏览器修复未应用，检查 chrome_launcher.py |
| `UnicodeDecodeError: 'gbk'` | UTF-8 编码修复未应用，检查 cdp_client.py |
| 发布成功但搜不到 | 笔记审核中，去 App 确认 |
| `NOT_LOGGED_IN` | 先执行 `xhs login --cdp` |
| `MCP 服务未运行` | Windows 无 MCP 二进制，CDP 模式已自动启用 |
