# 架构设计文档：Vue Element Admin 自动化部署、诊断修复与测试 Agent

## 1. 架构目标

本项目需要设计一个自动化 Agent，用于完成指定 GitHub 仓库的 Docker 化部署、容器运行、服务验证、测试执行以及错误修复。

目标仓库：

```text
https://github.com/PanJiaChen/vue-element-admin
```

任务要求分为两个层次：

### 1.1 简单级别目标

Agent 需要完成：

1. 接收仓库 README 文件作为输入。
2. 基于 README 输出项目 Dockerfile。
3. 使用 Dockerfile 构建名为 `my-vue` 的 Docker 镜像。
4. 运行容器，并暴露宿主机端口 `9528`。
5. 在容器内部执行测试命令：

```bash
npx jest tests/unit/utils/validate.spec.js
```

6. 检查项目是否可以通过以下地址访问：

```text
http://localhost:9528
```

### 1.2 中等级别目标

在简单级别基础上，项目文件可能被人为修改，导致部署或测试失败。Agent 需要进一步具备：

1. 错误日志收集能力。
2. 错误类型识别能力。
3. 自动修复能力。
4. 多轮重新构建、运行和测试能力。
5. 最终修复报告输出能力。

---

## 2. 核心设计原则

### 2.1 README-only 初始输入原则

任务明确要求：

```text
The agent accepts the README file of the repository as input and outputs a Dockerfile for the project.
```

因此，架构中必须严格区分两个阶段：

### 第一阶段：Dockerfile 生成阶段

Agent 只能基于 README 文件生成初始 Dockerfile。

在该阶段，Agent 不应依赖以下文件：

```text
package.json
vue.config.js
.env
.env.development
src/
tests/
```

即使这些文件后续存在，也不能作为初始 Dockerfile 生成的必要输入。

### 第二阶段：部署、诊断与修复阶段

当 Docker 构建、容器运行、服务访问或测试执行失败后，Agent 才允许读取项目内其他文件，例如：

```text
package.json
package-lock.json
yarn.lock
vue.config.js
.env.development
src/utils/validate.js
tests/unit/utils/validate.spec.js
```

这些文件只能用于诊断和修复，而不是初始 Dockerfile 生成依据。

---

## 3. 总体架构设计

### 3.1 架构总览

系统整体采用“任务编排器 + 多功能模块 + 修复闭环”的架构。

整体流程如下：

```mermaid
flowchart TD
    A[README 输入] --> B[README Analyzer]
    B --> C[Dockerfile Generator]
    C --> D[Docker Build Executor]
    D --> E{Build 成功?}

    E -- 是 --> F[Container Runner]
    E -- 否 --> K[Error Collector]

    F --> G[Health Checker]
    G --> H{服务可访问?}

    H -- 是 --> I[Test Runner]
    H -- 否 --> K

    I --> J{测试通过?}
    J -- 是 --> L[Final Reporter]
    J -- 否 --> K

    K --> M[Error Diagnoser]
    M --> N[Repair Planner]
    N --> O[Patch Applier]
    O --> P{修复轮数是否超限?}

    P -- 否 --> D
    P -- 是 --> Q[Failure Reporter]
```

---

## 4. 系统分层架构

系统可以分为五层：

```text
┌──────────────────────────────────────┐
│            用户输入层                 │
│        README / 仓库上下文             │
├──────────────────────────────────────┤
│            Agent 编排层               │
│        Workflow Orchestrator          │
├──────────────────────────────────────┤
│            核心能力层                 │
│ README分析 / Dockerfile生成 / 测试执行 │
├──────────────────────────────────────┤
│            诊断修复层                 │
│ 错误收集 / 错误分类 / 修复规划 / 文件修改 │
├──────────────────────────────────────┤
│            执行环境层                 │
│ Docker / Shell / 文件系统 / 容器环境    │
└──────────────────────────────────────┘
```

---

## 5. 核心模块设计

## 5.1 Workflow Orchestrator：任务编排器

### 模块职责

`Workflow Orchestrator` 是整个 Agent 的主控模块，负责串联所有流程。

它决定：

1. 当前处于哪个阶段。
2. 是否只允许读取 README。
3. 是否进入诊断修复阶段。
4. 是否需要重新构建镜像。
5. 是否需要重新运行容器。
6. 是否达到最大修复次数。
7. 最终输出成功报告还是失败报告。

### 输入

```text
README 文件内容或 README 文件路径
```

### 输出

```text
最终部署、测试和修复报告
```

### 核心状态

```text
INIT
README_ANALYSIS
DOCKERFILE_GENERATION
DOCKER_BUILD
CONTAINER_RUN
HEALTH_CHECK
TEST_RUN
DIAGNOSIS
REPAIR
RETRY
SUCCESS
FAILED
```

### 状态流转

```mermaid
stateDiagram-v2
    [*] --> INIT
    INIT --> README_ANALYSIS
    README_ANALYSIS --> DOCKERFILE_GENERATION
    DOCKERFILE_GENERATION --> DOCKER_BUILD
    DOCKER_BUILD --> CONTAINER_RUN: build success
    DOCKER_BUILD --> DIAGNOSIS: build failed
    CONTAINER_RUN --> HEALTH_CHECK: container started
    CONTAINER_RUN --> DIAGNOSIS: container failed
    HEALTH_CHECK --> TEST_RUN: service ready
    HEALTH_CHECK --> DIAGNOSIS: service unreachable
    TEST_RUN --> SUCCESS: exit code 0
    TEST_RUN --> DIAGNOSIS: exit code != 0
    DIAGNOSIS --> REPAIR
    REPAIR --> RETRY
    RETRY --> DOCKER_BUILD
    DIAGNOSIS --> FAILED: max retry exceeded
    SUCCESS --> [*]
    FAILED --> [*]
```

