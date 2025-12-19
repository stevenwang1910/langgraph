#!/usr/bin/env python3
"""
电商客服智能体示例
使用本地 Ollama 的 qwen3:0.6b 模型
实现商品信息查询、对话记录和优惠券推荐功能
"""

import json
from typing import List, Dict, Any
from typing_extensions import TypedDict
from langgraph.graph import StateGraph, END

from langchain_ollama import OllamaLLM as Ollama

from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser

# --------------------------
# 1. Mock 数据定义
# --------------------------

# 商品数据
PRODUCTS = [
    {
        "id": "1001",
        "name": "无线蓝牙耳机",
        "category": "电子产品",
        "price": 199.00,
        "description": "高品质音效，主动降噪，续航24小时",
        "stock": 50
    },
    {
        "id": "1002",
        "name": "智能手表",
        "category": "电子产品",
        "price": 899.00,
        "description": "健康监测，运动追踪，防水设计",
        "stock": 30
    },
    {
        "id": "1003",
        "name": "纯棉T恤",
        "category": "服装",
        "price": 99.00,
        "description": "100%纯棉，舒适透气，多色可选",
        "stock": 100
    },
    {
        "id": "1004",
        "name": "运动鞋",
        "category": "鞋类",
        "price": 299.00,
        "description": "缓震设计，透气网面，适合跑步健身",
        "stock": 40
    }
]

# 优惠券数据
COUPONS = [
    {
        "id": "C001",
        "product_id": "1001",
        "discount_type": "立减",
        "value": 20,
        "min_order_amount": 100,
        "description": "无线蓝牙耳机立减20元优惠券"
    },
    {
        "id": "C002",
        "product_id": "1002",
        "discount_type": "折扣",
        "value": 0.9,
        "min_order_amount": 500,
        "description": "智能手表9折优惠券"
    },
    {
        "id": "C003",
        "product_id": "1003",
        "discount_type": "立减",
        "value": 10,
        "min_order_amount": 50,
        "description": "纯棉T恤立减10元优惠券"
    },
    {
        "id": "C004",
        "product_id": "1004",
        "discount_type": "立减",
        "value": 30,
        "min_order_amount": 200,
        "description": "运动鞋立减30元优惠券"
    }
]

# --------------------------
# 2. 状态定义
# --------------------------

class CustomerServiceState(TypedDict):
    """客服对话状态"""
    messages: List[Dict[str, str]]
    conversation_history: List[Dict[str, str]]
    products_consulted: List[str]  # 记录咨询过的商品ID
    current_response: str

# --------------------------
# 3. 工具函数
# --------------------------

def search_product(product_name: str) -> List[Dict[str, Any]]:
    """搜索商品信息"""
    # 首先尝试搜索具体商品名称 - 使用更灵活的匹配方式
    results = []
    for product in PRODUCTS:
        # 检查商品名称的任何部分是否在用户输入中
        if any(word in product_name.lower() for word in product["name"].lower().split()):
            results.append(product)
    
    # 如果没有找到具体商品，再检查是否是通用商品查询
    if not results and any(keyword in product_name.lower() for keyword in ["所有商品", "有什么商品", "商品", "买什么", "可以买", "买些什么"]):
        return PRODUCTS
    
    return results

def get_coupons_for_product(product_id: str) -> List[Dict[str, Any]]:
    """获取商品的优惠券"""
    return [coupon for coupon in COUPONS if coupon["product_id"] == product_id]

def get_coupons_for_consulted_products(products_consulted: List[str]) -> List[Dict[str, Any]]:
    """获取咨询过的商品的所有优惠券"""
    coupons = []
    for product_id in products_consulted:
        coupons.extend(get_coupons_for_product(product_id))
    return coupons

# --------------------------
# 4. LangGraph 节点
# --------------------------

# 初始化 Ollama 模型
llm = Ollama(model="qwen3:0.6b")

# 定义提示模板
prompt_template = PromptTemplate(
    input_variables=["conversation_history", "user_input", "product_info", "coupon_info"],
    template="""你是一个友好的电商客服助手。请根据以下信息回答用户的问题：

对话历史：
{conversation_history}

用户当前问题：
{user_input}

相关商品信息：
{product_info}

可用优惠券信息：
{coupon_info}

请用友好、专业的语言回答用户问题，确保信息准确无误。如果有优惠券可用，请主动推荐给用户。

注意：请严格根据提供的商品信息和优惠券信息进行回答，不要说无法查看信息。"""
)

