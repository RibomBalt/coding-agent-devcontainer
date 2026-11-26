# Lark Channel Bridge Feature 设计

## 意图

增加可选 `lark-channel` Feature，使用 `RibomBalt/lark-coding-agent-bridge` fork 的固定 Git 子模块源码构建并全局安装 `lark-channel-bridge`。每个项目把 `/home/node/.lark-channel` 挂到 `lark-channel-{规范化项目名}` 命名卷，使同名项目重建容器后继续使用既有应用配置、profile 和凭据。

## 目标与非目标

- 目标：只在项目显式选择 Feature 时安装 bridge，不把它烘焙进 base image。
- 目标：发布时将子模块源码复制进 Feature 包，消费端不需要 GitHub 部署密钥。
- 目标：全量安装 fork 的依赖并构建，然后由 `node` 用户在 `postCreate` 中全局安装 CLI；批准 `protobufjs` 构建脚本。
- 目标：按项目目录名复用卷；同名项目不会并发运行，因此不追加 hash。
- 非目标：把项目源码下载或构建放进 base image，或在容器内访问 GitHub 子模块。

## 约束与核验结果

- fork 的当前 HEAD 为 `7c2afe4ebdc6458d2c8aecf5c03dda49063968ff`；子模块在该提交固定，后续更新通过显式更新 gitlink 完成。
- fork 的持久化根路径是 `LARK_CHANNEL_HOME`，默认 `~/.lark-channel`；其源码没有 workspace basename 的规范化函数。项目名规范化因此由本仓库负责，采用小写并将连续非 `[a-z0-9-]` 字符替换为 `-`，去掉两端连字符，空结果回退为 `workspace`。
- fork 的包名是 `lark-channel-bridge`，入口命令同名；`package.json` 固定 pnpm 10.33.0，`prepare` 执行构建，`pnpm.onlyBuiltDependencies` 列出 `esbuild` 和 `protobufjs`。安装流程须具备 devDependencies 后运行完整构建，并允许所需的依赖构建脚本。
- Feature 安装脚本以 root 执行，`postCreateCommand` 以 `node` 执行；不得依赖 sudo。全局可执行目录使用 `$PNPM_HOME/bin`。
- Feature metadata 的 mount source 不支持 workspace basename 插值；动态卷名由 `render.py` 在选择该 Feature 时注入 `mounts`。
- 发布工作流 checkout 默认不拉取子模块，需启用 submodules 并将根目录 `vendor/lark-coding-agent-bridge` 复制到 `src/lark-channel/vendor/` 后再发布 `src/` Features。
- 不追加 hash 意味着两个不同 workspace 路径若规范化后同名，会共享同一卷；这是接受的行为约定。

## 方案

1. Feature metadata 固定声明项目卷：无法从 metadata 可靠取得 workspace basename，不采用。
2. 在 `render.py` 按已选择 Feature 注入动态 volume mount（采用）：保持 Feature metadata 作为发现和发布依据，并复用 CLI 已知的 workspace 路径。
3. 在容器启动后创建绑定挂载或让 bridge 自己选择状态目录：无法保证数据目录在初始化前就落到持久卷，不采用。

源码分发采用根目录 Git 子模块，在发布 workflow 将源码复制进 Feature 包；不让消费者运行时 clone，也不把子模块 gitlink 直接当作发布包内容。

## 实施边界

- 新增 `src/lark-channel` Feature metadata、root 安装脚本、node 用户 postCreate 安装脚本和 Feature 测试脚本。
- 增加 `render.py` 的项目卷名规范化和条件挂载逻辑。
- 添加 `.gitmodules` 与发布 workflow 子模块 checkout / Feature 源码 staging。
- 更新仓库忽略规则，避免 staging 副本或子模块构建产物误提交。

## 验收

- 未选择 Feature 的项目不增加 bridge 挂载或 postCreate 安装命令。
- 选择 Feature 后，挂载源为 `lark-channel-{规范化workspace basename}`，目标为 `/home/node/.lark-channel`。
- 同一规范化项目名跨容器重建使用同名 volume；无 hash。
- release job 能 checkout 指定 gitlink、把完整源码放入 Feature 包并发布。
- Feature 以 node 用户完成依赖安装、全量构建和全局 CLI 安装；测试脚本确认 CLI 与数据目录可写。
- base image、`connect` 行为和既有 Feature 不变。
