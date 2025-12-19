#!/usr/bin/env python3
"""电商客服智能助手示例
使用本地 Ollama 模型和 LangGraph 构建的电商客服系统
功能：商品信息查询、对话记录、优惠券推荐、对话持久化、长对话压缩"""

import json
import os
import os.path
from typing import List, Dict, Any
from typing_extensions import TypedDict
from langchain_community.llms import Ollama
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langgraph.graph import StateGraph, END

# 对话记录文件路径
CONVERSATION_FILE = "conversation_history.json"
# 对话长度阈值（超过此长度将被压缩）
COMPRESSION_THRESHOLD = 1000

# Mock 数据
MOCK_PRODUCTS = [
    {
        "id": 1,
        "name": "无线蓝牙耳机",
        "category": "电子产品",
        "price": 299,
        "description": "高品质无线蓝牙耳机，降噪功能，续航24小时",
        "stock": 50
    },
    {
        "id": 2,
        "name": "智能手表",
        "category": "电子产品",
        "price": 899,
        "description": "多功能智能手表，健康监测，运动追踪，防水设计",
        "stock": 30
    },
    {
        "id": 3,
        "name": "机械键盘",
        "category": "电脑配件",
        "price": 499,
        "description": "青轴机械键盘，RGB 背光，全键无冲",
        "stock": 25
    },
    {
        "id": 4,
        "name": "游戏鼠标",
        "category": "电脑配件",
        "price": 199,
        "description": "高精度游戏鼠标，可调 DPI，人体工学设计",
        "stock": 40
    },
    {
        "id": 5,
        "name": "保温杯",
        "category": "生活用品",
        "price": 99,
        "description": "不锈钢保温杯，保温24小时，保冷12小时",
        "stock": 100
    }
]

MOCK_COUPONS = [
    {
        "id": "CPN001",
        "product_id": 1,
        "discount_type": "满减",
        "value": 50,
        "min_amount": 200,
        "description": "无线蓝牙耳机满200减50优惠券"
    },
    {
        "id": "CPN002",
        "product_id": 2,
        "discount_type": "折扣",
        "value": 0.9,
        "min_amount": 0,
        "description": "智能手表9折优惠券"
    },
    {
        "id": "CPN003",
        "product_id": 3,
        "discount_type": "满减",
        "value": 100,
        "min_amount": 400,
        "description": "机械键盘满400减100优惠券"
    }
]

# 对话记录存储
conversation_history = []
consulted_products = set()

# 加载对话记录

