# 多 Agent 头脑风暴系统 (Multi-Agent Brainstorming System)

基于 LangGraph 构建的多 Agent 头脑风暴系统，用于围绕给定主题进行结构化讨论和决策。

## 功能特性

- 🤖 **自动角色生成**: 为给定主题自动生成 3 个（可配置）互补且冲突的角色
- 📊 **Mock 数据支持**: 生成与主题相关的市场规模、成本、风险等数据
- 💬 **多轮结构化讨论**: 各角色围绕主题进行 10 轮（可配置）讨论
- 🎯 **明确决策方法论**: 使用加权评分、风险收益分析等进行决策
- 📝 **完整日志记录**: 所有步骤和讨论内容都有详细日志
- 🔧 **参数化配置**: 主题、角色数量、讨论轮次均可通过命令行参数调整
- 🚀 **本地模型支持**: 使用 Ollama 本地模型运行，保护数据隐私

## 安装要求

1. **安装 Ollama**: 从 [Ollama 官网](https://ollama.com/) 下载并安装
2. **拉取 qwen3:0.6b 模型**: 
   ```bash
   ollama pull qwen3:0.6b
   ```
3. **安装 Python 依赖**:
   ```bash
   pip install langgraph langchain-community
   ```

## 使用方法

### 基本用法

```bash
cd examples/multi_agent_brainstorm
python main.py --topic "开发一个新的 AI 编程助手"
```

### 自定义参数

```bash
# 自定义角色数量和讨论轮次
python main.py --topic "开发一个新的 AI 编程助手" --num_roles 4 --num_rounds 8
```

## 系统架构

### 主要组件

1. **角色生成器 (Role Generator)**: 为主题生成互补且冲突的角色
2. **Mock 数据生成器 (Mock Data Generator)**: 生成市场规模、成本、风险等数据
3. **讨论引擎 (Discussion Engine)**: 各角色围绕主题进行多轮讨论
4. **候选方案收集器 (Candidate Solutions Collector)**: 整理讨论中提出的方案
5. **决策 Agent (Decision Agent)**: 使用明确方法论评估方案

### 工作流程

```mermaid
graph TD
    A[输入主题] --> B[生成角色]
    B --> C[生成 Mock 数据]
    C --> D[初始化讨论]
    D --> E[第 1 轮讨论]
    E --> F[第 2 轮讨论]
    F --> ...
    ... --> G[第 N 轮讨论]
    G --> H[收集候选方案]
    H --> I[决策阶段]
    I --> J[输出结果]
```

## 输出示例

系统运行完成后，会输出：
- 推荐方案
- 放弃的方案及理由
- 下一步行动建议

所有讨论过程和决策细节都会记录在 `brainstorm.log` 文件中。

## 扩展建议

- 添加更多决策方法论
- 支持自定义角色模板
- 集成真实数据来源
- 添加可视化界面
- 支持多语言讨论

## 注意事项

- 确保 Ollama 服务正在运行
- 首次运行可能需要较长时间下载模型
- 建议根据硬件配置调整模型参数
- 讨论内容和决策结果受模型能力限制