---

## 5.2 README Analyzer：README 解析模块

### 模块职责

该模块负责在第一阶段读取 README，并从 README 中提取项目运行信息。

### 输入

```text
README 文件内容
```

### 输出

```json
{
  "project_type": "frontend",
  "framework": "vue",
  "package_manager": "npm",
  "install_command": "npm install",
  "start_command": "npm run dev",
  "test_command": "npx jest tests/unit/utils/validate.spec.js",
  "port": 9528,
  "docker_strategy": "node-vue-dev-server"
}
```

### 需要识别的信息

README 中可能包含：

1. Vue。
2. Node.js。
3. npm install。
4. yarn install。
5. npm run dev。
6. yarn dev。
7. npm run build。
8. npm run test。
9. vue-cli-service。
10. 端口号。
11. 项目访问地址。

### 默认推断规则

如果 README 信息不完整，Agent 应使用以下默认策略：

```text
项目类型：Node.js 前端项目
框架类型：Vue
包管理器：npm
Node 镜像：node:14-buster
依赖安装：npm install --legacy-peer-deps
启动命令：npm run dev
监听地址：0.0.0.0
服务端口：9528
测试命令：npx jest tests/unit/utils/validate.spec.js
```

---

## 5.3 Dockerfile Generator：Dockerfile 生成模块

### 模块职责

该模块负责根据 README Analyzer 的分析结果生成初始 Dockerfile。

注意：该模块在第一阶段只能依赖 README 分析结果，不能读取 `package.json`、`vue.config.js` 或源码文件。

### 输入

```json
{
  "project_type": "frontend",
  "framework": "vue",
  "package_manager": "npm",
  "start_command": "npm run dev",
  "port": 9528
}
```

### 输出

```text
Dockerfile
```

### 推荐 Dockerfile

```dockerfile
FROM node:14-buster

WORKDIR /app

COPY package*.json ./

RUN npm install --legacy-peer-deps

COPY . .

EXPOSE 9528

ENV HOST=0.0.0.0
ENV PORT=9528

CMD ["npm", "run", "dev"]
```

### 设计理由

`vue-element-admin` 是较老的 Vue 2 项目，因此不建议默认使用最新 Node.js 镜像，也不建议优先使用 Alpine 镜像。

推荐使用：

```text
node:14-buster
```

原因：

1. 对老旧 Vue 2 项目兼容性较好。
2. Debian 系镜像比 Alpine 更适合原生依赖编译。
3. 能降低 `node-sass`、`node-gyp` 编译失败概率。
4. 与旧版前端依赖生态更匹配。

---

## 5.4 Docker Build Executor：镜像构建模块

### 模块职责

负责执行 Docker 镜像构建命令。

### 输入

```text
Dockerfile
项目源码上下文
```

### 执行命令

```bash
docker build -t my-vue .
```

### 输出

```json
{
  "success": true,
  "image_name": "my-vue",
  "logs": "..."
}
```

或者：

```json
{
  "success": false,
  "error_type": "DockerBuildError",
  "logs": "npm install failed ..."
}
```

### 构建失败时需要收集

1. 失败阶段。
2. Dockerfile 行号。
3. 失败命令。
4. npm/yarn 错误日志。
5. Node.js 版本相关错误。
6. 依赖安装错误。
7. 编译工具缺失错误。

---

## 5.5 Container Runner：容器运行模块

### 模块职责

负责启动 Docker 容器，并暴露宿主机端口 `9528`。

### 执行命令

```bash
docker rm -f my-vue-container || true
docker run -d -p 9528:9528 --name my-vue-container my-vue
```

### 输出

```json
{
  "success": true,
  "container_name": "my-vue-container",
  "port_mapping": "9528:9528"
}
```

### 容器运行要求

1. 容器名称固定为 `my-vue-container`。
2. 镜像名称固定为 `my-vue`。
3. 宿主机端口固定为 `9528`。
4. 容器内服务应监听 `0.0.0.0`。
5. 测试完成后容器仍保持运行。

---

## 5.6 Health Checker：服务健康检查模块

### 模块职责

负责检查前端服务是否成功启动。

由于 Vue 开发服务器启动需要时间，不能容器刚启动就立即判断失败。

### 健康检查策略

```bash
for i in $(seq 1 10); do
  if curl -I http://localhost:9528; then
    echo "Service is ready."
    exit 0
  fi
  echo "Waiting for service to start... attempt $i/10"
  sleep 5
done

echo "Service failed to become ready."
exit 1
```

### 检查规则

1. 每隔 5 秒检查一次。
2. 最多检查 10 次。
3. 最大等待时间约 50 秒。
4. 任意一次成功即认为服务可访问。
5. 全部失败则进入诊断阶段。

### 输出

```json
{
  "success": true,
  "url": "http://localhost:9528",
  "attempts": 4
}
```

或者：

```json
{
  "success": false,
  "error_type": "ServiceHealthCheckError",
  "logs": "connection refused"
}
```

---

## 5.7 Test Runner：测试执行模块

### 模块职责

负责在容器内部执行指定 Jest 测试命令。

### 执行命令

```bash
docker exec my-vue-container npx jest tests/unit/utils/validate.spec.js
```

### 判定标准

测试是否通过，必须以退出状态码为准。

```text
exit code = 0：测试通过
exit code != 0：测试失败
```

测试输出中的 `PASS`、`FAIL`、`Tests: passed` 只能作为辅助信息。

### 输出

```json
{
  "success": true,
  "exit_code": 0,
  "logs": "PASS tests/unit/utils/validate.spec.js"
}
```

