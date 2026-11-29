# 第三方来源与许可证说明

## 上游开源项目

- Shlink
  - 仓库：https://github.com/shlinkio/shlink
  - 固定版本：v5.1.6
  - 官方镜像：`shlinkio/shlink:5.1.6`
  - 许可证：MIT
  - 用途：提供短链创建、跳转、访问统计、自定义短码和有效期能力。

- awesome-compose
  - 仓库：https://github.com/docker/awesome-compose
  - 许可证：CC0-1.0
  - 用途：仅作为 Compose 网络、卷和健康检查结构参考；本项目的 `compose.yaml` 为独立编写。

## 固定镜像与依赖

- `postgres:16.14-alpine`
- `shlinkio/shlink:5.1.6`
- `python:3.12-slim`
- Python 依赖见 `web/requirements.txt`，具体版本以锁定文件内容为准。

## 个人实现范围

本仓库个人实现包括：

- `compose.yaml` 中的三服务编排、健康检查和命名卷；
- `web/` 自建 Flask 管理界面与服务端 Shlink 代理；
- URL、自定义短码、有效期、保留路径和冲突错误的二次校验；
- 测试、脚本、文档和 Git 证据。

未修改 Shlink 上游源码，未把上游项目重新包装为原创。