def process_user_input(state: CustomerServiceState) -> CustomerServiceState:
    """处理用户输入的节点"""
    user_input = state["messages"][-1]["content"]
    
    # 1. 搜索商品信息
    products = search_product(user_input)
    if products:
        product_info = "可用商品：\n"
        for p in products:
            product_info += f"- 商品名称：{p['name']}，价格：{p['price']}元，描述：{p['description']}，库存：{p['stock']}\n"
    else:
        product_info = "暂无相关商品信息"
    
    # 2. 获取本次咨询的商品ID（用于记录，但不立即推荐优惠券）
    current_products_ids = [p["id"] for p in products]
    
    # 3. 记录咨询过的商品（更新状态）
    products_consulted = state["products_consulted"].copy()
    for product_id in current_products_ids:
        if product_id not in products_consulted:
            products_consulted.append(product_id)
    
    # 4. 获取优惠券信息 - 只推荐之前咨询过的商品的优惠券，不包括本次新咨询的
    # 注意：用户第一次咨询时，products_consulted 为空，所以不会推荐任何优惠券
    # 只有在用户再次咨询时，才会推荐之前咨询过的商品的优惠券
    previous_consulted = state["products_consulted"]  # 这是用户在本次咨询之前已经咨询过的商品
    coupons = get_coupons_for_consulted_products(previous_consulted)
    if coupons:
        coupon_info = "可用优惠券：\n"
        for c in coupons:
            coupon_info += f"- {c['description']}\n"
    else:
        coupon_info = "暂无可用优惠券"
    
    # 4. 构建对话历史字符串
    history_str = ""
    for msg in state["conversation_history"]:
        history_str += f"{msg['role']}: {msg['content']}\n"
    
    # 5. 生成 AI 回复
    chain = prompt_template | llm | StrOutputParser()
    ai_response = chain.invoke({
        "conversation_history": history_str,
        "user_input": user_input,
        "product_info": product_info,
        "coupon_info": coupon_info
    })
    
    # 6. 更新状态
    conversation_history = state["conversation_history"].copy()
    conversation_history.append({"role": "user", "content": user_input})
    conversation_history.append({"role": "assistant", "content": ai_response})
    
    return {
        "messages": state["messages"],
        "conversation_history": conversation_history,
        "products_consulted": products_consulted,
        "current_response": ai_response
    }

# --------------------------
# 5. 构建图
# --------------------------

def create_customer_service_graph():
    """创建客服对话图"""
    graph_builder = StateGraph(CustomerServiceState)
    
    # 添加节点
    graph_builder.add_node("process_input", process_user_input)
    
    # 设置入口和出口
    graph_builder.set_entry_point("process_input")
    graph_builder.add_edge("process_input", END)
    
    return graph_builder.compile()

# --------------------------
# 6. 演示界面
# --------------------------

def run_demo():
    """运行演示程序"""
    print("=" * 60)
    print("欢迎使用电商客服智能助手")
    print("=" * 60)
    print("您可以咨询以下商品信息:")
    print("- 无线蓝牙耳机")
    print("- 智能手表")
    print("- 纯棉T恤")
    print("- 运动鞋")
    print("输入 'quit' 或 'exit' 退出对话")
    print("=" * 60)
    
    # 初始化图
    graph = create_customer_service_graph()
    
    # 初始化状态
    state = {
        "messages": [],
        "conversation_history": [],
        "products_consulted": [],
        "current_response": ""
    }
    
    while True:
        user_input = input("\n您: ").strip()
        
        if user_input.lower() in ["quit", "exit", "q"]:
            print("感谢您的咨询，再见！")
            break
        
        if not user_input:
            continue
        
        # 更新状态
        state["messages"] = [{"role": "user", "content": user_input}]
        
        # 运行图
        result = graph.invoke(state)
        
        # 打印 AI 回复
        print(f"\n客服助手: {result['current_response']}")
        
        # 更新状态
        state = result

if __name__ == "__main__":
    run_demo()
