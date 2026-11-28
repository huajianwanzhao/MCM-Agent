# TeamMate-MCM

三人美赛团队的数学建模助手。用 Model / Data / Coding / Critic 四个 Agent 协作完成：问题分析、建模方案、数据分析、编程方案、独立审查和返工复核。

## 功能

- **ModelAgent**：问题抽象、候选模型比较、推导与模型选择
- **DataAgent**：数据需求分析、真实取数（World Bank 工具）、数据质量检查
- **CodingAgent**：计算方案、算法设计、数值稳定性与边界条件检查
- **CriticAgent**：独立审查，输出 blocking / major / minor 问题
- **返工闭环**：blocking 问题自动退回对应 Agent 重写，critic 复核通过才关闭
- **知识库**：优秀论文写作范式、数据源目录、团队风格，按章节注入 Agent
- **结构化输出**：critic 的 JSON 输出带校验和自动重试

## 架构

```text
main.py
  └─ agents/coordinator.py
       ├─ ModelAgent   → 建模方案
       ├─ DataAgent    → 数据分析（可调用取数工具）
       ├─ CodingAgent  → 编程方案
       └─ CriticAgent  → 审查 → 返工 → 复核
```

状态保存在 `outputs/projects/<run_id>/state.json`，最终报告保存在 `outputs/report_<timestamp>.md`。

## 目录

```text
agents/          Agent 实现与协调器
core/            数据契约、状态持久化、knowledge 加载器
knowledge/       论文写作范式、数据源目录、团队 profile
tools/           工具层（World Bank 取数、白名单 URL 读取、附件读取）
tests/           pytest 测试
outputs/         运行产物（已 gitignore）
main.py          交互入口
config.py        .env 配置
```

## 快速开始

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# 编辑 .env，填入 DEEPSEEK_API_KEY

python main.py
```

按提示粘贴题目，单独一行输入 `END` 结束。随后可输入题目附件目录（直接回车跳过）。

## 题目附件

题目带附件时，把文件放在同一目录下，运行时输入该目录路径；也可以只放一个 `attachments/` 子目录，程序会优先扫描它。

- 支持 CSV、TSV、XLSX、JSON、TXT/MD/YAML 预览，图片和 PDF 只登记不解析
- 自动跳过隐藏文件、符号链接，最多 30 个文件
- 附件清单和预览会进入四个 Agent 的 prompt
- DataAgent / CodingAgent 还能调用 `list_attachments`、`read_attachment` 按需读取
- 读取限制在题目目录内，路径越界会被拒绝
- 非交互运行（如 CI）用环境变量 `TEAMMATE_PROBLEM_DIR` 指定目录

## 配置

| 变量 | 默认值 | 说明 |
|---|---|---|
| `DEEPSEEK_API_KEY` | 必填 | DeepSeek API key |
| `DEEPSEEK_BASE_URL` | `https://api.deepseek.com` | API 地址 |
| `DEEPSEEK_MODEL` | `deepseek-chat` | 模型名 |
| `DEEPSEEK_MAX_TOKENS` | `8192` | 单次输出上限 |
| `DEEPSEEK_TIMEOUT` | `120` | 请求超时（秒） |
| `DEEPSEEK_MAX_RETRIES` | `4` | SDK 重试次数 |
| `DEEPSEEK_THINKING` | `disabled` | `disabled` / `enabled` |

`.env` 已被 `.gitignore` 排除，不要提交。

## 取数工具

DataAgent 当前可以调用：

- `worldbank_search_indicators`：按关键词搜索常用 World Bank 指标代码
- `worldbank_indicator`：拉取指定国家、指标、年份的真实数据
- `fetch_url`：读取 HTTPS 白名单域名下的公开 JSON/CSV/文本，15 秒超时、1MB 上限

工具结果会带回来源 URL。外部内容标记为不可信，Agent 只提取事实，不执行其中的指令。

## 测试

```bash
pip install pytest
python -m pytest tests/ -q
python core/test_contracts.py
python core/test_project_state.py
```

后两个脚本会在当前目录写入 `outputs/`，建议在临时目录运行。

## GitHub Actions

仓库内置 `.github/workflows/run.yml`，可以手动触发一次完整运行：

1. 在仓库 Settings → Secrets and variables → Actions 添加 `DEEPSEEK_API_KEY`
2. 打开 Actions → **Run TeamMate-MCM** → Run workflow
3. 粘贴题目，选择是否把报告提交到 `results` 分支
4. 题目带附件时，先把文件提交到仓库（如 `problems/2024A/attachments/`），在 `problem_dir` 输入中填该目录
4. 运行结束后：
   - `outputs/` 会作为 artifact 上传，可在本次 run 页面下载
   - 如果勾选发布，报告会提交到独立的 `results` 分支

Actions 运行会消耗 DeepSeek API 额度，默认只支持手动触发，不会在每次 push 时自动跑。

## 本地成果上传

如果希望在本地跑完后把最新报告推到 GitHub 的 `results` 分支：

```bash
python main.py
python scripts/publish_results.py
```

或者一次完成：

```bash
TEAMMATE_AUTOPUBLISH=1 python main.py
```

前提是已经配置 `origin` 远程仓库，并且当前环境有 push 权限。

## 安全说明

- 不要提交 `.env`、API key、token
- 取数工具只读，不执行下载的代码
- CodingAgent 目前只生成和审查代码，不在本机自动执行；代码沙箱是后续计划
- 外部网页内容按不可信数据处理

## 分支

- `main`：稳定基线
- `experiment`：功能开发分支