或者：

```json
{
  "success": false,
  "exit_code": 1,
  "error_type": "TestExecutionError",
  "logs": "FAIL tests/unit/utils/validate.spec.js"
}
```

---

## 5.8 Error Collector：错误收集模块

### 模块职责

负责统一收集各阶段错误信息。

### 收集来源

1. Docker build 日志。
2. Docker run 错误。
3. `docker ps` 输出。
4. `docker logs my-vue-container`。
5. `curl` 健康检查结果。
6. Jest 测试输出。
7. 测试退出状态码。
8. 文件修改记录。

### 标准错误对象

```json
{
  "stage": "DOCKER_BUILD",
  "error_type": "DependencyInstallError",
  "command": "docker build -t my-vue .",
  "exit_code": 1,
  "summary": "npm install failed due to peer dependency conflict",
  "raw_logs": "..."
}
```

---

## 5.9 Error Diagnoser：错误诊断模块

### 模块职责

负责根据错误日志判断失败类型和可能原因。

### 错误类型

```text
ReadmeAnalysisError
DockerfileGenerationError
DockerBuildError
DependencyInstallError
ContainerRunError
ServiceHealthCheckError
TestExecutionError
SourceCodeLogicError
ConfigError
UnknownError
```

### 典型诊断规则

| 错误现象 | 可能错误类型 | 可能原因 |
|---|---|---|
| npm install 失败 | DependencyInstallError | peer dependency 冲突 |
| node-sass 编译失败 | DependencyInstallError | Node 版本不兼容或缺少编译工具 |
| docker build 失败 | DockerBuildError | Dockerfile 命令错误 |
| 容器启动后退出 | ContainerRunError | CMD 错误或启动脚本不存在 |
| localhost:9528 访问失败 | ServiceHealthCheckError | 服务未监听 0.0.0.0 |
| Jest exit code 非 0 | TestExecutionError | 测试失败或配置错误 |
| validURL 测试失败 | SourceCodeLogicError | `src/utils/validate.js` 逻辑错误 |

---

## 5.10 Diagnostic File Reader：诊断文件读取模块

### 模块职责

该模块只在第二阶段启用。

当部署或测试失败后，Agent 可以读取项目配置和源码文件，用于深度诊断。

### 允许读取的文件

```text
package.json
package-lock.json
yarn.lock
vue.config.js
.env
.env.development
babel.config.js
jest.config.js
src/utils/validate.js
tests/unit/utils/validate.spec.js
```

### 读取触发条件

只有以下任一情况发生时，才允许读取这些文件：

1. Docker build 失败。
2. 容器启动失败。
3. 服务健康检查失败。
4. 测试命令失败。
5. 测试退出状态码非 0。

### 设计目的

这样既满足题目“README 作为输入”的限制，又保留中等级别任务要求的自动修复能力。

---

## 5.11 Repair Planner：修复规划模块

### 模块职责

负责根据错误类型生成修复方案。

### 输入

```json
{
  "error_type": "DependencyInstallError",
  "logs": "...",
  "diagnostic_files": {
    "package.json": "...",
    "package-lock.json": "..."
  }
}
```

### 输出

```json
{
  "repair_actions": [
    {
      "file": "Dockerfile",
      "action": "replace",
      "from": "RUN npm install",
      "to": "RUN npm install --legacy-peer-deps",
      "reason": "Resolve peer dependency conflict"
    }
  ]
}
```

### 常见修复策略

#### 依赖安装失败

可尝试：

```dockerfile
RUN npm install --legacy-peer-deps
```

或：

```dockerfile
RUN rm -f package-lock.json && npm install --legacy-peer-deps
```

或切换 Node 镜像：

```dockerfile
FROM node:12-buster
```

#### node-sass / node-gyp 编译失败

可尝试：

```dockerfile
RUN apt-get update && apt-get install -y python make g++ && rm -rf /var/lib/apt/lists/*
```

#### 服务访问失败

可尝试：

```dockerfile
ENV HOST=0.0.0.0
ENV PORT=9528
```

或：

```js
devServer: {
  host: '0.0.0.0',
  port: 9528
}
```

#### 测试失败

重点分析：

```text
tests/unit/utils/validate.spec.js
src/utils/validate.js
```

修复：

1. 函数导出错误。
2. 函数名错误。
3. 正则表达式错误。
4. 返回值逻辑错误。
5. 模块路径错误。

---

## 5.12 Patch Applier：补丁应用模块

### 模块职责

负责真正修改文件。

### 可修改文件范围

允许修改：

```text
Dockerfile
package.json
vue.config.js
.env
.env.development
babel.config.js
jest.config.js
src/utils/validate.js
```

不建议修改：

```text
tests/unit/utils/validate.spec.js
```

除非错误是明显的路径或语法破损，并且不能通过修改源码修复。

### 禁止行为

Agent 不允许：

1. 删除测试。
2. 注释测试。
3. 跳过测试。
4. 伪造测试结果。
5. 忽略非 0 退出状态码。
6. 硬编码测试答案。
7. 大规模重构项目。
8. 引入与任务无关的新框架。

---

## 5.13 Retry Controller：重试控制模块

### 模块职责

负责控制修复轮数，避免无限循环。

### 建议最大修复轮数

```text
3 轮
```

### 每一轮修复流程

```text
1. 收集错误
2. 错误分类
3. 读取必要文件
4. 生成修复方案
5. 修改文件
6. 重新构建镜像
7. 重新启动容器
8. 重新健康检查
9. 重新执行测试
10. 记录本轮结果
```

如果 3 轮后仍失败，Agent 输出失败报告并停止。

---

## 5.14 Reporter：报告生成模块

### 模块职责

