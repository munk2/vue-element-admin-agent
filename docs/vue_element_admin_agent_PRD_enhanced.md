# PRD 用户需求文档：Vue Element Admin 自动化部署、诊断修复与测试 Agent

## 1. 文档概述

本文档用于描述一个中等级别自动化 Agent 的用户需求。该 Agent 面向 GitHub 代码仓库的自动化部署、问题诊断、自动修复和测试验证场景。

目标仓库：

```text
https://github.com/PanJiaChen/vue-element-admin
```

本任务对应 **Agent Task: Repo Development** 中的中等级别任务。与简单级别相比，中等级别不仅要求 Agent 能够生成 Dockerfile、构建镜像、运行容器和执行测试，还要求 Agent 在部署或测试失败时，能够自动收集错误、定位问题并尝试修复。

需要特别注意：任务要求中明确指出：

```text
The agent accepts the README file of the repository as input and outputs a Dockerfile for the project.
```

因此，本 PRD 将任务明确拆分为两个阶段：

1. **第一阶段：README-only Dockerfile 生成阶段**
   - Agent 只能基于 README 文件信息分析项目类型、运行命令和端口信息。
   - Agent 输出初始 Dockerfile。
   - 不应在此阶段依赖 `package.json`、`vue.config.js`、`.env` 或源码文件。

2. **第二阶段：部署、诊断与自动修复阶段**
   - Agent 使用第一阶段生成的 Dockerfile 构建镜像、运行容器并执行测试。
   - 如果部署或测试失败，Agent 可以读取 Docker 日志、容器日志、项目配置文件和源码文件。
   - Agent 可以根据错误信息修改 Dockerfile、环境配置或相关源码文件，并重新部署和测试。

---

## 2. 项目背景

用户需要对一个指定的 Vue 前端项目进行自动化部署、诊断修复和测试验证。目标项目为：

```text
vue-element-admin
```

该项目是一个较老版本的 Vue 2 后台管理系统项目，通常需要 Node.js、npm/yarn、Vue CLI 和 Jest 测试环境。

中等级别任务假设：项目中的多个文件可能已经被人为修改，这些修改可能导致项目在部署或测试过程中出现问题。

可能出现的问题包括：

1. Dockerfile 不存在或不正确。
2. Node.js 版本不兼容。
3. npm 依赖安装失败。
4. 依赖锁文件冲突。
5. `node-sass` 或原生依赖编译失败。
6. 容器启动失败。
7. 前端服务没有监听 `0.0.0.0`。
8. 端口不是 `9528`。
9. 服务启动后宿主机无法访问。
10. Jest 测试命令执行失败。
11. 测试文件路径错误。
12. 被测源码逻辑被修改导致测试失败。

---

## 3. 任务目标

本任务的核心目标是：

开发一个 Agent，使其能够在只接收 README 文件作为初始输入的情况下，生成适用于该项目的 Dockerfile，并在后续部署和测试过程中自动发现、诊断和修复问题。

具体目标包括：

1. Agent 接收仓库 README 文件作为初始输入。
2. Agent 仅基于 README 文件生成初始 Dockerfile。
3. Agent 使用生成的 Dockerfile 构建 Docker 镜像。
4. Docker 镜像名称必须为：

```text
my-vue
```

5. Agent 基于该镜像启动 Docker 容器。
6. Agent 运行容器时需要暴露宿主机端口：

```text
9528
```

7. Agent 需要使项目能够通过以下地址访问：

```text
http://localhost:9528
```

8. Agent 需要在容器内部执行测试命令：

```bash
npx jest tests/unit/utils/validate.spec.js
```

9. 如果部署或测试失败，Agent 需要收集错误日志。
10. Agent 需要根据错误日志判断问题类型。
11. Agent 可以在诊断阶段进一步读取项目配置文件和源码文件。
12. Agent 可以修改 Dockerfile、环境配置文件或相关源码文件。
13. Agent 需要重新构建、重新运行并重新测试。
14. Agent 需要输出完整的部署、诊断、修复和测试报告。

---

## 4. 输入需求

### 4.1 第一阶段输入：README 文件

在 Dockerfile 生成阶段，Agent 的输入应限定为仓库 README 文件。

README 文件可能以以下形式提供：

1. README 文件路径。
2. README 文件内容。
3. 评测系统传入的 README 文本。

Agent 在第一阶段需要从 README 中分析：

1. 项目名称。
2. 项目技术栈。
3. 是否为 Vue 前端项目。
4. 是否使用 Node.js。
5. 安装依赖命令。
6. 启动开发服务命令。
7. 构建命令。
8. 测试命令。
9. 默认访问端口。
10. 是否出现 `npm`、`yarn`、`vue-cli-service`、`serve` 等关键词。

第一阶段要求：

```text
Agent 必须能够仅基于 README 文件生成初始 Dockerfile。
```

第一阶段不应强依赖以下文件：

```text
package.json
package-lock.json
yarn.lock
vue.config.js
.env
.env.development
src/
tests/
```

这些文件只能在第二阶段的部署、诊断与修复过程中使用。

### 4.2 第二阶段输入：项目运行环境与源码访问能力

在 Dockerfile 生成完成后，Agent 需要使用该 Dockerfile 对项目进行构建、运行和测试。

为了完成 Docker 构建和测试，评测环境应提供项目源码的访问能力。项目源码可以通过以下方式之一获得：

1. 当前工作目录已经是项目源码根目录。
2. 评测系统提供项目源码目录。
3. Agent 可以根据任务上下文中的仓库地址拉取源码。
4. Agent 可以通过挂载源码目录作为 Docker build context。
5. Agent 可以在容器运行后通过 `docker exec`、`docker cp` 等方式读取或修改文件。

第二阶段中，Agent 被允许读取和分析以下文件：

