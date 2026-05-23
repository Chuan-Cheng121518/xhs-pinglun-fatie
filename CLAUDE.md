# XHS 双账号评论系统

## 账号
- **account_a** → Chrome profile `account_a`, CDP port 9222
- **account_b** → Chrome profile `account_b`, CDP port 9223
- 两个 Chrome profile 路径: `%LOCALAPPDATA%\Google\Chrome\XiaohongshuProfiles\account_{a,b}`
- 登录态在 profile 中持久化，一般短期内有效

## 核心脚本
- `deepseek 10r\.claude\scripts\xhs_dual_comment.py` — 双账号评论流水线（推荐）
- `deepseek 10r\.claude\scripts\xhs_comment_pipeline.py` — 单账号版本
- 共享去重状态: `deepseek 10r\.claude\scripts\.xhs_dual_comment_state.json`

## 使用方法
```bash
# 预览
python "deepseek 10r\.claude\scripts\xhs_dual_comment.py" \
  -k "夏令营申请|保研定位|保研求助|保研面试|保研边缘" \
  --max 40 --dry-run

# 正式发布（默认仅发14天内帖子）
python "deepseek 10r\.claude\scripts\xhs_dual_comment.py" \
  -k "夏令营申请|保研定位|保研求助|保研面试|保研边缘" \
  --max 40
```

## 关键参数
- `--max 40` — 每个账号发40条
- `--max-age 14` — 最多14天内的帖子（默认14，减少404）
- `--delay 40` — 评论间隔秒数
- `--dry-run` — 仅预览

## 已知陷阱

### Chrome profile 映射 bug（已修复）
`cdp_publish.py` 第427行原来 `ensure_chrome(port=self.port)` 缺少 account 参数，
导致两个账号都用了 default profile。已改为 `ensure_chrome(port=self.port, account=self.account_name)`。

### 终端 vs 浏览器代理
- 浏览器走 VPN 系统代理 `127.0.0.1:9674`
- 终端默认不走代理，git clone 需要配置：
  ```
  git config --global http.proxy http://127.0.0.1:9674
  git config --global https.proxy http://127.0.0.1:9674
  ```
- 小红书评论走 Chrome，Chrome 默认使用系统代理 → **VPN 开着时 XHS 流量也走代理，IP 会变**

### xhs login --cdp 编码问题
Windows 下 `xhs login --cdp` 会因 Rich 库 GBK 编码问题崩溃。
不用它登录，直接用底层的 `cdp_publish.py` 启动 Chrome 再手动扫码。

### 404 帖子优化（5月20日）
加了 `--max-age` 时间过滤器，自动跳过超期帖子和无时间标签的帖子，
404 率从 ~35% 降到预期 <10%。

## 评论模板
15条随机变异的人性化评论，在 `xhs_dual_comment.py` 的 `COMMENT_TEMPLATES` 列表中。