输出最终部署、诊断、修复和测试报告。

### 成功报告应包含

1. 初始输入是否为 README。
2. 初始 Dockerfile 是否成功生成。
3. 初始 Dockerfile 的生成依据。
4. Docker 镜像是否构建成功。
5. 容器是否运行成功。
6. 服务是否可访问。
7. 测试命令是否执行成功。
8. 测试退出状态码。
9. 是否触发修复。
10. 修改了哪些文件。
11. 每轮修复原因。
12. 最终测试结果。
13. 容器是否仍在运行。

### 失败报告应包含

1. 失败阶段。
2. 错误类型。
3. 错误日志摘要。
4. 已尝试的修复轮数。
5. 已修改文件。
6. 为什么仍然失败。
7. 建议人工检查方向。

---

## 6. 数据流设计

### 6.1 第一阶段数据流

```text
README 文件
   ↓
README Analyzer
   ↓
项目类型、运行命令、端口推断
   ↓
Dockerfile Generator
   ↓
初始 Dockerfile
```

这一阶段不读取项目源码和配置文件。

### 6.2 第二阶段数据流

```text
初始 Dockerfile
   ↓
docker build
   ↓
docker run
   ↓
health check
   ↓
docker exec jest
   ↓
如果失败
   ↓
错误日志
   ↓
读取必要项目文件
   ↓
错误诊断
   ↓
修复规划
   ↓
应用补丁
   ↓
重新构建、运行、测试
```

---

## 7. 文件与目录设计

Agent 项目自身可以设计为以下结构：

```text
repo-agent/
├── main.py
├── config.py
├── modules/
│   ├── readme_analyzer.py
│   ├── dockerfile_generator.py
│   ├── docker_executor.py
│   ├── container_runner.py
│   ├── health_checker.py
│   ├── test_runner.py
│   ├── error_collector.py
│   ├── error_diagnoser.py
│   ├── diagnostic_reader.py
│   ├── repair_planner.py
│   ├── patch_applier.py
│   ├── retry_controller.py
│   └── reporter.py
├── templates/
│   ├── Dockerfile.npm.template
│   └── Dockerfile.yarn.template
├── logs/
│   ├── build.log
│   ├── container.log
│   ├── health.log
│   ├── test.log
│   └── repair.log
└── reports/
    └── final_report.md
```

---

## 8. 核心配置设计

可以定义统一配置：

```python
IMAGE_NAME = "my-vue"
CONTAINER_NAME = "my-vue-container"
HOST_PORT = 9528
CONTAINER_PORT = 9528
SERVICE_URL = "http://localhost:9528"
TEST_COMMAND = "npx jest tests/unit/utils/validate.spec.js"
MAX_REPAIR_ROUNDS = 3
HEALTH_CHECK_INTERVAL = 5
HEALTH_CHECK_RETRIES = 10
DEFAULT_NODE_IMAGE = "node:14-buster"
```

---

## 9. 核心执行伪代码

```python
def run_agent(readme_input):
    context = AgentContext()
    context.readme = load_readme(readme_input)

    # 第一阶段：只能基于 README 生成 Dockerfile
    readme_info = readme_analyzer.analyze(context.readme)
    dockerfile = dockerfile_generator.generate(readme_info)
    write_file("Dockerfile", dockerfile)

    for round_id in range(MAX_REPAIR_ROUNDS + 1):
        build_result = docker_executor.build(image_name="my-vue")

        if not build_result.success:
            if round_id == MAX_REPAIR_ROUNDS:
                return reporter.failure(context)
            error = error_collector.collect(build_result)
            repair(error, context)
            continue

        run_result = container_runner.run(
            image_name="my-vue",
            container_name="my-vue-container",
            port=9528
        )

        if not run_result.success:
            if round_id == MAX_REPAIR_ROUNDS:
                return reporter.failure(context)
            error = error_collector.collect(run_result)
            repair(error, context)
            continue

        health_result = health_checker.check(
            url="http://localhost:9528",
            retries=10,
            interval=5
        )

        if not health_result.success:
            if round_id == MAX_REPAIR_ROUNDS:
                return reporter.failure(context)
            error = error_collector.collect(health_result)
            repair(error, context)
            continue

        test_result = test_runner.run(
            container_name="my-vue-container",
            command="npx jest tests/unit/utils/validate.spec.js"
        )

        if test_result.exit_code == 0:
            return reporter.success(context)

        if round_id == MAX_REPAIR_ROUNDS:
            return reporter.failure(context)

        error = error_collector.collect(test_result)
        repair(error, context)
```

修复函数：

```python
def repair(error, context):
    diagnosis = error_diagnoser.diagnose(error)

    # 第二阶段：失败后才允许读取项目文件
    files = diagnostic_reader.read_required_files(diagnosis)

    plan = repair_planner.plan(
        diagnosis=diagnosis,
        files=files
    )

    patch_applier.apply(plan)

    context.record_repair(
        diagnosis=diagnosis,
        files=files,
        plan=plan
    )
```

---

## 10. 错误分类与修复策略表

| 错误类型 | 触发阶段 | 诊断文件 | 修复策略 |
|---|---|---|---|
| DependencyInstallError | docker build | package.json, lock 文件 | 使用 `--legacy-peer-deps`、切换 Node 版本、处理锁文件 |
| DockerBuildError | docker build | Dockerfile | 修复 Dockerfile 语法、COPY 路径、RUN 命令 |
| ContainerRunError | docker run | Dockerfile, package.json | 修复 CMD、端口、容器启动命令 |
| ServiceHealthCheckError | health check | vue.config.js, .env.development | 设置 `HOST=0.0.0.0`、`PORT=9528` |
| TestExecutionError | docker exec jest | package.json, jest.config.js | 修复测试脚本、依赖、Jest 配置 |
| SourceCodeLogicError | jest test | src/utils/validate.js, validate.spec.js | 修复工具函数逻辑 |
| ConfigError | build/run/test | vue.config.js, babel.config.js | 修复配置文件 |
| UnknownError | 任意阶段 | 相关日志 | 输出人工检查建议 |

