---
name: xhs-comment
description: 小红书评论发布。搜索目标帖子、过滤、批量发布评论全流程。
---

# 小红书评论发布工具

通过 `xhs` CLI (redbook-cli) 的 CDP 引擎完成小红书评论的批量发布。

## 前置条件

- `redbook-cli` 已安装（`pip install redbook-cli`）
- Windows 系统下 Edge 浏览器即可（无需 Chrome）
- [[xhs-publish]] 中的环境修复同样适用于此 skill

## 环境修复（首次使用或出错时必须执行）

与 [[xhs-publish]] 共享相同的修复：
1. **Edge 浏览器支持** — 修改 `chrome_launcher.py`
2. **UTF-8 编码修复** — 修改 `cdp_client.py`

详见 [[xhs-publish]] 的环境修复章节。

## 发布流程

### 方式一：一体化流水线（推荐）

```bash
# 预览模式（仅搜索不发布）
python .claude/scripts/xhs_comment_pipeline.py \
  -k "保研求助|保研焦虑|保研迷茫" \
  -c "评论内容" \
  --max 25 \
  --dry-run

# 正式发布
python .claude/scripts/xhs_comment_pipeline.py \
  -k "保研求助|保研焦虑|保研迷茫" \
  -c "评论内容" \
  --max 25 \
  --delay 35
```

**自动完成：** 搜索 → 去重 → 相关性过滤 → 按时间排序 → 逐条评论 → 错误恢复

### 方式二：单条评论

```bash
python .claude/scripts/xhs_comment_pipeline.py \
  --feed-id "6a06fed1000000003501ec7d" \
  --xsec "AB6Bt71x_5QVbI9rAHQxBiC75-d23mFL4LDi-xQO3bFTo=" \
  -c "评论内容"
```

### 方式三：交互式

```bash
python .claude/scripts/xhs_comment_pipeline.py --interactive
```

## 参数说明

| 参数 | 说明 |
|---|---|
| `-k, --keywords` | 搜索关键词，`\|` 分隔 |
| `-c, --content` | 评论内容 |
| `--max` | 最大评论数（默认25） |
| `--delay` | 评论间隔秒数（默认35） |
| `--dry-run` | 仅预览，不发布 |
| `--feed-id` | 单条评论：帖子ID |
| `--xsec` | 单条评论：xsec_token |
| `--no-exclude` | 不过滤机构/广告帖 |
| `--interactive` | 交互式模式 |
| `--verify` | 发布后验证评论是否成功 |

## 相关性过滤

默认过滤规则（可通过 `--no-exclude` 禁用）：

**保留（必须满足至少一个）：**
- 保研、夏令营、预推免、推免、九推、入营

**排除：**
- 官方、机构、vip、课程、报名费、付费、咨询

**排序：** 按发布时间从新到旧

## 错误恢复

流水线内置以下恢复策略：

| 错误 | 处理 |
|---|---|
| WebSocket 超时 | 自动重连，继续下一条 |
| 登录丢失 | 停止，提示重新登录 |
| 帖子不可访问 | 跳过，继续下一条 |
| 评论输入框未找到 | 跳过，继续下一条 |
| 提交按钮不可用 | 跳过，继续下一条 |

## 验证

发布后可加 `--verify` 参数检查评论是否成功发布：

```bash
python .claude/scripts/xhs_comment_pipeline.py \
  --verify \
  -k "保研求助" \
  --max 10
```

验证模式会导航到每个帖子检查评论是否包含目标内容。

## 对话式操作

在对话中直接说"帮我给保研相关的帖子发评论"，Claude 会自动：
1. 搜索相关帖子
2. 过滤和排序
3. 预览目标列表
4. 批量发布评论
5. 报告结果

## 常见问题

| 问题 | 解决方案 |
|---|---|
| `NOT_LOGGED_IN` | 先执行 `xhs login --cdp` |
| `comment_input_not_found` | 帖子可能不支持评论或被删除 |
| `submit_button_not_found` | 页面加载不完整，重试 |
| 评论发成功但看不到 | 评论进入审核队列，去 App 确认 |
| `keepalive` / `no close frame` | 自动重连，无需干预 |
