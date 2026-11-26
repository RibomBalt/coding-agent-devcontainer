# 新容器使用项目名 hostname 设计

## 意图

`coding-agent-devcontainer up` 创建的新开发容器使用 `agentdev-{项目名}` 作为 hostname，其中项目名取宿主机 workspace 目录名，与默认挂载到 `/workspace/{项目名}` 的名称一致。

## 目标与非目标

- 目标：新建容器使用稳定且可识别的 hostname。
- 目标：不改变既有容器的 `up` 复用行为，也不改变 `connect` 的发现和连接行为。
- 非目标：修改项目持久化的 `.devcontainer/devcontainer.json`，或为已有容器重命名。

## 约束

- `up` 当前在临时 override 配置中注入启动参数；`connect` 独立通过 Docker 信息发现容器。
- hostname 使用目录 basename；转为小写，将连续的不合规字符替换为一个连字符，去除两端连字符，并将最终值限制在 Docker hostname 的 64 字符上限内。
- 临时 override 中仅在 `runArgs` 末尾追加 Docker `--hostname=...` 参数，不修改项目持久配置或服务发现逻辑。

## 方案

1. 持久化写入项目 `devcontainer.json`：配置更直观，但会改动项目文件并影响 init/update 流程，不符合本次只要求新容器生效的范围。
2. 在 `up` 临时 override 中注入 hostname（采用）：仅在创建容器时提供 hostname，既有容器继续按当前行为复用，且 `connect` 无需感知 hostname。

## 验收

- 项目目录名为 `my-project` 时，传给 Dev Container CLI 的 override 的 `runArgs` 含 `--hostname=agentdev-my-project`。
- 自定义 workspace mount target 不改变 hostname 的项目名来源。
- 临时 override 仍包含原有完整配置，并在命令结束后清理。
- 不改 `connect` 的筛选、展示或连接逻辑。
