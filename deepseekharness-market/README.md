# deepseekharness.market

DeepSeek Harness 一键满配的新站。给人看的三页（首页、插件市场、Agent 接入）在这里按新样式渲染；给机器读的文件（安装说明、工程书、llms.txt、.well-known、市场索引）由 dsh.ilang.guide 同一个处理程序（`server/worker.mjs`）对同一提交生成，逐字节相同。dsh.ilang.guide 照旧在，是容灾；内核地址（MCP、插件索引）仍在 dsh.ilang.guide。

## 构建

```sh
node deepseekharness-market/build.mjs <仓库根目录> <输出目录> [<Caddy 头部片段>]
```

- 只读本仓库这一提交，不联网。页面数据来自 `docs/market/registry.json`、`server/content.mjs` 的 DOCUMENTS 与 TOOLS、旧首页上的安装句。
- 第三个参数写出每个机器文件的 Content-Type、Cache-Control、X-Robots-Tag、Vary，和旧站对同一路径给的一样；`deploy/Caddyfile` 引入它，并加上所有响应共有的 Link、CORS、nosniff。
- 在 Windows 上构建要用 LF 检出（`core.autocrlf=false`），否则文本文件和旧站差一个回车。

改样式改 `templates/` 与 `assets/`；改数据改它们的来源，不改这里。

## 部署

机器上每 10 分钟拉一次 main：有新提交就构建到 `/srv/dsm/releases/<提交>-<时间>/`，检查三页与关键机器文件都在、Caddy 配置能过，再一次改名把 `/srv/dsm/current` 指过去并重载。任何一步失败，正在服务的版本不动。保留最近 3 个版本。

首次装一台机器（Debian，已有 Caddy）：

```sh
apt-get install -y nodejs git
install -d /opt/dsm
curl -fsSL https://raw.githubusercontent.com/adsorgcn/DeepSeekHarness/main/deepseekharness-market/deploy/sync.sh -o /opt/dsm/sync.sh && chmod +x /opt/dsm/sync.sh
curl -fsSL https://raw.githubusercontent.com/adsorgcn/DeepSeekHarness/main/deepseekharness-market/deploy/dsm-sync.service -o /etc/systemd/system/dsm-sync.service
curl -fsSL https://raw.githubusercontent.com/adsorgcn/DeepSeekHarness/main/deepseekharness-market/deploy/dsm-sync.timer -o /etc/systemd/system/dsm-sync.timer
/opt/dsm/sync.sh --force          # 第一次构建，生成 /srv/dsm/current
echo 'import /srv/dsm/current/Caddyfile' > /etc/caddy/Caddyfile && systemctl reload caddy
systemctl daemon-reload && systemctl enable --now dsm-sync.timer
```

- 立刻发布：`/opt/dsm/sync.sh`；同一提交重建：`--force`；退回上一版：`--rollback`。
- 日志：`journalctl -u dsm-sync`。
- `sync.sh` 本身改了要重新下载到 `/opt/dsm/`；Caddyfile 跟着每次构建走，不用手动拷。

## 容灾

这台机器不可用时，在域名的 DNS 里把 `deepseekharness.market` 与 `www` 改为经 Cloudflare 代理，加一条重定向规则把全部请求临时（302）转到 `https://dsh.ilang.guide` 同一路径。机器恢复后删掉规则、改回仅 DNS。