def load_conversation_history() -> None:
    """从本地 JSON 文件加载对话记录"""
    global conversation_history, consulted_products
    if os.path.exists(CONVERSATION_FILE):
        try:
            with open(CONVERSATION_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                conversation_history = data.get("conversation_history", [])
                consulted_products = set(data.get("consulted_products", []))
            print("已加载历史对话记录")
        except Exception as e:
            print(f"加载对话记录失败: {e}")
            conversation_history = []
            consulted_products = set()

# 保存对话记录

def save_conversation_history() -> None:
    """将对话记录保存到本地 JSON 文件"""
    data = {
        "conversation_history": conversation_history,
        "consulted_products": list(consulted_products)
    }
    try:
        with open(CONVERSATION_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"保存对话记录失败: {e}")

# 压缩对话记录

def compress_conversation() -> None:
    """压缩长对话记录"""
    global conversation_history
    # 计算对话总长度
    total_length = 0
    for msg in conversation_history:
        total_length += len(msg["user"]) + len(msg["bot"])
    
    if total_length > COMPRESSION_THRESHOLD:
        print("对话记录过长，正在压缩...")
        
        # 使用 LLM 总结对话
        prompt = PromptTemplate(
            input_variables=["conversation_history"],
            template="""请总结以下对话历史，保留重要信息：

{conversation_history}

请用简洁的中文总结："""
        )
        
        chain = prompt | llm | StrOutputParser()
        
        # 准备对话历史
        history_str = "\n".join([f"用户：{msg['user']}\n客服：{msg['bot']}" for msg in conversation_history])
        
        summary = chain.invoke({"conversation_history": history_str})
        
        # 用总结替换原对话
        conversation_history = [{"user": "系统总结", "bot": f"之前的对话总结：{summary}"}]
        
        print("对话记录已压缩")
        save_conversation_history()

# 获取用户咨询过的商品列表

def get_consulted_products_info() -> str:
    """获取用户咨询过的商品信息"""
    if not consulted_products:
        return "您之前还没有咨询过任何商品。"
    
    result = "您之前咨询过以下商品：\n"
    for product_id in consulted_products:
        for product in MOCK_PRODUCTS:
            if product["id"] == product_id:
                result += f"- {product['name']}（¥{product['price']}）\n"
                break
    return result

# 状态模型
class CustomerServiceState(TypedDict):
    user_input: str
    bot_response: str
    conversation_history: List[Dict[str, str]]
    consulted_products: set
    current_product: Dict[str, Any] | None

# 初始化 Ollama 模型
llm = Ollama(model="qwen3:0.6b")

# 商品查询工具
def search_product(product_name: str) -> Dict[str, Any] or None:
    """搜索商品信息"""
    for product in MOCK_PRODUCTS:
        if product_name.lower() in product["name"].lower() or product_name.lower() in product["description"].lower():
            consulted_products.add(product["id"])
            return product
    return None

# 获取商品优惠券
def get_coupons_for_product(product_id: int) -> List[Dict[str, Any]]:
    """获取指定商品的优惠券"""
    return [coupon for coupon in MOCK_COUPONS if coupon["product_id"] == product_id]

# 获取咨询过的商品优惠券
def get_coupons_for_consulted_products() -> List[Dict[str, Any]]:
    """获取所有咨询过的商品的优惠券"""
    coupons = []
    for product_id in consulted_products:
        coupons.extend(get_coupons_for_product(product_id))
    return coupons

# 更新对话记录
def update_conversation_history(user_msg: str, bot_msg: str) -> None:
    """更新对话记录"""
    conversation_history.append({"user": user_msg, "bot": bot_msg})

# 生成回复

def generate_response(state: Dict[str, Any]) -> Dict[str, Any]:
    """生成客服回复"""
    user_input = state["user_input"]
    
    # 处理特殊问题：询问之前咨询过的内容
    if "之前咨询过什么" in user_input or "我咨询过什么" in user_input or "之前问过什么" in user_input:
        bot_response = get_consulted_products_info()
        product = None
    else:
        # 尝试搜索商品
        product = search_product(user_input)
        
        if product:
            # 找到商品
            coupons = get_coupons_for_product(product["id"])
            
            # 构建商品信息回复
            product_info = f"找到商品：{product['name']}\n"
            product_info += f"价格：¥{product['price']}\n"
            product_info += f"描述：{product['description']}\n"
            product_info += f"库存：{product['stock']}\n"
            
            if coupons:
                product_info += "\n可用优惠券：\n"
                for coupon in coupons:
                    product_info += f"- {coupon['description']}\n"
            
            bot_response = product_info
        else:
            # 未找到商品，诚实回答
            bot_response = "对不起，我们目前没有您咨询的商品。请您咨询其他商品，我会尽力为您提供帮助！"
    
    # 更新对话记录
    update_conversation_history(user_input, bot_response)
    
    # 保存对话记录
    save_conversation_history()
    
    # 检查是否需要压缩对话
    compress_conversation()
    
    return {
        "bot_response": bot_response,
        "conversation_history": conversation_history,
        "consulted_products": consulted_products,
        "current_product": product
    }

# 创建状态图
graph_builder = StateGraph(CustomerServiceState)

# 添加节点
graph_builder.add_node("generate_response", generate_response)

# 设置入口点
graph_builder.set_entry_point("generate_response")

# 设置结束点
graph_builder.add_edge("generate_response", END)

# 编译图
graph = graph_builder.compile()

# 演示界面

def demo_interface():
    """演示界面"""
    print("=" * 50)
    print("欢迎使用电商客服智能助手")
    print("=" * 50)
    print("您可以咨询商品信息，例如：")
    print("- 无线蓝牙耳机怎么样？")
    print("- 智能手表的价格是多少？")
    print("- 机械键盘有优惠吗？")
    print("输入 'quit' 或 'exit' 退出")
    print("=" * 50)
    
    while True:
        user_input = input("\n您：")
        
        if user_input.lower() in ["quit", "exit", "q"]:
            print("客服：感谢您的咨询，再见！")
            break
        
        # 运行图
        result = graph.invoke({
            "user_input": user_input,
            "bot_response": "",
            "conversation_history": conversation_history,
            "consulted_products": consulted_products
        })
        
        print(f"客服：{result['bot_response']}")
        
        # 如果有咨询过的商品优惠券，推荐给用户
        coupons = get_coupons_for_consulted_products()
        if coupons and len(coupons) > 0:
            print("\n🎁 为您推荐您咨询过的商品优惠券：")
            for coupon in coupons:
                print(f"   - {coupon['description']}")

if __name__ == "__main__":
    # 加载历史对话
    load_conversation_history()
    demo_interface()
