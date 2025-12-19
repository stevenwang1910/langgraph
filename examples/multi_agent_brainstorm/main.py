#!/usr/bin/env python3
"""
基于 LangGraph 的多 Agent 头脑风暴系统
系统输入一个主题，自动生成互补且冲突的角色，展开多轮结构化讨论，最终由决策 Agent 输出结论
"""

import argparse
import logging
import json
from typing import List, Dict, Any
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver
from langchain_community.llms import Ollama
from langchain_core.prompts import PromptTemplate

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# 初始化本地模型
llm = Ollama(model="qwen3:0.6b", temperature=0.7)





# 1. 角色生成模块
role_generation_prompt = PromptTemplate(
    input_variables=["topic", "num_roles"],
    template="""
你是一个角色生成专家。请为主题 "{topic}" 生成 {num_roles} 个高度相关、立场互补且存在冲突的角色。

每个角色需要包括：
- 角色名称
- 核心关注点
- 评估标准（至少3条）
- 典型立场

请确保角色之间有明显的观点冲突和互补性，例如技术 vs 商业 vs 成本 vs 风险 vs 用户视角等。

请以 JSON 格式返回，结构如下：
{{
  "roles": [
    {{
      "name": "角色名称",
      "focus": "核心关注点",
      "evaluation_criteria": ["标准1", "标准2", "标准3"],
      "stance": "典型立场"
    }}
  ]
}}
"""
)

def generate_roles(state: Dict[str, Any]) -> Dict[str, Any]:
    """生成互补且冲突的角色"""
    logger.info(f"开始为主题 '{state['topic']}' 生成 {state['num_roles']} 个角色...")
    
    prompt = role_generation_prompt.format(topic=state['topic'], num_roles=state['num_roles'])
    response = llm.invoke(prompt)
    
    try:
        result = json.loads(response)
        roles = result["roles"]
        logger.info(f"成功生成 {len(roles)} 个角色")
        for role in roles:
            logger.info(f"  - {role['name']}: {role['focus']}")
        return {"roles": roles}
    except Exception as e:
        logger.error(f"角色生成失败: {e}")
        raise


# 2. Mock 数据生成模块
mock_data_prompt = PromptTemplate(
    input_variables=["topic"],
    template="""
请为主题 "{topic}" 生成相关的 mock 数据，包括但不限于：
- 市场规模和增长数据
- 成本结构（开发、运营、维护）
- 潜在风险和影响
- 用户需求和反馈
- 技术可行性指标
- 商业收益预测

请以 JSON 格式返回，确保数据具体、可量化，便于后续讨论使用。
"""
)

def generate_mock_data(state: Dict[str, Any]) -> Dict[str, Any]:
    """生成与主题相关的 mock 数据"""
    logger.info(f"为主题 '{state['topic']}' 生成 mock 数据...")
    
    prompt = mock_data_prompt.format(topic=state['topic'])
    response = llm.invoke(prompt)
    
    try:
        mock_data = json.loads(response)
        logger.info("成功生成 mock 数据")
        return {"mock_data": mock_data}
    except Exception as e:
        logger.error(f"Mock 数据生成失败: {e}")
        raise
    
    return state


# 3. 讨论模块
def get_discussion_prompt():
    return PromptTemplate(
        input_variables=["topic", "role_name", "role_focus", "role_criteria", "role_stance", "discussion_history", "mock_data"],
        template="""
现在你扮演角色：{role_name}
你的核心关注点是：{role_focus}
你的评估标准是：{role_criteria}
你的典型立场是：{role_stance}

当前讨论主题：{topic}

已有的讨论历史：
{discussion_history}

可用的 mock 数据：
{mock_data}

请基于你的角色立场，针对当前主题发表观点。你的发言应该：
1. 明确表达你的观点
2. 引用可用的 mock 数据支持你的论点
3. 考虑之前的讨论内容
4. 提出具体的建议或方案
5. 保持结构化和逻辑性

请用简洁明了的语言表达，不要超过 300 字。
"""
)

discussion_prompt = get_discussion_prompt()

