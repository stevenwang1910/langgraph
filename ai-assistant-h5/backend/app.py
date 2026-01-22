from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from langchain_ollama import OllamaLLM
from langgraph.graph import START, StateGraph
from typing_extensions import TypedDict
import json
import asyncio

app = FastAPI()

# 配置CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 在生产环境中应该设置具体的前端域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 定义状态
class State(TypedDict):
    messages: list
    model: str
    thinking: str

# 定义LLM节点
async def llm_node(state: State):
    model_name = state.get("model", "qwen3:0.6b")
    llm = OllamaLLM(model=model_name)
    
    # 构建提示，包含思考过程
    prompt = """
You are an AI assistant. Please answer the user's question.

First, think about the question and your answer in detail.
Then, provide your final answer.

**Thinking Process:**
[Your detailed thinking here]

**Final Answer:**
[Your final answer here]
"""
    
    # 构建消息
    messages = state.get("messages", [])
    full_prompt = prompt + "\n" + "\n".join([f"{msg['role']}: {msg['content']}" for msg in messages])
    
    # 生成回答（使用异步版本）
    response = await llm.ainvoke(full_prompt)
    
    # 解析思考过程和最终回答
    thinking = ""
    final_answer = ""
    
    if "**Thinking Process:**" in response and "**Final Answer:**" in response:
        parts = response.split("**Thinking Process:**")
        if len(parts) > 1:
            thinking_part = parts[1].split("**Final Answer:**")[0].strip()
            final_answer_part = parts[1].split("**Final Answer:**")[1].strip() if len(parts[1].split("**Final Answer:**")) > 1 else ""
            thinking = thinking_part
            final_answer = final_answer_part
    else:
        # 如果没有按照格式生成，使用整个响应作为最终答案
        final_answer = response
        # 为思考过程生成默认内容
        thinking = "Processing the user's request and formulating a response..."
    
    return {
        "messages": messages + [{"role": "assistant", "content": final_answer}],
        "thinking": thinking
    }

# 创建图
graph_builder = StateGraph(State)
graph_builder.add_node("llm", llm_node)
graph_builder.add_edge(START, "llm")
graph = graph_builder.compile()

# 获取可用的ollama模型
@app.get("/api/models")
async def get_models():
    try:
        import ollama
        models = ollama.list()
        # 检查返回数据结构
        if "models" in models:
            # 尝试获取模型名称，处理不同的属性名
            model_names = []
            for model in models["models"]:
                if "name" in model:
                    model_names.append(model["name"])
                elif "model" in model:
                    model_names.append(model["model"])
            return {"models": model_names}
        return {"models": []}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting models: {str(e)}")

# 流式对话端点
@app.post("/api/chat")
async def chat(request: Request):
    try:
        data = await request.json()
        messages = data.get("messages", [])
        model = data.get("model", "qwen3:0.6b")
        
        async def event_stream():
            # 执行图（使用异步版本避免阻塞）
            result = await graph.ainvoke({"messages": messages, "model": model})
            
            # 发送思考过程
            yield f"data: {json.dumps({"type": "thinking", "content": result["thinking"]})}\n\n"
            await asyncio.sleep(0.1)
            
            # 流式发送最终回答
            final_answer = result["messages"][-1]["content"]
            for i in range(0, len(final_answer), 50):
                chunk = final_answer[i:i+50]
                yield f"data: {json.dumps({"type": "answer", "content": chunk})}\n\n"
                await asyncio.sleep(0.05)
            
            # 发送结束信号
            yield f"data: {json.dumps({"type": "end"})}\n\n"
        
        return StreamingResponse(event_stream(), media_type="text/event-stream")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error in chat: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)