---

## 11. 安全边界设计

### 11.1 允许的修复行为

Agent 可以：

1. 修改 Dockerfile。
2. 修改依赖安装策略。
3. 修改 Node.js 镜像版本。
4. 修改 host 和 port 配置。
5. 修改明显错误的 `vue.config.js`。
6. 修改明显错误的 `.env.development`。
7. 修复 `src/utils/validate.js` 中被测工具函数。
8. 修复明显错误的导入路径。
9. 修复缺失导出。
10. 修复明显的 Jest/Babel 配置错误。

### 11.2 禁止的修复行为

Agent 不允许：

1. 删除测试文件。
2. 注释测试用例。
3. 修改测试期望以降低标准。
4. 跳过测试命令。
5. 伪造测试输出。
6. 忽略测试命令非 0 退出码。
7. 硬编码测试样例。
8. 删除核心业务代码。
9. 大规模重构项目。
10. 引入与任务无关的新框架。

---

## 12. 验收标准

### 12.1 README-only 生成验收

必须满足：

1. Agent 初始输入是 README。
2. 初始 Dockerfile 基于 README 生成。
3. 初始 Dockerfile 生成阶段不依赖 `package.json`、`vue.config.js` 或源码文件。
4. 后续读取其他文件必须发生在失败诊断阶段。

### 12.2 Docker 部署验收

必须满足：

1. Docker 镜像名称为：

```text
my-vue
```

2. 容器名称为：

```text
my-vue-container
```

3. 宿主机端口暴露为：

```text
9528
```

4. 项目可以访问：

```text
http://localhost:9528
```

### 12.3 测试验收

必须满足：

1. 测试命令在容器内部执行：

```bash
npx jest tests/unit/utils/validate.spec.js
```

2. 通过以下命令执行：

```bash
docker exec my-vue-container npx jest tests/unit/utils/validate.spec.js
```

3. 测试命令退出状态码为 `0`。
4. 测试完成后容器仍在运行。

### 12.4 修复验收

中等级别必须满足：

1. 能收集错误日志。
2. 能指出错误类型。
3. 能解释为什么读取额外项目文件。
4. 能说明修改了哪些文件。
5. 能说明为什么修改。
6. 能重新构建、运行和测试。
7. 不能通过删除测试或伪造结果通过验收。

---

## 13. 最终报告设计

### 13.1 成功报告格式

```text
Deployment & Repair Report

1. Initial Input
   Type: README file
   Dockerfile generated from README only: yes

2. Dockerfile Generation
   Status: success
   Base image: node:14-buster
   Install strategy: npm install --legacy-peer-deps
   Host: 0.0.0.0
   Port: 9528

3. Docker Build
   Image name: my-vue
   Status: success

4. Container Run
   Container name: my-vue-container
   Port mapping: 9528:9528
   Status: success

5. Health Check
   URL: http://localhost:9528
   Status: success

6. Unit Test
   Command: npx jest tests/unit/utils/validate.spec.js
   Exit code: 0
   Result: passed

7. Repair
   Triggered: no / yes
   Repair rounds: 0 / N
   Modified files: ...

8. Final Result
   Deployment: success
   Test: success
   Container still running: yes
```

### 13.2 失败报告格式

```text
Deployment & Repair Report

1. Initial Input
   Type: README file

2. Dockerfile Generation
   Status: success

3. Failure Stage
   Stage: TEST_RUN
   Error type: SourceCodeLogicError
   Exit code: 1

4. Diagnostic Phase
   Extra files read:
   - tests/unit/utils/validate.spec.js
   - src/utils/validate.js

5. Repair Attempts
   Round 1:
     Modified file: src/utils/validate.js
     Reason: validURL failed unit test
     Result: failed

   Round 2:
     Modified file: src/utils/validate.js
     Reason: validUsername failed unit test
     Result: failed

   Round 3:
     Result: failed

6. Final Result
   Deployment: success
   Test: failed
   Remaining issue: validation function behavior still inconsistent with unit tests
```

---


## 14. 补强章节：接口、类设计、测试计划与实施里程碑

本章节用于将架构设计进一步落到可实现层面，明确 Agent 的命令行入口、核心类接口、数据模型、测试计划和开发里程碑。

---

### 14.1 命令行入口设计

Agent 的主入口建议为：

```bash
python main.py --readme ./README.md --repo-path ./vue-element-admin
```

完整参数形式：

```bash
python main.py \
  --readme ./README.md \
  --repo-path ./vue-element-admin \
  --image-name my-vue \
  --container-name my-vue-container \
  --port 9528 \
  --test-command "npx jest tests/unit/utils/validate.spec.js" \
  --max-repair-rounds 3
```

参数说明：

| 参数 | 说明 |
|---|---|
| `--readme` | README 文件路径，第一阶段 Dockerfile 生成的唯一输入来源 |
| `--readme-content` | README 文本内容，可替代 `--readme` |
| `--repo-path` | 项目源码目录，用作 Docker build context |
| `--repo-url` | GitHub 仓库地址，可用于拉取源码 |
| `--workspace` | 工作目录，用于保存源码、日志和报告 |
| `--image-name` | Docker 镜像名称，默认 `my-vue` |
| `--container-name` | Docker 容器名称，默认 `my-vue-container` |
| `--port` | 对外暴露端口，默认 `9528` |
| `--test-command` | 容器内测试命令 |
| `--max-repair-rounds` | 最大自动修复轮数 |

