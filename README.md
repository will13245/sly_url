# 容器化短网址服务系统

一个以 Shlink 为开源基线的二次开发实验项目：Shlink 负责短链生成、HTTP 跳转和访问统计，自建 Flask Web 界面负责服务端代理、URL 治理规则和统计展示，PostgreSQL 使用命名卷持久化。

> 按本次用户要求：本仓库不制作 PPT；实验报告见 `docs/实验报告.md`，控制在 1000 字以内。

## 功能清单

- 创建短链：输入合法 http/https 长链接，生成短链接。
- 跳转验证：访问短链返回 301/302 等重定向到原始 URL。
- 访问统计：列表展示访问次数，统计页展示最近明细。
- 二次开发规则：
  - 仅允许 http/https，拒绝空输入、超长 URL、带账号密码 URL。
  - 自定义短码仅允许 `A-Za-z0-9_-`，长度 3-30，拒绝系统保留路径。
  - 可选有效期，最长 365 天，过期短链不再跳转。
  - Shlink 返回 `non-unique-slug` 时，界面显示“自定义短码已被占用”。
- 安全边界：浏览器不持有 `X-Api-Key`，真实密钥只在本地 `.env` 和服务端容器环境中。

## 技术栈与固定版本

- Shlink：`shlinkio/shlink:5.1.6`（MIT）
- PostgreSQL：`postgres:16.14-alpine`
- Web：Python 3.12 + Flask 3.1.2 + httpx 0.28.1 + gunicorn 23.0.0
- 编排：Docker Compose v2
- 端口：
  - Shlink API/短链：`127.0.0.1:8080`
  - Web：`127.0.0.1:8501`
  - 演示长链接目标：`127.0.0.1:9001`

## 系统架构

```mermaid
flowchart LR
  Browser[用户浏览器] -->|管理与统计| Web[Flask Web :8501]
  Web -->|X-Api-Key 仅服务端持有| Shlink[Shlink API :8080]
  Shlink --> PostgreSQL[(PostgreSQL 命名卷 sly-db)]
  Visitor[短链访问者] -->|GET /短码 301/302| Shlink
  Shlink -->|访问记录| PostgreSQL
  Demo[本地演示页 :9001] -->|长链接目标| Browser
```

## 环境要求

```powershell
docker version
docker compose version
python --version
git --version
```

## 快速启动

1. 复制环境模板：`scripts/start.ps1` 会在 `.env` 不存在时自动从 `.env.example` 生成随机本地密钥，不会打印密钥。
2. 启动全部服务：

```powershell
.\scripts\start.ps1
```

3. 打开：
   - Web：http://localhost:8501
   - Shlink 健康检查：http://localhost:8080/rest/health
   - 演示长链接：http://localhost:9001/demo.html

## 停止、备份与恢复

```powershell
.\scripts\stop.ps1
.\scripts\backup.ps1
.\scripts\restore.ps1 -Backup .\backups\shlink-db-YYYYMMDD-HHMMSS.tgz
```

- `stop.ps1` 只停止容器，不删除命名卷。
- `backup.ps1` 会导出 PostgreSQL 命名卷为 tar.gz。
- `restore.ps1` 会停止服务、恢复卷并重新启动；执行前请确认备份文件属于本项目。

## 测试

```powershell
.\scripts\run-tests.ps1
```

测试覆盖：

- API 功能测试：创建、跳转、列表、未知短码、冲突、有效期、缺 Key、超长 URL。
- Web 功能测试：生成、错误提示、列表、统计、密钥不泄露、连续交互。
- 容器测试：Compose 配置、Web 构建、三服务健康、服务名通信、演示页可访问。
- 持久化测试：down/up 保留数据、备份生成、恢复脚本执行。
- 安全边界测试：非法协议、超长 URL、密钥不入前端、`.env` 不入库。

测试日志输出到 `artifacts/tests/pytest.log`。

## 验证演示流程

1. 打开 Web 页面，输入 `http://localhost:9001/demo.html`，点击生成短链。
2. 复制短链并在新标签页访问 3 次，确认跳转到演示页。
3. 返回 Web 列表刷新，确认访问次数增加。
4. 输入已存在自定义短码，确认出现冲突提示。
5. 执行 `docker compose down` 后再 `docker compose up -d`，确认同一短链仍存在。

## 安全注意事项

- 不要把 `.env`、数据库口令或 API Key 提交到 Git。
- 浏览器只访问 Web 容器，不直接调用 Shlink 管理 API。
- 对外发布前应把演示长链接替换为真实可达地址，并加强 SSRF、域名白名单和访问频率限制。
- `docker compose down -v` 会删除业务数据卷，正常验收禁止使用。

## 二次开发与开源边界

- 上游固定版本：Shlink v5.1.6。
- 上游远程：`upstream=https://github.com/shlinkio/shlink.git`。
- 个人仓库：`origin=https://github.com/will13245/sly_url.git`。
- 许可证与第三方来源见 `LICENSE` 和 `NOTICE.md`。
- 业务规则取舍见 `docs/业务规则决策记录.md`。
- Git 过程证据见 `docs/开发过程与Git证据.md`。

## 已知限制

- 按用户要求未制作 PPT；若课程展示仍需 PPT，可基于 README 和 `artifacts/` 截图补做。
- 访问统计可能异步更新，测试采用真实 GET 加轮询，并在报告中说明口径。
- 演示长链接目标仅用于本地课程隔离演示。
