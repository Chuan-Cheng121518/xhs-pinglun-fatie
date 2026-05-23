# XHS 小红书评论 & 发布脚本

基于 Chrome CDP 协议的小红书自动化脚本，支持多账号。

## 脚本说明

| 文件 | 用途 |
|---|---|
| `xhs_dual_comment.py` | 双账号批量评论流水线，共享去重状态 |
| `xhs_comment_pipeline.py` | 单账号评论版本 |
| `xhs_pipeline.py` | 笔记一体化发布（封面生成 + 填表 + 发布） |
| `xhs_cover_gen.py` | 封面图自动生成 |

## 依赖

- Python 3.12+
- Chrome 浏览器
- 依赖库：`websockets`, `Pillow` 等

## 使用方法

```bash
# 双账号批量评论（预览）
python xhs_dual_comment.py -k "关键词1|关键词2" --max 40 --dry-run

# 正式发布评论
python xhs_dual_comment.py -k "关键词1|关键词2" --max 40

# 发布笔记（自动生成封面）
python xhs_pipeline.py --title "标题" --content "正文" --port 9222

# 指定账号
python xhs_pipeline.py --title "标题" --content "正文" --account account_a --port 9222
```

## 关键参数

- `--max 40` — 每个账号评论上限
- `--max-age 14` — 只评论14天内的帖子
- `--delay 40` — 评论间隔秒数
- `--dry-run` — 仅预览不发布
