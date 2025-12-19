#!/usr/bin/env python3
"""
基于 LangGraph 的多 Agent 头脑风暴系统
Multi-Agent Brainstorming System using LangGraph
"""

import argparse
import logging
import json
from typing import List, Dict, Any
from langchain_community.llms import Ollama
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages

# 设置日志
# 配置日志 - 同时输出到控制台和文件
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('brainstorm.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# 定义状态结构
class BrainstormState:
    """头脑风暴系统状态"""
    def __init__(self):
        self.topic: str = ""
        self.roles: List[Dict[str, Any]] = []
        self.discussion_history: List[Dict[str, Any]] = []
        self.mock_data: Dict[str, Any] = {}
        self.candidate_solutions: List[str] = []
        self.final_decision: Dict[str, Any] = {}

# 使用 Pydantic 兼容的状态定义
from typing import TypedDict

class GraphState(TypedDict):
    """图状态定义"""
    topic: str
    num_roles: int
    num_rounds: int
    roles: List[Dict[str, Any]]
    discussion_history: List[Dict[str, Any]]
    mock_data: Dict[str, Any]
    candidate_solutions: List[str]
    final_decision: Dict[str, Any]

# 初始化 Ollama 模型
llm = Ollama(model="qwen3:0.6b", temperature=0.7)

def clean_json_response(text: str) -> str:
    """清理模型返回的文本，移除 Markdown 标记和多余字符，只保留纯 JSON 内容"""
    # 移除 ```json 和 ``` 标记
    text = text.replace('```json', '').replace('```', '').strip()
    # 移除可能的注释和其他非 JSON 内容
    # 尝试找到 JSON 开始和结束的位置
    return text


def generate_roles(state: GraphState) -> GraphState:
    """生成互补且冲突的角色"""
    logger.info(f"开始为主题 '{state['topic']}' 生成 {state['num_roles']} 个角色...")
    
    prompt = f"""
你是一个角色生成专家。请为主题 '{state['topic']}' 生成 {state['num_roles']} 个高度相关、立场互补且存在冲突的角色。

每个角色应包括：
1. name: 角色名称
2. perspective: 角色视角/立场
3. concerns: 该角色最关心的 3-5 个核心问题
4. evaluation_criteria: 该角色评估方案的 3-5 个关键标准

请确保角色之间存在天然的冲突和互补性，例如技术 vs 商业 vs 成本 vs 风险 vs 用户体验等。

请严格以纯 JSON 数组格式返回，不要包含任何其他文本、解释或标记。
"""
    
    try:
        response = llm.invoke(prompt)
        logger.info(f"角色生成原始响应: {response.strip()}")
        # 清理响应文本
        cleaned_response = clean_json_response(response.strip())
        logger.info(f"清理后的响应: {cleaned_response}")
        # 尝试解析 JSON
        roles = json.loads(cleaned_response)
        logger.info(f"成功生成 {len(roles)} 个角色: {[r['name'] for r in roles]}")
        return {**state, "roles": roles}
    except Exception as e:
        logger.error(f"生成角色失败: {e}")
        logger.error(f"原始响应: {response}")
        # 提供默认角色作为 fallback
        default_roles = [
            {
                "name": "技术专家",
                "perspective": "技术可行性和架构",
                "concerns": ["技术复杂度", "可维护性", "扩展性", "技术风险"],
                "evaluation_criteria": ["技术可行性", "系统性能", "代码质量", "技术债务"]
            },
            {
                "name": "商业经理",
                "perspective": "商业价值和市场需求",
                "concerns": ["市场规模", "盈利能力", "竞争优势", "投资回报"],
                "evaluation_criteria": ["市场潜力", "营收预期", "竞争格局", "ROI"]
            },
            {
                "name": "用户体验设计师",
                "perspective": "用户需求和体验",
                "concerns": ["用户需求", "易用性", "用户满意度", "用户留存"],
                "evaluation_criteria": ["用户友好性", "需求匹配度", "用户反馈", "使用频率"]
            }
        ][:state['num_roles']]
        logger.info(f"使用默认角色: {[r['name'] for r in default_roles]}")
        return {**state, "roles": default_roles}

def generate_mock_data(state: GraphState) -> GraphState:
    """生成与主题相关的 mock 数据"""
    logger.info("开始生成 mock 数据...")
    
    prompt = f"""
请为主题 '{state['topic']}' 生成相关的 mock 数据，包括但不限于：
- 市场规模和增长数据
- 成本估算（开发、运营、维护）
- 风险评估（技术风险、市场风险、合规风险）
- 用户需求和反馈
- 竞争格局
- 时间线和资源需求

请确保数据具体、可量化，适合在头脑风暴讨论中引用。

请严格以纯 JSON 格式返回，不要包含任何其他文本、解释或标记。
"""
    
    try:
        response = llm.invoke(prompt)
        logger.info(f"Mock 数据原始响应: {response.strip()}")
        # 清理响应文本
        cleaned_response = clean_json_response(response.strip())
        logger.info(f"清理后的响应: {cleaned_response}")
        mock_data = json.loads(cleaned_response)
        logger.info("成功生成 mock 数据")
        return {**state, "mock_data": mock_data}
    except Exception as e:
        logger.error(f"生成 mock 数据失败: {e}")
        logger.error(f"原始响应: {response}")
        # 提供默认 mock 数据作为 fallback
        default_mock_data = {
            "市场规模": {
                "当前规模": "50亿美元",
                "年增长率": "25%",
                "目标用户数": "1000万"
            },
            "成本估算": {
                "开发成本": "200万美元",
                "运营成本": "每年50万美元",
                "维护成本": "每年30万美元"
            },
            "风险评估": {
                "技术风险": "中等",
                "市场风险": "高",
                "合规风险": "低"
            },
            "竞争格局": {
                "主要竞争对手": 3,
                "市场份额": "当前产品占5%",
                "差异化优势": "AI 驱动的个性化"
            },
            "用户数据": {
                "用户满意度": "4.2/5",
                "需求优先级": ["功能完整性", "性能", "价格"]
            }
        }
        logger.info("使用默认 mock 数据")
        return {**state, "mock_data": default_mock_data}

def initialize_discussion(state: GraphState) -> GraphState:
    """初始化讨论"""
    logger.info("开始初始化讨论...")
    return {**state, "discussion_history": [], "candidate_solutions": []}

def conduct_discussion_round(state: GraphState, round_num: int) -> GraphState:
    """进行一轮讨论"""
    logger.info(f"开始第 {round_num} 轮讨论...")
    
    # 构建讨论历史上下文
    history_text = "\n".join([f"[{msg['role']}]: {msg['content']}" for msg in state['discussion_history']])
    
    # 为每个角色生成发言
    for role in state['roles']:
        prompt = f"""
你现在扮演 {role['name']}，立场是 {role['perspective']}。
你的核心关注点是：{', '.join(role['concerns'])}
你的评估标准是：{', '.join(role['evaluation_criteria'])}

当前讨论主题：{state['topic']}
可用的 mock 数据：{json.dumps(state['mock_data'], indent=2)}

讨论历史：
{history_text}

请基于你的立场、关注点和可用数据，对当前讨论进行发言。你的发言应该具体、有针对性，引用 mock 数据支持你的观点。
"""
        
        try:
            response = llm.invoke(prompt)
            message = {
                "round": round_num,
                "role": role['name'],
                "content": response.strip()
            }
            state['discussion_history'].append(message)
            logger.info(f"{role['name']} 在第 {round_num} 轮发言完成")
        except Exception as e:
            logger.error(f"{role['name']} 发言失败: {e}")
            raise
    
    return state

def collect_candidate_solutions(state: GraphState) -> GraphState:
    """收集候选方案"""
    logger.info("开始收集候选方案...")
    
    prompt = f"""
基于以下讨论历史和 mock 数据，整理出所有被提出的候选方案：

讨论历史：
{json.dumps(state['discussion_history'], indent=2)}

mock 数据：
{json.dumps(state['mock_data'], indent=2)}

请列出所有候选方案，每个方案用简洁的语言描述。

请严格以纯 JSON 数组格式返回，不要包含任何其他文本、解释或标记。
"""
    
    try:
        response = llm.invoke(prompt)
        logger.info(f"候选方案原始响应: {response.strip()}")
        # 清理响应文本
        cleaned_response = clean_json_response(response.strip())
        logger.info(f"清理后的响应: {cleaned_response}")
        solutions = json.loads(cleaned_response)
        logger.info(f"成功收集到 {len(solutions)} 个候选方案")
        return {**state, "candidate_solutions": solutions}
    except Exception as e:
        logger.error(f"收集候选方案失败: {e}")
        logger.error(f"原始响应: {response}")
        # 提供默认候选方案作为 fallback
        default_solutions = [
            "全面开发功能完整的产品，覆盖所有用户需求",
            "先推出 MVP 版本，快速验证市场需求",
            "专注于核心功能，打造差异化竞争优势"
        ]
        logger.info(f"使用默认候选方案: {default_solutions}")
        return {**state, "candidate_solutions": default_solutions}

def make_decision(state: GraphState) -> GraphState:
    """决策阶段 - 使用加权评分和风险收益分析"""
    logger.info("开始决策阶段...")
    
    prompt = f"""
你是一个决策专家。请使用以下决策方法论对候选方案进行评估：
1. 加权评分：基于各角色的评估标准
2. 风险收益分析：分析每个方案的潜在收益和风险
3. 约束条件过滤：考虑成本、时间、资源等约束

可用信息：
- 讨论主题：{state['topic']}
- 角色信息：{json.dumps(state['roles'], indent=2)}
- 候选方案：{json.dumps(state['candidate_solutions'], indent=2)}
- mock 数据：{json.dumps(state['mock_data'], indent=2)}
- 讨论历史：{json.dumps(state['discussion_history'], indent=2)}

请输出：
1. 推荐方案：最适合的方案
2. 放弃的方案及理由：每个被放弃方案的具体原因
3. 下一步行动：可执行的具体步骤

请严格以纯 JSON 格式返回，不要包含任何其他文本、解释或标记。
"""
    
    try:
        response = llm.invoke(prompt)
        logger.info(f"决策原始响应: {response.strip()}")
        # 清理响应文本
        cleaned_response = clean_json_response(response.strip())
        logger.info(f"清理后的响应: {cleaned_response}")
        decision = json.loads(cleaned_response)
        logger.info("决策完成")
        return {**state, "final_decision": decision}
    except Exception as e:
        logger.error(f"决策失败: {e}")
        logger.error(f"原始响应: {response}")
        # 提供默认决策作为 fallback
        default_decision = {
            "推荐方案": "先推出 MVP 版本，快速验证市场需求",
            "放弃的方案及理由": [
                {"方案": "全面开发功能完整的产品，覆盖所有用户需求", "理由": "开发成本过高，时间周期太长，市场风险大"},
                {"方案": "专注于核心功能，打造差异化竞争优势", "理由": "可能无法满足用户的基本需求，市场接受度不确定"}
            ],
            "下一步行动": [
                "定义 MVP 的核心功能列表",
                "制定 3 个月的开发计划",
                "准备用户测试方案",
                "安排开发团队资源"
            ]
        }
        logger.info("使用默认决策")
        return {**state, "final_decision": default_decision}

def print_results(state: GraphState) -> GraphState:
    """打印并保存最终结果"""
    logger.info("\n" + "="*50)
    logger.info("多 Agent 头脑风暴系统 - 最终结果")
    logger.info("="*50)
    logger.info(f"主题: {state['topic']}")
    logger.info(f"角色数量: {len(state['roles'])}")
    logger.info(f"讨论轮次: {state['num_rounds']}")
    
    # 显示 mock 数据
    logger.info("\n" + "="*50)
    logger.info("生成的 Mock 数据:")
    logger.info(json.dumps(state['mock_data'], indent=2, ensure_ascii=False))
    
    logger.info("\n" + "="*50)
    logger.info("推荐方案:")
    logger.info(json.dumps(state['final_decision'].get('推荐方案', '无'), indent=2, ensure_ascii=False))
    logger.info("\n" + "="*50)
    logger.info("放弃的方案及理由:")
    logger.info(json.dumps(state['final_decision'].get('放弃的方案及理由', '无'), indent=2, ensure_ascii=False))
    logger.info("\n" + "="*50)
    logger.info("下一步行动:")
    logger.info(json.dumps(state['final_decision'].get('下一步行动', '无'), indent=2, ensure_ascii=False))
    logger.info("\n" + "="*50)
    
    # 保存结论文件
    try:
        # 保存完整结果到 JSON 文件
        with open('brainstorm_results.json', 'w', encoding='utf-8') as f:
            json.dump({
                '主题': state['topic'],
                '角色数量': len(state['roles']),
                '讨论轮次': state['num_rounds'],
                '角色信息': state['roles'],
                'Mock 数据': state['mock_data'],
                '讨论历史': state['discussion_history'],
                '候选方案': state['candidate_solutions'],
                '最终决策': state['final_decision']
            }, f, indent=2, ensure_ascii=False)
        logger.info("完整结果已保存到 brainstorm_results.json")
        
        # 保存简洁结论到文本文件
        with open('brainstorm_conclusion.txt', 'w', encoding='utf-8') as f:
            f.write("多 Agent 头脑风暴系统 - 结论报告\n")
            f.write("="*50 + "\n")
            f.write(f"主题: {state['topic']}\n")
            f.write(f"角色数量: {len(state['roles'])}\n")
            f.write(f"讨论轮次: {state['num_rounds']}\n")
            f.write("\n推荐方案:\n")
            f.write(f"{state['final_decision'].get('推荐方案', '无')}\n")
            f.write("\n放弃的方案及理由:\n")
            for item in state['final_decision'].get('放弃的方案及理由', []):
                f.write(f"- {item.get('方案', '')}: {item.get('理由', '')}\n")
            f.write("\n下一步行动:\n")
            for action in state['final_decision'].get('下一步行动', []):
                f.write(f"- {action}\n")
        logger.info("简洁结论已保存到 brainstorm_conclusion.txt")
    except Exception as e:
        logger.error(f"保存结果文件失败: {e}")
    
    return state

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="基于 LangGraph 的多 Agent 头脑风暴系统")
    parser.add_argument("--topic", type=str, required=True, help="讨论主题")
    parser.add_argument("--num_roles", type=int, default=3, help="角色数量")
    parser.add_argument("--num_rounds", type=int, default=10, help="讨论轮次")
    args = parser.parse_args()
    
    logger.info(f"启动多 Agent 头脑风暴系统")
    logger.info(f"主题: {args.topic}")
    logger.info(f"角色数量: {args.num_roles}")
    logger.info(f"讨论轮次: {args.num_rounds}")
    
    # 初始化图
    workflow = StateGraph(GraphState)
    
    # 添加节点
    workflow.add_node("generate_roles", generate_roles)
    workflow.add_node("generate_mock_data", generate_mock_data)
    workflow.add_node("initialize_discussion", initialize_discussion)
    
    # 添加讨论轮次节点
    for round_num in range(1, args.num_rounds + 1):
        def discussion_node(state: GraphState, current_round=round_num):
            return conduct_discussion_round(state, current_round)
        workflow.add_node(f"discuss_round_{round_num}", discussion_node)
    
    workflow.add_node("collect_candidate_solutions", collect_candidate_solutions)
    workflow.add_node("make_decision", make_decision)
    workflow.add_node("print_results", print_results)
    
    # 定义边
    workflow.set_entry_point("generate_roles")
    workflow.add_edge("generate_roles", "generate_mock_data")
    workflow.add_edge("generate_mock_data", "initialize_discussion")
    
    # 连接讨论轮次
    previous_node = "initialize_discussion"
    for round_num in range(1, args.num_rounds + 1):
        current_node = f"discuss_round_{round_num}"
        workflow.add_edge(previous_node, current_node)
        previous_node = current_node
    
    # 连接后续节点
    workflow.add_edge(previous_node, "collect_candidate_solutions")
    workflow.add_edge("collect_candidate_solutions", "make_decision")
    workflow.add_edge("make_decision", "print_results")
    workflow.add_edge("print_results", END)
    
    # 编译图
    app = workflow.compile()
    
    # 运行
    initial_state = {
        "topic": args.topic,
        "num_roles": args.num_roles,
        "num_rounds": args.num_rounds,
        "roles": [],
        "discussion_history": [],
        "mock_data": {},
        "candidate_solutions": [],
        "final_decision": {}
    }
    
    try:
        result = app.invoke(initial_state)
        logger.info("多 Agent 头脑风暴系统运行完成")
    except Exception as e:
        logger.error(f"系统运行失败: {e}")
        raise

if __name__ == "__main__":
    main()