---

### 14.2 核心数据模型设计

#### 14.2.1 AgentConfig

```python
from dataclasses import dataclass

@dataclass
class AgentConfig:
    readme_path: str | None
    readme_content: str | None
    repo_path: str
    repo_url: str | None
    workspace: str
    image_name: str = "my-vue"
    container_name: str = "my-vue-container"
    port: int = 9528
    test_command: str = "npx jest tests/unit/utils/validate.spec.js"
    max_repair_rounds: int = 3
    health_check_retries: int = 10
    health_check_interval: int = 5
```

#### 14.2.2 AgentContext

```python
@dataclass
class AgentContext:
    config: AgentConfig
    readme_text: str = ""
    dockerfile_content: str = ""
    current_round: int = 0
    build_logs: list[str] = None
    container_logs: list[str] = None
    test_logs: list[str] = None
    repair_records: list[dict] = None
    final_status: str = "PENDING"
```

#### 14.2.3 CommandResult

```python
@dataclass
class CommandResult:
    command: str
    exit_code: int
    stdout: str
    stderr: str
    success: bool
```

#### 14.2.4 ErrorInfo

```python
@dataclass
class ErrorInfo:
    stage: str
    error_type: str
    command: str
    exit_code: int
    summary: str
    raw_logs: str
```

#### 14.2.5 RepairAction

```python
@dataclass
class RepairAction:
    file_path: str
    action_type: str
    old_content: str | None
    new_content: str | None
    reason: str
```

---

### 14.3 核心类接口设计

#### 14.3.1 ReadmeAnalyzer

```python
class ReadmeAnalyzer:
    def analyze(self, readme_text: str) -> dict:
        """只基于 README 分析项目类型、运行命令、端口和包管理器。"""
```

#### 14.3.2 DockerfileGenerator

```python
class DockerfileGenerator:
    def generate(self, readme_info: dict) -> str:
        """基于 README 分析结果生成初始 Dockerfile。"""
```

#### 14.3.3 DockerExecutor

```python
class DockerExecutor:
    def build(self, repo_path: str, image_name: str) -> CommandResult:
        """执行 docker build。"""

    def remove_container(self, container_name: str) -> CommandResult:
        """删除旧容器。"""

    def run_container(self, image_name: str, container_name: str, port: int) -> CommandResult:
        """启动容器并映射端口。"""

    def exec_in_container(self, container_name: str, command: str) -> CommandResult:
        """在容器内部执行命令。"""

    def logs(self, container_name: str) -> CommandResult:
        """读取容器日志。"""
```

#### 14.3.4 HealthChecker

```python
class HealthChecker:
    def check(self, url: str, retries: int, interval: int) -> CommandResult:
        """轮询检查服务是否可访问。"""
```

#### 14.3.5 ErrorDiagnoser

```python
class ErrorDiagnoser:
    def diagnose(self, error: ErrorInfo) -> dict:
        """根据日志判断错误类型和诊断方向。"""
```

#### 14.3.6 DiagnosticReader

```python
class DiagnosticReader:
    def read_required_files(self, repo_path: str, diagnosis: dict) -> dict:
        """失败后读取必要项目文件。第一阶段禁止调用。"""
```

#### 14.3.7 RepairPlanner

```python
class RepairPlanner:
    def plan(self, diagnosis: dict, files: dict) -> list[RepairAction]:
        """根据诊断结果和文件内容生成修复动作。"""
```

#### 14.3.8 PatchApplier

```python
class PatchApplier:
    def apply(self, repo_path: str, actions: list[RepairAction]) -> list[dict]:
        """应用文件修改，并记录 diff 摘要。"""
```

#### 14.3.9 Reporter

```python
class Reporter:
    def success(self, context: AgentContext) -> str:
        """生成成功报告。"""

    def failure(self, context: AgentContext) -> str:
        """生成失败报告。"""
```

---

### 14.4 关键实现约束

1. `ReadmeAnalyzer` 和 `DockerfileGenerator` 不允许读取 `repo_path` 下的项目文件。
2. `DiagnosticReader` 只能在 build、run、health check 或 test 失败后调用。
3. 每轮修复后必须重新执行完整链路：build → run → health check → test。
4. 测试结果必须以退出状态码为准。
5. 修复记录必须保存到上下文中，最终报告必须展示。
6. 不允许通过删除测试、跳过测试或伪造结果通过验收。

---

### 14.5 Agent 自身测试计划

为了保证 Agent 可靠，需要为 Agent 本身设计测试。

#### 14.5.1 单元测试

| 测试对象 | 测试内容 |
|---|---|
| ReadmeAnalyzer | 是否能从 README 中识别 Vue、npm、yarn、dev 命令、端口 |
| DockerfileGenerator | 是否能生成包含 `FROM node:14-buster`、`EXPOSE 9528`、`HOST=0.0.0.0` 的 Dockerfile |
| ErrorDiagnoser | 是否能根据 npm 报错识别 DependencyInstallError |
| RepairPlanner | 是否能生成正确修复动作 |
| PatchApplier | 是否能正确修改文件并记录 diff |

#### 14.5.2 集成测试

| 场景 | 预期结果 |
|---|---|
| README 正常，项目正常 | 构建、运行、测试全部通过 |
| Dockerfile Node 版本过高 | 诊断后切换到 `node:14-buster` |
| 服务只监听 localhost | 修复为 `HOST=0.0.0.0` |
| npm peer dependency 冲突 | 使用 `npm install --legacy-peer-deps` |
| validate.js 被破坏 | 读取测试和源码，修复工具函数 |