def conduct_discussion(state: Dict[str, Any]) -> Dict[str, Any]:
    """各 Agent 围绕主题展开多轮讨论"""
    max_rounds = state['max_rounds']
    logger.info(f"开始 {max_rounds} 轮讨论...")
    logger.info(f"开始 {max_rounds} 轮讨论...")
    
    discussion_history = state['discussion_history'].copy()
    current_round = 0
    
    for round_num in range(max_rounds):
        logger.info(f"\n第 {round_num + 1} 轮讨论开始")
        current_round = round_num + 1
        
        for role in state['roles']:
            logger.info(f"  {role['name']} 发言中...")
            
            # 准备讨论历史
            history_str = "\n".join([f"{msg['role']}: {msg['content']}" for msg in discussion_history])
            
            prompt = discussion_prompt.format(
                topic=state['topic'],
                role_name=role['name'],
                role_focus=role['focus'],
                role_criteria=', '.join(role['evaluation_criteria']),
                role_stance=role['stance'],
                discussion_history=history_str,
                mock_data=json.dumps(state['mock_data'], indent=2)
            )
            
            response = llm.invoke(prompt)
            
            # 记录讨论内容
            discussion_item = {
                "round": round_num + 1,
                "role": role['name'],
                "content": response
            }
            discussion_history.append(discussion_item)
            
            logger.info(f"  {role['name']} 发言完成")
    
    logger.info(f"\n{max_rounds} 轮讨论结束")
    return {"discussion_history": discussion_history, "current_round": current_round}


# 4. 候选方案生成模块
solutions_prompt = PromptTemplate(
    input_variables=["topic", "discussion_history"],
    template="""
基于以下讨论历史，为主题 "{topic}" 提取和总结所有提出的候选方案：

讨论历史：
{discussion_history}

请列出所有候选方案，每个方案用简洁的语言描述，确保全面且不重复。
请以 JSON 格式返回，结构如下：
{{
  "solutions": ["方案1", "方案2", "方案3"]
}}
"""
)

def generate_candidate_solutions(state: Dict[str, Any]) -> Dict[str, Any]:
    """从讨论历史中提取候选方案"""
    logger.info("从讨论中提取候选方案...")
    
    history_str = "\n".join([f"{msg['role']}: {msg['content']}" for msg in state['discussion_history']])
    prompt = solutions_prompt.format(topic=state['topic'], discussion_history=history_str)
    response = llm.invoke(prompt)
    
    try:
        result = json.loads(response)
        candidate_solutions = result["solutions"]
        logger.info(f"成功提取 {len(candidate_solutions)} 个候选方案")
        for sol in candidate_solutions:
            logger.info(f"  - {sol}")
        return {"candidate_solutions": candidate_solutions}
    except Exception as e:
        logger.error(f"候选方案提取失败: {e}")
        raise


# 5. 决策模块
decision_prompt = PromptTemplate(
    input_variables=["topic", "candidate_solutions", "roles", "mock_data", "discussion_history"],
    template="""
你是一个决策专家，现在需要对主题 "{topic}" 的候选方案进行评估和决策。

请使用以下决策方法论：
1. 加权评分：基于各角色的评估标准对每个方案打分
2. 风险收益分析：评估每个方案的潜在收益和风险
3. 约束条件过滤：考虑成本、技术可行性等约束

候选方案：
{candidate_solutions}

参与角色：
{roles}

可用数据：
{mock_data}

讨论历史：
{discussion_history}

请输出最终决策结果，包括：
- 推荐方案
- 放弃的方案及原因
- 可执行的下一步行动建议

请以 JSON 格式返回，结构如下：
{{
  "recommended_solution": "推荐的方案",
  "rejected_solutions": [
    {{"solution": "被放弃的方案", "reason": "放弃原因"}}
  ],
  "next_steps": ["行动1", "行动2", "行动3"]
}}
"""
)