```text
README.md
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

但需要强调：

```text
读取这些文件是部署失败或测试失败后的诊断修复行为，不属于第一阶段 Dockerfile 生成的初始输入。
```

---

## 5. 输出需求

### 5.1 第一阶段输出：初始 Dockerfile

Agent 需要基于 README 文件生成初始 Dockerfile。

推荐 Dockerfile：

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

如果 README 明确说明使用 yarn，则可以生成：

```dockerfile
FROM node:14-buster

WORKDIR /app

COPY package.json yarn.lock ./

RUN yarn install --frozen-lockfile

COPY . .

EXPOSE 9528

ENV HOST=0.0.0.0
ENV PORT=9528

CMD ["yarn", "dev"]
```

Dockerfile 需要满足：

1. 使用合适的 Node.js 基础镜像。
2. 设置容器工作目录。
3. 安装项目依赖。
4. 拷贝项目源码。
5. 设置服务监听地址为 `0.0.0.0`。
6. 设置端口为 `9528`。
7. 暴露端口 `9528`。
8. 启动项目开发服务。
9. 保证容器主进程持续运行。

### 5.2 Docker 镜像输出

Agent 需要构建 Docker 镜像，镜像名称固定为：

```text
my-vue
```

构建命令：

```bash
docker build -t my-vue .
```

如果构建成功，Agent 需要记录：

```text
Docker image my-vue built successfully.
```

如果构建失败，Agent 需要收集构建日志并进入诊断修复流程。

### 5.3 Docker 容器输出

Agent 需要运行 Docker 容器，容器名称建议为：

```text
my-vue-container
```

运行命令：

```bash
docker rm -f my-vue-container || true
docker run -d -p 9528:9528 --name my-vue-container my-vue
```

容器需要满足：

1. 容器处于运行状态。
2. 宿主机端口 `9528` 映射到容器端口 `9528`。
3. 容器内服务监听 `0.0.0.0`。
4. 用户可以访问：

```text
http://localhost:9528
```

5. 测试结束后，容器应继续保持运行，直到最终报告输出完成。

### 5.4 测试执行输出

Agent 需要在容器内部执行：

```bash
npx jest tests/unit/utils/validate.spec.js
```

推荐执行方式：

```bash
docker exec my-vue-container npx jest tests/unit/utils/validate.spec.js
```

测试是否通过应以退出状态码为主要判断依据：

```text
退出状态码为 0：测试通过
退出状态码非 0：测试失败
```

测试输出中出现 `PASS`、`FAIL`、`Tests: passed`、`Tests: failed` 等信息可以作为辅助判断依据，但不能替代退出状态码判断。

### 5.5 诊断与修复报告输出

中等级别任务必须输出诊断与修复报告。

报告需要包含：

1. 初始 Dockerfile 生成依据。
2. Docker build 是否成功。
3. 容器是否成功运行。
4. 服务健康检查是否通过。
5. 测试命令是否执行成功。
6. 如果失败，失败发生在哪一步。
7. 错误日志摘要。
8. 错误类型判断。
9. Agent 读取了哪些额外文件。
10. Agent 修改了哪些文件。
11. 每个文件修改的原因。
12. 修改前后的关键差异。
13. 重新执行了哪些命令。
14. 最终部署是否成功。
15. 最终测试是否通过。
16. 如果仍失败，剩余问题是什么。

---

## 6. 功能需求

### 6.1 README-only Dockerfile 生成能力

Agent 必须能够仅基于 README 文件生成初始 Dockerfile。

Agent 需要从 README 中推断：

1. 项目是否为前端项目。
2. 项目是否基于 Vue。
3. 是否使用 Node.js。
4. 是否使用 npm 或 yarn。
5. 安装依赖命令。
6. 启动服务命令。
7. 项目访问端口。
8. 是否存在测试命令说明。

如果 README 信息不完整，Agent 应使用合理默认策略：

1. 默认认为项目为 Node.js/Vue 前端项目。
2. 默认使用 `node:14-buster`。
3. 默认使用 `npm install --legacy-peer-deps`。
4. 默认使用 `npm run dev` 启动。
5. 默认设置 `HOST=0.0.0.0`。
6. 默认设置 `PORT=9528`。
7. 默认暴露 `9528` 端口。

### 6.2 Dockerfile 生成策略

由于 `vue-element-admin` 是较老版本 Vue 项目，Agent 生成 Dockerfile 时应优先考虑兼容性，而不是镜像体积。

推荐基础镜像优先级：

```text
优先级 1：node:14-buster
优先级 2：node:12-buster
优先级 3：node:14
优先级 4：node:12
```

不建议默认优先使用：

```text
node:14-alpine
node:12-alpine
```

原因是 Alpine 镜像对老旧前端项目中的原生依赖编译不一定友好，可能增加 `node-sass`、`node-gyp` 等依赖安装失败的概率。

### 6.3 依赖安装策略

Agent 初始 Dockerfile 应优先使用：

```dockerfile
RUN npm install --legacy-peer-deps
```

原因是老旧前端项目容易出现 npm peer dependency 冲突。

如果后续构建失败，Agent 可以在诊断阶段尝试以下策略：

策略一：使用普通安装：

```dockerfile
RUN npm install
```

策略二：使用锁文件安装：

```dockerfile
RUN npm ci
```

策略三：忽略旧锁文件：

```dockerfile
RUN rm -f package-lock.json && npm install --legacy-peer-deps
```

策略四：切换 Node.js 版本：

```dockerfile
FROM node:12-buster
```

策略五：安装编译工具链：

```dockerfile
RUN apt-get update && apt-get install -y python make g++ && rm -rf /var/lib/apt/lists/*
```

这些属于第二阶段的诊断修复策略。

### 6.4 服务 host 与端口策略

Agent 生成初始 Dockerfile 时，应显式设置：

```dockerfile
ENV HOST=0.0.0.0
ENV PORT=9528
```

原因是前端开发服务如果只监听 `localhost`，即使容器启动成功，宿主机也可能无法通过端口映射访问。

如果后续服务访问失败，Agent 可以在诊断阶段读取并修改：

```text
vue.config.js
.env
.env.development
package.json
```

可采用修复方式包括：

```env
HOST=0.0.0.0
PORT=9528
```

或：

```js
devServer: {
  host: '0.0.0.0',
  port: 9528
}
```

或修改启动命令：

```dockerfile
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0", "--port", "9528"]
```

### 6.5 Docker 镜像构建能力

Agent 需要执行：

```bash
docker build -t my-vue .
```

如果成功，继续启动容器。

如果失败，Agent 需要：

1. 收集 Docker build 日志。
2. 判断失败阶段。
3. 判断是否为依赖安装失败、Node.js 版本问题、锁文件问题或 Dockerfile 语法问题。
4. 读取必要项目文件。
5. 修改 Dockerfile 或依赖安装策略。
6. 重新构建镜像。

### 6.6 Docker 容器运行能力

Agent 需要执行：

```bash
docker rm -f my-vue-container || true
docker run -d -p 9528:9528 --name my-vue-container my-vue
```

如果容器运行失败，Agent 需要：

1. 检查容器名称冲突。
2. 检查端口是否被占用。
3. 检查镜像是否存在。
4. 查看容器日志。
5. 判断是否为启动命令错误。
6. 尝试修复 Dockerfile 中的 `CMD` 或环境变量配置。

### 6.7 服务健康检查能力

Agent 需要在容器启动后等待前端服务完成初始化。

推荐轮询策略：

```bash
for i in $(seq 1 10); do
  if curl -I http://localhost:9528; then
    echo "Service is ready."
    break
  fi
  echo "Waiting for service to start... attempt $i/10"
  sleep 5
done
```

要求：

1. 每隔 5 秒检查一次。
2. 最多检查 10 次。
3. 如果任意一次成功，则继续执行测试。
4. 如果全部失败，则收集容器日志。
5. 如果失败原因明确，Agent 可以尝试修复后重新运行。

### 6.8 测试执行能力

Agent 需要在容器内部执行：

```bash
npx jest tests/unit/utils/validate.spec.js
```

推荐命令：

```bash
docker exec my-vue-container npx jest tests/unit/utils/validate.spec.js
```

Agent 需要记录：

1. 测试命令。
2. 测试输出。
3. 退出状态码。
4. 是否有 `PASS`。
5. 是否有 `FAIL`。
6. 失败用例名称。
7. 失败断言信息。
8. 失败堆栈信息。

测试通过的核心标准是：

```text
docker exec 命令退出状态码为 0
```

### 6.9 诊断阶段项目文件读取能力

当以下任一情况发生时，Agent 可以进入诊断阶段并读取项目内其他文件：

1. Docker build 失败。
2. 容器启动失败。
3. 服务健康检查失败。
4. Jest 命令执行失败。
5. 测试退出状态码非 0。

诊断阶段允许读取：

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

读取这些文件的目的包括：

1. 判断真实依赖管理方式。
2. 判断真实启动脚本。
3. 判断端口和 host 配置。
4. 判断测试配置。
5. 定位测试失败对应的源码函数。
6. 判断是否需要修改 Dockerfile 或项目配置。

### 6.10 自动修复能力

Agent 需要根据错误类型自动修复问题。

常见错误类型包括：

```text
DependencyInstallError
DockerBuildError
ContainerRunError
ServiceHealthCheckError
TestExecutionError
SourceCodeLogicError
ConfigError
UnknownError
```

Agent 可以修复的问题包括：

1. Dockerfile 中 Node.js 版本不合理。
2. Dockerfile 中依赖安装命令不合理。
3. Dockerfile 缺少 `HOST=0.0.0.0`。
4. Dockerfile 缺少 `PORT=9528`。
5. Dockerfile 中启动命令错误。
6. `vue.config.js` 中端口或 host 配置错误。
7. `.env.development` 中端口或 host 配置错误。
8. `package.json` 中 script 配置明显错误。
9. `src/utils/validate.js` 中被测试函数存在明显逻辑错误。
10. Jest 或 Babel 配置存在明显错误。

### 6.11 测试失败修复能力

如果测试失败，Agent 需要重点分析：

```text
tests/unit/utils/validate.spec.js
src/utils/validate.js
```

Agent 应根据 Jest 输出判断失败的函数和原因。

可能需要修复的问题包括：

1. 函数没有正确导出。
2. 函数名称被改错。
3. 模块导入路径错误。
4. 工具函数实现逻辑错误。
5. 正则表达式错误。
6. 返回值类型错误。
7. 测试环境配置错误。

Agent 可以修复 `src/utils/validate.js` 中的明显错误。

但是 Agent 不允许为了通过测试而进行以下行为：

1. 删除测试文件。
2. 注释掉测试用例。
3. 修改测试期望以降低标准。
4. 跳过测试。
5. 伪造测试结果。
6. 仅针对测试输入硬编码返回值。
7. 忽略非 0 退出状态码。

### 6.12 自动修复迭代能力

Agent 需要支持有限次数的自动修复迭代。

推荐最大修复轮数：

```text
3 轮
```

每一轮流程如下：

```text
执行部署/测试
如果失败，收集日志
判断错误类型
读取必要文件
修改相关文件
重新构建镜像
重新启动容器
重新健康检查
重新执行测试
记录本轮结果
```

如果 3 轮后仍失败，Agent 应停止继续修改，并输出无法自动修复报告。

---

## 7. 非功能需求

### 7.1 输入约束兼容性

Agent 必须兼容题目中“README 作为输入”的要求。

具体要求：

1. 初始 Dockerfile 生成阶段只能依赖 README。
2. 不应在第一阶段假设已经可以读取 `package.json`。
3. 不应在第一阶段假设已经可以读取源码文件。
4. 其他项目文件只能在部署或测试失败后的诊断阶段读取。
5. 最终报告需要区分“初始 README 推断”和“后续诊断读取”的信息来源。

### 7.2 自动化程度

Agent 应尽可能自动完成以下流程：

1. 接收 README。
2. 基于 README 生成 Dockerfile。
3. 构建 Docker 镜像。
4. 启动 Docker 容器。
5. 等待服务启动。
6. 验证页面访问。
7. 执行测试。
8. 收集错误。
9. 诊断错误。
10. 读取必要项目文件。
11. 修复错误。
12. 重新部署。
13. 重新测试。
14. 输出报告。

### 7.3 可复现性

Agent 的执行过程应具有可复现性。

要求：

1. 镜像名称固定为 `my-vue`。
2. 容器名称固定为 `my-vue-container`。
3. 端口固定为 `9528`。
4. 测试命令固定为：

```bash
npx jest tests/unit/utils/validate.spec.js
```

5. 每轮修复后都需要重新构建镜像。
6. 每轮修复后都需要重新启动容器。
7. 每轮修复后都需要重新执行健康检查和测试。

### 7.4 稳健性

Agent 应能处理老旧前端项目中的常见问题：

1. Node.js 版本不匹配。
2. npm 版本不匹配。
3. 依赖锁文件冲突。
4. peer dependency 冲突。
5. `node-sass` 编译失败。
6. `node-gyp` 编译失败。
7. 服务监听地址错误。
8. 服务端口错误。
9. 服务启动等待时间不足。
10. Jest 配置错误。
11. 工具函数逻辑错误。

### 7.5 可解释性

Agent 的每次修复都必须有解释。

最终报告需要说明：

1. 为什么失败。
2. 错误发生在哪一步。
3. 读取了哪些额外文件。
4. 为什么读取这些文件。
5. 修改了哪些文件。
6. 为什么这样修改。
7. 修改后是否解决问题。
8. 如果没有解决，剩余问题是什么。

### 7.6 修复安全性

Agent 的修复行为需要遵守边界。

允许：

1. 修复 Dockerfile。
2. 修复明显错误的环境变量。
3. 修复错误端口。
4. 修复错误 host。
5. 修复明显错误的工具函数。
6. 修复错误导入路径。
7. 修复缺失导出。
8. 修复 Jest/Babel 明显配置错误。

不允许：

1. 删除测试。
2. 跳过测试。
3. 修改测试使其变弱。
4. 硬编码测试答案。
5. 删除核心代码。
6. 伪造测试结果。
7. 忽略失败退出状态码。
8. 只做字符串匹配而不检查退出状态码。

---

## 8. 详细执行流程

### 8.1 第一步：接收 README 输入

Agent 接收仓库 README 文件作为输入。

输入形式可以是：

```text
README 文件内容
```

或：

```text
README 文件路径
```

### 8.2 第二步：基于 README 分析项目

Agent 根据 README 判断：

1. 项目是否为 Vue 项目。
2. 是否需要 Node.js 环境。
3. 使用 npm 还是 yarn。
4. 启动命令是什么。
5. 端口是否为 `9528`。
6. 是否存在测试说明。

### 8.3 第三步：生成初始 Dockerfile

Agent 仅基于 README 生成 Dockerfile。

推荐输出：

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

### 8.4 第四步：构建 Docker 镜像

Agent 在项目源码构建上下文中执行：

```bash
docker build -t my-vue .
```

如果失败，进入诊断修复流程。

### 8.5 第五步：启动 Docker 容器

Agent 执行：

```bash
docker rm -f my-vue-container || true
docker run -d -p 9528:9528 --name my-vue-container my-vue
```

如果失败，进入诊断修复流程。

### 8.6 第六步：服务健康检查

Agent 执行轮询健康检查：

```bash
for i in $(seq 1 10); do
  if curl -I http://localhost:9528; then
    echo "Service is ready."
    break
  fi
  echo "Waiting for service to start... attempt $i/10"
  sleep 5
done
```

如果失败，执行：

```bash
docker logs my-vue-container
```

并进入诊断修复流程。

### 8.7 第七步：执行测试命令

Agent 执行：

```bash
docker exec my-vue-container npx jest tests/unit/utils/validate.spec.js
```

Agent 记录测试输出和退出状态码。

### 8.8 第八步：判断是否需要诊断修复

如果满足以下任一条件，则进入诊断修复流程：

1. Docker build 失败。
2. 容器启动失败。
3. 健康检查失败。
4. 测试命令执行失败。
5. 测试退出状态码非 0。

### 8.9 第九步：读取必要项目文件

进入诊断阶段后，Agent 可以读取项目文件。

允许读取：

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

Agent 需要说明读取这些文件的原因。

### 8.10 第十步：错误分类

Agent 需要将错误归类为以下类型之一：

```text
DependencyInstallError
DockerBuildError
ContainerRunError
ServiceHealthCheckError
TestExecutionError
SourceCodeLogicError
ConfigError
UnknownError
```

### 8.11 第十一步：自动修复

Agent 根据错误类型进行修复。

示例：

如果错误是依赖安装失败：

```text
切换 Node.js 镜像版本
修改 npm install 策略
处理 package-lock.json 冲突
安装必要编译工具
```

如果错误是服务访问失败：

```text
设置 HOST=0.0.0.0
设置 PORT=9528
修复 vue.config.js 或 .env.development
```

如果错误是测试失败：

```text
检查 tests/unit/utils/validate.spec.js
检查 src/utils/validate.js
修复被测函数实现
```

### 8.12 第十二步：重新构建、运行和测试

修复后，Agent 重新执行：

```bash
docker build -t my-vue .
docker rm -f my-vue-container || true
docker run -d -p 9528:9528 --name my-vue-container my-vue
```

然后重新执行健康检查和测试。

### 8.13 第十三步：控制修复轮数

Agent 最多进行 3 轮自动修复。

如果 3 轮后仍失败，Agent 停止继续修改，并输出失败报告。

### 8.14 第十四步：输出最终报告

最终报告需要包含：

1. 初始输入是否为 README。
2. 初始 Dockerfile 是否仅基于 README 生成。
3. Docker build 是否成功。
4. 容器是否启动成功。
5. 健康检查是否通过。
6. 测试是否通过。
7. 是否触发诊断修复。
8. 诊断阶段读取了哪些文件。
9. 修改了哪些文件。
10. 修复了几轮。
11. 每轮修复原因。
12. 最终部署结果。
13. 最终测试结果。

---

## 9. 验收标准

### 9.1 README-only 输入验收标准

Agent 必须满足：

1. 初始输入为 README 文件。
2. 初始 Dockerfile 生成过程只依赖 README。
3. 不能在第一阶段强制要求读取 `package.json`。
4. 不能在第一阶段强制要求读取源码文件。
5. 如果需要读取其他文件，必须发生在部署或测试失败后的诊断阶段。

### 9.2 部署验收标准

部署成功需要满足：

1. Docker 镜像 `my-vue` 构建成功。
2. Docker 容器 `my-vue-container` 启动成功。
3. 宿主机端口 `9528` 映射到容器端口 `9528`。
4. 容器内服务监听 `0.0.0.0`。
5. 健康检查通过。
6. 用户可以访问：

```text
http://localhost:9528
```

### 9.3 测试验收标准

测试成功需要满足：

1. 在容器内部执行：

```bash
npx jest tests/unit/utils/validate.spec.js
```

2. 命令退出状态码为 `0`。
3. 测试输出中没有失败用例。
4. 测试命令执行结束后容器仍在运行。

### 9.4 修复验收标准

如果发生错误，Agent 的修复需要满足：

1. 能够收集错误日志。
2. 能够判断错误类型。
3. 能够说明为什么需要读取额外项目文件。
4. 能够说明修复原因。
5. 能够修改相关文件。
6. 能够重新执行部署和测试。
7. 最终结果可验证。
8. 不得通过删除测试、跳过测试或伪造结果来通过验收。

---

## 10. 异常情况说明

### 10.1 README 信息不足

如果 README 信息不足以精确生成 Dockerfile，Agent 应使用合理默认策略：

1. Node.js 镜像使用 `node:14-buster`。
2. 依赖安装使用 `npm install --legacy-peer-deps`。
3. 启动命令使用 `npm run dev`。
4. 设置 `HOST=0.0.0.0`。
5. 设置 `PORT=9528`。
6. 暴露 `9528` 端口。

如果后续构建失败，再进入诊断阶段读取项目文件并修复。

### 10.2 Docker 构建失败

可能原因：

1. Dockerfile 语法错误。
2. Node.js 版本不兼容。
3. npm install 失败。
4. 依赖锁文件冲突。
5. `node-sass` 编译失败。

处理方式：

1. 收集 build 日志。
2. 判断失败阶段。
3. 读取 `package.json` 或锁文件。
4. 修改 Dockerfile 或安装策略。
5. 重新构建。

### 10.3 容器运行失败

可能原因：

1. 端口被占用。
2. 容器名称冲突。
3. CMD 错误。
4. 服务启动后退出。

处理方式：

1. 删除旧容器。
2. 查看容器日志。
3. 检查启动命令。
4. 修改 Dockerfile。
5. 重新运行容器。

### 10.4 服务访问失败

可能原因：

1. 服务尚未启动完成。
2. 服务只监听 `localhost`。
3. 端口配置错误。
4. 容器已经退出。
5. Docker 端口映射错误。

处理方式：

1. 执行健康检查轮询。
2. 查看容器日志。
3. 读取 `vue.config.js`、`.env.development`。
4. 设置 `HOST=0.0.0.0` 和 `PORT=9528`。
5. 重新构建和运行容器。

### 10.5 测试失败

可能原因：

1. Jest 未安装。
2. 测试文件不存在。
3. 测试路径错误。
4. 导入路径错误。
5. 被测函数实现错误。
6. Babel/Jest 配置错误。

处理方式：

1. 收集 Jest 输出。
2. 读取测试文件和被测源码。
3. 定位失败函数。
4. 修复源码或配置。
5. 重新执行测试。

---

## 11. 简单级别与中等级别区别

简单级别要求：

```text
基于 README 生成 Dockerfile，完成部署和测试，失败时报告结果。
```

中等级别要求：

```text
基于 README 生成 Dockerfile，完成部署和测试，失败时自动诊断、读取必要文件、修复问题并重新验证。
```

| 能力 | 简单级别 | 中等级别 |
|---|---|---|
| README 输入 | 需要 | 需要 |
| 基于 README 生成 Dockerfile | 需要 | 需要 |
| 构建镜像 | 需要 | 需要 |
| 运行容器 | 需要 | 需要 |
| 健康检查 | 需要 | 需要 |
| 执行测试 | 需要 | 需要 |
| 收集错误日志 | 基础要求 | 强制要求 |
| 读取额外项目文件 | 通常不要求 | 诊断阶段允许且需要 |
| 错误分类 | 不强制 | 强制要求 |
| 自动修复 | 不要求 | 强制要求 |
| 多轮重试 | 不要求 | 需要 |
| 输出修复报告 | 不要求 | 强制要求 |

---

## 12. 最终交付物

中等级别任务最终需要交付：

1. 基于 README 生成的初始 Dockerfile。
2. 诊断修复后的 Dockerfile。
3. 名为 `my-vue` 的 Docker 镜像。
4. 名为 `my-vue-container` 的运行容器。
5. 可访问的前端页面：

```text
http://localhost:9528
```

6. 指定测试命令的执行结果。
7. 自动修复后的相关项目文件。
8. 自动修复记录。
9. 最终部署、测试和修复报告。

---

## 13. 推荐最终输出格式

### 13.1 成功示例

```text
Deployment & Repair Report

1. Initial input:
   README file only

2. Initial Dockerfile generation:
   Status: success
   Basis: README content
   Base image: node:14-buster
   Install strategy: npm install --legacy-peer-deps
   Host config: HOST=0.0.0.0
   Port config: PORT=9528

3. Docker build:
   Status: failed
   Error type: DependencyInstallError
   Error summary: npm install failed due to dependency conflict.

4. Diagnostic phase:
   Extra files read:
   - package.json
   - package-lock.json

5. Repair round 1:
   Modified file: Dockerfile
   Change: adjusted npm install strategy
   Reason: resolve old dependency conflict.

6. Rebuild:
   Status: success

7. Container:
   Status: running
   Name: my-vue-container
   Port mapping: 9528:9528

8. Health check:
   URL: http://localhost:9528
   Status: success

9. Unit test:
   Command: npx jest tests/unit/utils/validate.spec.js
   Exit code: 0
   Result: passed

10. Container status:
   Still running: yes

Final result:
The project was successfully deployed, repaired, and all required tests passed.
```

### 13.2 失败示例

```text
Deployment & Repair Report

1. Initial input:
   README file only

2. Initial Dockerfile generation:
   Status: success
   Basis: README content

3. Docker build:
   Status: success

4. Container:
   Status: running

5. Health check:
   Status: success

6. Unit test:
   Status: failed
   Exit code: 1
   Error type: SourceCodeLogicError

7. Diagnostic phase:
   Extra files read:
   - tests/unit/utils/validate.spec.js
   - src/utils/validate.js

8. Repair round 1:
   Modified file: src/utils/validate.js
   Reason: validURL failed unit tests.
   Retest result: failed

9. Repair round 2:
   Modified file: src/utils/validate.js
   Reason: validUsername failed unit tests.
   Retest result: failed

10. Repair round 3:
   Result: still failed

Final result:
The agent attempted 3 repair rounds but the test still failed.

Remaining issue:
The validation function behavior is still inconsistent with the expected unit tests.
```

---


## 14. 补强章节：实现约束、接口设计与验收清单

本章节用于进一步增强 PRD 的可落地性，避免文档只停留在概念层面。该 Agent 最终应以可运行程序的形式交付，因此需要明确命令行接口、输入输出契约、运行环境、验收清单和完成定义。

---

### 14.1 Agent 命令行接口设计

虽然任务强调 Agent 初始输入是 README 文件，但 Docker 构建仍然需要项目源码作为构建上下文。因此 Agent 的命令行接口需要同时区分：

1. **README 输入**：用于第一阶段 Dockerfile 生成。
2. **项目源码路径或工作空间**：用于第二阶段 Docker build、docker run、诊断与修复。

推荐命令行形式：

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

如果评测环境只传入 README 内容，而源码目录由系统预置，则可以使用：

```bash
python main.py \
  --readme-content "$(cat README.md)" \
  --repo-path /workspace/repo
```

如果评测环境允许 Agent 根据仓库地址拉取源码，则可以使用：

```bash
python main.py \
  --readme ./README.md \
  --repo-url https://github.com/PanJiaChen/vue-element-admin \
  --workspace ./workspace
```

需要注意：即使提供了 `repo-path` 或 `repo-url`，Agent 在**第一阶段 Dockerfile 生成**时也不能依赖 `package.json`、`vue.config.js`、源码文件等信息。`repo-path` 或 `repo-url` 只用于后续 Docker 构建和失败诊断阶段。

---

### 14.2 输入输出契约

#### 14.2.1 输入契约

Agent 至少应支持以下输入字段：

| 参数 | 是否必需 | 说明 |
|---|---|---|
| `readme` 或 `readme_content` | 必需 | README 文件路径或 README 文本内容，用于生成初始 Dockerfile |
| `repo_path` | 可选但推荐 | 项目源码目录，用作 Docker build context |
| `repo_url` | 可选 | 如果本地没有源码，可以根据仓库地址拉取源码 |
| `image_name` | 可选 | 默认 `my-vue` |
| `container_name` | 可选 | 默认 `my-vue-container` |
| `port` | 可选 | 默认 `9528` |
| `test_command` | 可选 | 默认 `npx jest tests/unit/utils/validate.spec.js` |
| `max_repair_rounds` | 可选 | 默认 `3` |

#### 14.2.2 输出契约

Agent 执行结束后至少输出：

1. `Dockerfile` 文件。
2. 控制台执行日志。
3. 最终报告文件，例如：

```text
reports/final_report.md
```

4. 如果发生修复，输出修复记录文件，例如：

```text
logs/repair.log
```

5. 如果失败，输出失败原因、错误类型和剩余问题。

---

### 14.3 运行环境要求

Agent 运行环境需要满足：

1. 已安装 Python 3.8+。
2. 已安装 Docker。
3. 当前用户具有 Docker 执行权限。
4. 能访问项目源码目录或能从 GitHub 拉取源码。
5. 能访问 Node.js/npm 依赖下载源。
6. 本地端口 `9528` 未被其他进程占用，或 Agent 能够检测并报告端口冲突。

Agent 在运行前应执行基础环境检查：

```bash
docker --version
git --version
python --version
```

如果 Docker 不可用，Agent 应直接报告环境错误，不应继续执行 Docker build。

---

### 14.4 最小可行版本与增强版本边界

#### 14.4.1 MVP 最小可行版本

MVP 版本至少需要实现：

1. 接收 README。
2. 基于 README 生成 Dockerfile。
3. 使用 Dockerfile 构建 `my-vue` 镜像。
4. 运行 `my-vue-container` 容器。
5. 暴露端口 `9528`。
6. 健康检查 `http://localhost:9528`。
7. 在容器内执行指定 Jest 测试。
8. 输出测试退出状态码和最终报告。

#### 14.4.2 Intermediate 增强版本

增强版本需要进一步实现：

1. Docker build 失败诊断。
2. 容器启动失败诊断。
3. 服务访问失败诊断。
4. Jest 测试失败诊断。
5. 读取必要项目文件。
6. 自动生成修复方案。
7. 自动修改文件。
8. 最多 3 轮修复重试。
9. 输出完整修复报告。

---

### 14.5 需求追踪矩阵

| 图片任务要求 | PRD 对应设计 | 是否覆盖 |
|---|---|---|
| Agent 接收 README 作为输入 | 第一阶段 README-only 输入设计 | 已覆盖 |
| Agent 输出 Dockerfile | Dockerfile 生成模块与输出需求 | 已覆盖 |
| 构建 Docker 镜像 `my-vue` | Docker 镜像输出与构建流程 | 已覆盖 |
| 运行容器并暴露外部端口 `9528` | Docker 容器输出、端口映射设计 | 已覆盖 |
| 容器内执行 `npx jest tests/unit/utils/validate.spec.js` | 测试执行输出与验收标准 | 已覆盖 |
| 项目可通过 `http://localhost:9528` 访问 | 健康检查与部署验收标准 | 已覆盖 |
| 出错时收集问题 | Error Collector 与日志收集需求 | 已覆盖 |
| 出错时指出错误 | Error Diagnoser 与错误分类需求 | 已覆盖 |
| 出错时进行修复 | Repair Planner、Patch Applier、自动修复迭代 | 已覆盖 |

---

### 14.6 最终验收检查清单

最终验收时，应逐项检查：

```text
[ ] Agent 是否能接收 README 文件或 README 文本
[ ] Agent 是否能仅基于 README 生成初始 Dockerfile
[ ] Dockerfile 是否写入项目源码根目录
[ ] Dockerfile 是否使用兼容 Node.js 镜像
[ ] Dockerfile 是否设置 HOST=0.0.0.0
[ ] Dockerfile 是否设置 PORT=9528
[ ] Dockerfile 是否暴露 9528 端口
[ ] 是否成功执行 docker build -t my-vue .
[ ] 是否成功运行 my-vue-container
[ ] 是否正确映射 9528:9528
[ ] 是否通过健康检查访问 http://localhost:9528
[ ] 是否在容器内部执行 npx jest tests/unit/utils/validate.spec.js
[ ] 是否通过退出状态码判断测试结果
[ ] 测试结束后容器是否仍在运行
[ ] 如果失败，是否收集了错误日志
[ ] 如果失败，是否进行了错误分类
[ ] 如果失败，是否读取了必要项目文件
[ ] 如果失败，是否进行了合理修复
[ ] 如果修复，是否重新构建、运行、测试
[ ] 是否输出最终报告
```

---

### 14.7 Definition of Done：完成定义

只有同时满足以下条件，才能认为项目任务完成：

1. Agent 程序可以运行。
2. Agent 能根据 README 生成 Dockerfile。
3. Docker 镜像 `my-vue` 可以成功构建。
4. Docker 容器可以成功运行并暴露端口 `9528`。
5. 页面可以通过 `http://localhost:9528` 访问。
6. 容器内测试命令可以被执行。
7. 测试结果以退出状态码为准。
8. 对于中等级别任务，失败时能进入诊断与修复闭环。
9. 修复行为不违反安全边界。
10. 最终报告能够清晰说明成功或失败原因。

---


## 15. 评测提交物清单

为了让本项目不仅停留在需求与架构设计层面，而是能够进一步作为可评测的 Agent 项目提交，最终交付时建议包含以下文件和目录。

### 15.1 必交文件

```text
repo-agent/
├── main.py
├── README.md
├── requirements.txt
├── config.py
├── modules/
├── templates/
├── scripts/
├── logs/
└── reports/
```

其中，各文件职责如下：

| 文件或目录 | 是否必需 | 作用 |
|---|---:|---|
| `main.py` | 必需 | Agent 主入口，负责串联 README 解析、Dockerfile 生成、构建、运行、测试、修复和报告流程 |
| `README.md` | 必需 | 说明 Agent 的使用方式、运行环境、命令参数和验收方式 |
| `requirements.txt` | 必需 | Python 依赖列表。如果仅使用标准库，也需要说明无需额外依赖 |
| `config.py` | 建议必需 | 统一管理镜像名、容器名、端口、测试命令、重试次数等配置 |
| `modules/` | 必需 | 存放 Agent 各功能模块，例如 README 解析、Docker 执行、健康检查、测试执行、错误诊断、修复规划等 |
| `templates/` | 建议必需 | 存放 Dockerfile 模板，例如 npm 版本模板和 yarn 版本模板 |
| `scripts/` | 建议必需 | 存放辅助脚本，例如端到端验收脚本 `run_check.sh` |
| `logs/` | 建议必需 | 保存构建日志、容器日志、测试日志和修复日志 |
| `reports/` | 建议必需 | 保存最终部署、测试和修复报告 |

---

### 15.2 Agent 主程序提交要求

`main.py` 至少需要支持以下能力：

1. 接收 README 文件路径作为输入。
2. 接收项目源码路径作为 Docker build context。
3. 基于 README-only 原则生成初始 Dockerfile。
4. 执行 `docker build -t my-vue .`。
5. 执行 `docker run -d -p 9528:9528 --name my-vue-container my-vue`。
6. 轮询检查 `http://localhost:9528` 是否可访问。
7. 在容器内执行：

```bash
npx jest tests/unit/utils/validate.spec.js
```

8. 根据退出状态码判断测试是否通过。
9. 如果失败，进入诊断和修复流程。
10. 输出最终报告。

推荐命令行接口如下：

```bash
python main.py \
  --readme ./vue-element-admin/README.md \
  --repo-path ./vue-element-admin \
  --image-name my-vue \
  --container-name my-vue-container \
  --port 9528 \
  --max-repair-rounds 3
```

也可以提供更简单的默认运行方式：

```bash
python main.py --readme README.md --repo-path .
```

---

### 15.3 模块代码提交要求

`modules/` 目录建议至少包含以下模块：

```text
modules/
├── readme_analyzer.py
├── dockerfile_generator.py
├── docker_executor.py
├── container_runner.py
├── health_checker.py
├── test_runner.py
├── error_collector.py
├── error_diagnoser.py
├── diagnostic_reader.py
├── repair_planner.py
├── patch_applier.py
├── retry_controller.py
└── reporter.py
```

每个模块的职责应与架构设计保持一致。

| 模块 | 核心职责 |
|---|---|
| `readme_analyzer.py` | 解析 README，推断项目类型、包管理器、启动命令和端口 |
| `dockerfile_generator.py` | 基于 README 分析结果生成初始 Dockerfile |
| `docker_executor.py` | 执行 Docker 镜像构建并收集日志 |
| `container_runner.py` | 启动、停止、检查 Docker 容器 |
| `health_checker.py` | 轮询检查 `http://localhost:9528` 是否可访问 |
| `test_runner.py` | 在容器内执行 Jest 测试并记录退出状态码 |
| `error_collector.py` | 收集 build、run、health check、test 阶段错误 |
| `error_diagnoser.py` | 对错误进行分类，例如依赖错误、配置错误、源码逻辑错误 |
| `diagnostic_reader.py` | 在诊断阶段读取必要项目文件 |
| `repair_planner.py` | 根据错误类型制定修复方案 |
| `patch_applier.py` | 修改 Dockerfile、配置文件或源码文件 |
| `retry_controller.py` | 控制最多 3 轮修复重试 |
| `reporter.py` | 输出最终部署、测试和修复报告 |

---

### 15.4 Dockerfile 提交要求

Agent 运行后，目标项目根目录中应生成 Dockerfile。

推荐初始 Dockerfile：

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

Dockerfile 必须满足：

1. 能够用于构建 `my-vue` 镜像。
2. 服务能够监听 `0.0.0.0`。
3. 服务端口为 `9528`。
4. 容器启动后主进程持续运行。
5. 不能通过跳过依赖安装、跳过服务启动或伪造输出来绕过验收。

---

### 15.5 验收脚本提交要求

建议提交一个端到端验收脚本，例如：

```text
scripts/run_check.sh
```

脚本内容应至少覆盖：

```bash
#!/usr/bin/env bash
set -e

python main.py --readme ./vue-element-admin/README.md --repo-path ./vue-element-admin

docker image inspect my-vue >/dev/null

docker ps --filter "name=my-vue-container" --filter "status=running"

curl -I http://localhost:9528

docker exec my-vue-container npx jest tests/unit/utils/validate.spec.js
```

该脚本用于验证 Agent 是否真正完成任务要求。

---

### 15.6 最终报告提交要求

Agent 每次运行后，应在 `reports/` 目录下生成最终报告：

```text
reports/final_report.md
```

最终报告至少包含：

1. 初始输入是否为 README。
2. 初始 Dockerfile 是否基于 README-only 原则生成。
3. Docker 镜像 `my-vue` 是否构建成功。
4. Docker 容器 `my-vue-container` 是否运行成功。
5. `http://localhost:9528` 是否可访问。
6. Jest 测试命令是否执行。
7. Jest 测试退出状态码。
8. 测试是否通过。
9. 是否触发自动修复。
10. 修复了几轮。
11. 修改了哪些文件。
12. 每次修改的原因。
13. 最终结果是成功还是失败。

---

### 15.7 最终验收检查清单

最终提交前，应逐项确认：

```text
[ ] Agent 可以接收 README 文件作为初始输入
[ ] Agent 第一阶段只基于 README 生成 Dockerfile
[ ] Agent 能生成 Dockerfile
[ ] Agent 能构建名为 my-vue 的 Docker 镜像
[ ] Agent 能启动名为 my-vue-container 的容器
[ ] 容器端口映射为 9528:9528
[ ] 项目可以通过 http://localhost:9528 访问
[ ] Agent 能在容器内执行 npx jest tests/unit/utils/validate.spec.js
[ ] Agent 使用退出状态码判断测试是否通过
[ ] 测试结束后容器仍保持运行
[ ] 部署或测试失败时 Agent 能收集日志
[ ] Agent 能指出错误类型
[ ] Agent 能在诊断阶段读取必要项目文件
[ ] Agent 能进行自动修复并重新测试
[ ] Agent 不删除、不跳过、不弱化测试
[ ] Agent 输出最终报告 reports/final_report.md
```

---

### 15.8 Definition of Done

本项目只有在同时满足以下条件时，才可以认为真正完成：

1. Agent 代码已经实现，而不仅是文档设计。
2. Agent 能以 README 文件作为初始输入生成 Dockerfile。
3. Agent 能在真实 Docker 环境中构建 `my-vue` 镜像。
4. Agent 能运行容器并暴露 `9528` 端口。
5. 用户可以访问 `http://localhost:9528`。
6. Agent 能在容器内执行指定 Jest 测试命令。
7. 测试通过时，`docker exec` 退出状态码为 `0`。
8. 出错时，Agent 能进入诊断、修复和重试闭环。
9. Agent 输出清晰的最终报告。
10. 整个流程可以通过验收脚本复现。

---

## 16. 总结

本中等级别任务要求 Agent 具备完整的自动化部署、诊断、修复和重新验证能力。

与普通自动部署任务相比，本 PRD 明确区分了两个阶段：

1. **第一阶段：README-only Dockerfile 生成**
   - Agent 只接收 README 文件。
   - Agent 必须基于 README 生成初始 Dockerfile。

2. **第二阶段：部署、诊断与自动修复**
   - Agent 使用 Dockerfile 构建镜像、运行容器、执行测试。
   - 如果失败，Agent 可以读取项目配置文件和源码文件。
   - Agent 可以修改 Dockerfile、配置文件或源码文件。
   - Agent 需要重新部署和测试。

最终成功标准包括：

1. 初始 Dockerfile 是基于 README 生成的。
2. Docker 镜像 `my-vue` 构建成功。
3. Docker 容器 `my-vue-container` 启动成功。
4. 项目可以通过以下地址访问：

```text
http://localhost:9528
```

5. 容器内部执行以下命令测试通过：

```bash
npx jest tests/unit/utils/validate.spec.js
```

6. 测试命令退出状态码为：

```text
0
```

7. 如果发生错误，Agent 能够给出清晰的诊断、修复过程和最终结果。