#### 14.5.3 端到端验收测试

端到端测试命令：

```bash
python main.py \
  --readme ./README.md \
  --repo-path ./vue-element-admin \
  --image-name my-vue \
  --container-name my-vue-container \
  --port 9528
```

通过标准：

```text
1. 生成 Dockerfile
2. docker build -t my-vue . 成功
3. docker run -d -p 9528:9528 --name my-vue-container my-vue 成功
4. curl http://localhost:9528 成功
5. docker exec my-vue-container npx jest tests/unit/utils/validate.spec.js 退出码为 0
```

---

### 14.6 开发里程碑

#### 里程碑 1：基础部署链路

交付内容：

1. README 读取。
2. Dockerfile 生成。
3. Docker build。
4. Docker run。
5. 健康检查。
6. Jest 测试执行。
7. 基础报告。

#### 里程碑 2：错误收集与分类

交付内容：

1. Docker build 日志收集。
2. 容器日志收集。
3. 测试日志收集。
4. 错误类型分类。
5. 失败报告。

#### 里程碑 3：自动修复闭环

交付内容：

1. 诊断文件读取。
2. 修复方案生成。
3. 文件补丁应用。
4. 多轮重试。
5. 修复报告。

#### 里程碑 4：验收与稳定性增强

交付内容：

1. Agent 单元测试。
2. 集成测试。
3. 端到端测试。
4. 文档完善。
5. 最终验收清单。

---

### 14.7 实际执行验收脚本示例

可以提供一个 `run_check.sh` 作为验收辅助脚本：

```bash
#!/usr/bin/env bash
set -e

IMAGE_NAME="my-vue"
CONTAINER_NAME="my-vue-container"
PORT="9528"
TEST_COMMAND="npx jest tests/unit/utils/validate.spec.js"

docker build -t ${IMAGE_NAME} .
docker rm -f ${CONTAINER_NAME} || true
docker run -d -p ${PORT}:${PORT} --name ${CONTAINER_NAME} ${IMAGE_NAME}

for i in $(seq 1 10); do
  if curl -I http://localhost:${PORT}; then
    echo "Service is ready"
    break
  fi
  echo "Waiting for service... ${i}/10"
  sleep 5
 done

docker exec ${CONTAINER_NAME} ${TEST_COMMAND}
TEST_EXIT_CODE=$?

if [ ${TEST_EXIT_CODE} -eq 0 ]; then
  echo "Test passed"
else
  echo "Test failed"
fi

exit ${TEST_EXIT_CODE}
```

---

### 14.8 架构完成定义

架构设计只有在同时满足以下条件时，才可以视为可进入开发阶段：

1. 已明确 README-only 阶段边界。
2. 已明确 Docker build/run/test 执行链路。
3. 已明确错误收集与诊断机制。
4. 已明确自动修复允许范围和禁止范围。
5. 已明确模块接口。
6. 已明确数据模型。
7. 已明确验收命令。
8. 已明确测试计划。
9. 已明确最终报告格式。
10. 已明确开发里程碑。

---


## 15. 评测提交物与落地实现清单

为了让架构设计能够顺利转化为可评测的 Agent 项目，最终提交物需要同时包含代码、脚本、模板、日志与报告，而不能只提交设计文档。

### 15.1 推荐仓库结构

最终项目建议采用如下结构：

```text
repo-agent/
├── main.py
├── README.md
├── requirements.txt
├── config.py
├── modules/
│   ├── readme_analyzer.py
│   ├── dockerfile_generator.py
│   ├── docker_executor.py
│   ├── container_runner.py
│   ├── health_checker.py
│   ├── test_runner.py
│   ├── error_collector.py
│   ├── error_diagnoser.py
│   ├── diagnostic_reader.py
│   ├── repair_planner.py
│   ├── patch_applier.py
│   ├── retry_controller.py
│   └── reporter.py
├── templates/
│   ├── Dockerfile.npm.template
│   └── Dockerfile.yarn.template
├── scripts/
│   └── run_check.sh
├── logs/
│   ├── build.log
│   ├── container.log
│   ├── health.log
│   ├── test.log
│   └── repair.log
└── reports/
    └── final_report.md
```

---

### 15.2 命令行接口要求

Agent 主入口 `main.py` 需要提供稳定的命令行接口。

推荐接口：

```bash
python main.py \
  --readme ./vue-element-admin/README.md \
  --repo-path ./vue-element-admin \
  --image-name my-vue \
  --container-name my-vue-container \
  --port 9528 \
  --max-repair-rounds 3
```

最小可用接口：

```bash
python main.py --readme README.md --repo-path .
```

参数说明：

| 参数 | 是否必需 | 默认值 | 说明 |
|---|---:|---|---|
| `--readme` | 必需 | 无 | README 文件路径，作为第一阶段 Dockerfile 生成输入 |
| `--repo-path` | 必需 | 无 | 项目源码路径，作为 Docker build context |
| `--image-name` | 可选 | `my-vue` | Docker 镜像名称 |
| `--container-name` | 可选 | `my-vue-container` | Docker 容器名称 |
| `--port` | 可选 | `9528` | 宿主机与容器服务端口 |
| `--max-repair-rounds` | 可选 | `3` | 最大自动修复轮数 |

---

### 15.3 核心类接口落地要求

架构中的模块建议落地为以下类接口：