def make_decision(state: Dict[str, Any]) -> Dict[str, Any]:
    """决策 Agent 基于明确方法论做出决策"""
    logger.info("开始决策过程...")
    
    prompt = decision_prompt.format(
        topic=state['topic'],
        candidate_solutions=json.dumps(state['candidate_solutions'], indent=2),
        roles=json.dumps(state['roles'], indent=2),
        mock_data=json.dumps(state['mock_data'], indent=2),
        discussion_history="\n".join([f"{msg['role']}: {msg['content']}" for msg in state['discussion_history']])
    )
    
    response = llm.invoke(prompt)
    
    try:
        decision_result = json.loads(response)
        logger.info("决策完成")
        return {"decision_result": decision_result}
    except Exception as e:
        logger.error(f"决策失败: {e}")
        raise


# 6. 结果输出模块
def output_result(state: Dict[str, Any]) -> None:
    """输出最终结果"""
    logger.info("\n" + "="*50)
    logger.info("头脑风暴结果")
    logger.info("="*50)
    
    print(f"\n主题: {state['topic']}")
    print(f"\n参与角色: {len(state['roles'])} 个")
    for role in state['roles']:
        print(f"  - {role['name']}: {role['focus']}")
    
    print(f"\n讨论轮次: {state['current_round']} 轮")
    print(f"\n候选方案: {len(state['candidate_solutions'])} 个")
    for sol in state['candidate_solutions']:
        print(f"  - {sol}")
    
    print(f"\n决策结果:")
    print(f"  推荐方案: {state['decision_result']['recommended_solution']}")
    print(f"  放弃方案:")
    for rej in state['decision_result']['rejected_solutions']:
        print(f"    - {rej['solution']}: {rej['reason']}")
    print(f"  下一步行动:")
    for step in state['decision_result']['next_steps']:
        print(f"    - {step}")


# 构建工作流
def build_workflow():
    """构建 LangGraph 工作流"""
    workflow = StateGraph(dict)
    
    # 添加节点
    workflow.add_node("generate_roles", generate_roles)
    workflow.add_node("generate_mock_data", generate_mock_data)
    workflow.add_node("conduct_discussion", conduct_discussion)
    workflow.add_node("generate_candidate_solutions", generate_candidate_solutions)
    workflow.add_node("make_decision", make_decision)
    
    # 定义边
    workflow.set_entry_point("generate_roles")
    workflow.add_edge("generate_roles", "generate_mock_data")
    workflow.add_edge("generate_mock_data", "conduct_discussion")
    workflow.add_edge("conduct_discussion", "generate_candidate_solutions")
    workflow.add_edge("generate_candidate_solutions", "make_decision")
    workflow.add_edge("make_decision", END)
    
    return workflow


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="基于 LangGraph 的多 Agent 头脑风暴系统")
    parser.add_argument("--topic", required=True, help="讨论主题")
    parser.add_argument("--num_roles", type=int, default=3, help="参与讨论的角色数量")
    parser.add_argument("--rounds", type=int, default=10, help="讨论轮次")
    args = parser.parse_args()
    
    logger.info("="*50)
    logger.info("多 Agent 头脑风暴系统启动")
    logger.info("="*50)
    logger.info(f"主题: {args.topic}")
    logger.info(f"角色数量: {args.num_roles}")
    logger.info(f"讨论轮次: {args.rounds}")
    
    # 初始化工作流
    workflow = build_workflow()
    app = workflow.compile()  # 移除检查点，避免配置键错误
    
    # 初始化状态 - 使用字典格式
    initial_state = {
        "topic": args.topic,
        "num_roles": args.num_roles,
        "max_rounds": args.rounds,
        "roles": [],
        "mock_data": [],
        "discussion_history": [],
        "candidate_solutions": [],
        "decision_result": None,
        "current_round": 0
    }
    
    # 运行工作流
    final_state = None
    for state in app.stream(initial_state, config={"recursion_limit": 20}):
        for node, value in state.items():
            logger.info(f"完成节点: {node}")
            final_state = value
    
    # 输出结果
    if final_state:
        output_result(final_state)
    
    logger.info("\n工作流完成")


if __name__ == "__main__":
    main()