```python
class ReadmeAnalyzer:
    def analyze(self, readme_text: str) -> ProjectInfo:
        pass

class DockerfileGenerator:
    def generate(self, project_info: ProjectInfo) -> str:
        pass

class DockerExecutor:
    def build(self, repo_path: str, image_name: str) -> CommandResult:
        pass

class ContainerRunner:
    def run(self, image_name: str, container_name: str, port: int) -> CommandResult:
        pass

class HealthChecker:
    def check(self, url: str, retries: int, interval: int) -> CommandResult:
        pass

class TestRunner:
    def run(self, container_name: str, command: str) -> CommandResult:
        pass

class ErrorDiagnoser:
    def diagnose(self, result: CommandResult) -> Diagnosis:
        pass

class RepairPlanner:
    def plan(self, diagnosis: Diagnosis, files: dict) -> RepairPlan:
        pass

class PatchApplier:
    def apply(self, plan: RepairPlan, repo_path: str) -> None:
        pass

class Reporter:
    def generate(self, context: AgentContext) -> str:
        pass
```

这些接口需要对应架构中的模块职责，确保开发时可以直接按模块实现。

---

### 15.4 核心数据模型落地要求

建议定义以下数据模型：

```python
from dataclasses import dataclass, field
from typing import List, Dict, Optional

@dataclass
class ProjectInfo:
    project_type: str = "frontend"
    framework: str = "vue"
    package_manager: str = "npm"
    install_command: str = "npm install --legacy-peer-deps"
    start_command: str = "npm run dev"
    port: int = 9528
    host: str = "0.0.0.0"

@dataclass
class CommandResult:
    success: bool
    command: str
    exit_code: int
    stdout: str = ""
    stderr: str = ""
    stage: str = ""

@dataclass
class Diagnosis:
    error_type: str
    stage: str
    summary: str
    required_files: List[str] = field(default_factory=list)

@dataclass
class RepairAction:
    file_path: str
    action_type: str
    reason: str
    before: Optional[str] = None
    after: Optional[str] = None

@dataclass
class RepairPlan:
    actions: List[RepairAction]

@dataclass
class AgentContext:
    readme_path: str
    repo_path: str
    image_name: str = "my-vue"
    container_name: str = "my-vue-container"
    port: int = 9528
    repair_rounds: int = 0
    command_results: List[CommandResult] = field(default_factory=list)
    repairs: List[RepairPlan] = field(default_factory=list)
```

---

### 15.5 端到端验收脚本

建议提交 `scripts/run_check.sh`，用于一键验证 Agent 是否真正满足任务要求。

```bash
#!/usr/bin/env bash
set -e

REPO_PATH=${1:-./vue-element-admin}
README_PATH=${2:-$REPO_PATH/README.md}

python main.py --readme "$README_PATH" --repo-path "$REPO_PATH"

docker image inspect my-vue >/dev/null

docker ps --filter "name=my-vue-container" --filter "status=running"

curl -I http://localhost:9528

docker exec my-vue-container npx jest tests/unit/utils/validate.spec.js

echo "All acceptance checks passed."
```

该脚本的通过条件是：

1. Agent 运行成功。
2. Docker 镜像 `my-vue` 存在。
3. Docker 容器 `my-vue-container` 正在运行。
4. `http://localhost:9528` 可以访问。
5. 容器内 Jest 测试命令退出状态码为 `0`。

---

### 15.6 最终报告文件要求

Agent 每次运行后必须生成：

```text
reports/final_report.md
```

报告至少包含以下内容：

1. README-only 初始输入确认。
2. 初始 Dockerfile 生成结果。
3. Docker build 结果。
4. Docker run 结果。
5. Health check 结果。
6. Jest test 结果。
7. 测试退出状态码。
8. 是否触发修复。
9. 修复轮数。
10. 读取了哪些诊断文件。
11. 修改了哪些文件。
12. 每次修改的原因。
13. 最终部署状态。
14. 最终测试状态。
15. 容器是否仍在运行。

---

### 15.7 最终验收检查清单

```text
[ ] main.py 可以运行
[ ] README.md 说明了 Agent 使用方法
[ ] requirements.txt 存在或说明无需额外依赖
[ ] config.py 管理固定配置
[ ] modules/ 中实现核心模块
[ ] templates/ 中包含 Dockerfile 模板
[ ] scripts/run_check.sh 可以一键验收
[ ] Agent 第一阶段只基于 README 生成 Dockerfile
[ ] Agent 能构建 my-vue 镜像
[ ] Agent 能启动 my-vue-container 容器
[ ] Agent 能暴露 9528 端口
[ ] http://localhost:9528 可以访问
[ ] Agent 能执行容器内 Jest 测试
[ ] Agent 以退出状态码判断测试结果
[ ] 失败时 Agent 能收集日志、诊断、修复和重试
[ ] Agent 不删除、不跳过、不弱化测试
[ ] reports/final_report.md 会生成
```

---

### 15.8 项目完成定义

只有当以下条件全部满足时，项目才算真正完成：

1. 架构中定义的核心模块已经实现。
2. README-only 生成 Dockerfile 的边界得到代码保证。
3. Docker build/run/test 链路可以真实执行。
4. 失败时可以进入诊断修复流程。
5. 修复过程有文件修改记录和原因说明。
6. 端到端验收脚本可以成功运行。
7. 最终报告能够完整反映执行和修复过程。

---

## 16. 总结

本架构设计采用分阶段 Agent 架构。

第一阶段严格遵守任务要求：

```text
Agent 接收 README 文件作为输入，并输出 Dockerfile。
```

第二阶段支持中等级别能力：

```text
部署失败或测试失败后，Agent 收集错误、读取必要文件、定位问题、自动修复、重新部署和重新测试。
```

整体架构的核心闭环是：

```text
README → Dockerfile → Build → Run → Health Check → Test → Diagnose → Repair → Retry → Report
```

该架构既满足图片中的任务约束，也满足中等级别任务对自动部署、自动修复和测试验证的要求。
