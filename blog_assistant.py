#!/usr/bin/env python3
"""
基于 LangGraph 的本地博客助手
使用 Ollama 部署的 qwen3:0.6b 模型
从指定目录提取 LangGraph 相关内容并生成技术博客
"""

import os
import glob
from typing import TypedDict, List
from langgraph.graph import START, StateGraph
from langchain_community.llms import Ollama


class BlogAssistantState(TypedDict):
    """工作流状态定义"""
    raw_content: str
    extracted_info: str
    blog_post: str
    blog_summary: str
    keywords: List[str]


class BlogAssistant:
    """基于 LangGraph 的博客助手"""
    
    def __init__(self, model_name: str = "qwen3:0.6b", docs_dir: str = "/c:/1217-rule/langgraph/01/docs/docs/agents/", temperature: float = 0.7):
        print(f"正在初始化 Ollama 模型: model={model_name}, temperature={temperature}")
        self.model = Ollama(model=model_name, temperature=temperature)
        self.docs_dir = docs_dir
        self.graph = self._build_graph()
        
    def _build_graph(self):
        """构建 LangGraph 工作流图"""
        workflow = StateGraph(BlogAssistantState)
        
        # 添加节点
        workflow.add_node("load_documents", self._load_documents)
        workflow.add_node("extract_information", self._extract_information)
        workflow.add_node("generate_blog_post", self._generate_blog_post)
        workflow.add_node("generate_summary", self._generate_summary)
        workflow.add_node("generate_keywords", self._generate_keywords)
        
        # 定义边
        workflow.add_edge(START, "load_documents")
        workflow.add_edge("load_documents", "extract_information")
        workflow.add_edge("extract_information", "generate_blog_post")
        workflow.add_edge("generate_blog_post", "generate_summary")
        workflow.add_edge("generate_summary", "generate_keywords")
        
        return workflow.compile()
        
    def _load_documents(self, state: BlogAssistantState) -> dict:
        """加载指定目录下的所有文档"""
        print(f"正在加载文档，目录: {self.docs_dir}")
        
        content = []
        # 递归查找所有支持的文件类型
        for file_path in glob.glob(os.path.join(self.docs_dir, "**/*"), recursive=True):
            if os.path.isfile(file_path):
                # 支持的文件扩展名
                if file_path.endswith((".md", ".txt", ".py", ".js", ".json")):
                    try:
                        with open(file_path, "r", encoding="utf-8") as f:
                            file_content = f.read()
                            content.append(f"=== 文件: {file_path} ===\n{file_content}\n")
                    except Exception as e:
                        print(f"读取文件失败 {file_path}: {e}")
        
        print(f"成功加载 {len(content)} 个文件")
        return {"raw_content": "\n".join(content)}
        
    def _extract_information(self, state: BlogAssistantState) -> dict:
        """从原始内容中提取与 LangGraph 相关的信息"""
        print("正在提取 LangGraph 相关信息...")
        
        prompt = f"""
请从以下文档内容中提取所有与 LangGraph 使用相关的核心信息：

{state['raw_content'][:8000]}  # 限制输入长度

请重点关注：
1. LangGraph 的核心概念和架构
2. 如何创建和使用 LangGraph
3. 最佳实践和常见用例
4. 与智能代理相关的实现
5. 代码示例和配置

请整理成结构化的文本，保持信息的完整性和准确性。
"""
        
        result = self.model.invoke(prompt)
        return {"extracted_info": result}
        
    def _generate_blog_post(self, state: BlogAssistantState) -> dict:
        """根据提取的信息生成完整的技术博客"""
        print("正在生成技术博客...")
        
        prompt = f"""
请根据以下提取的 LangGraph 相关信息，撰写一篇专业的技术博客文章：

{state['extracted_info']}

要求：
1. 文章结构清晰，包含引言、正文、结论等部分
2. 内容深入浅出，适合开发者阅读
3. 涵盖 LangGraph 的核心功能、使用方法和优势
4. 包含实际应用场景和最佳实践
5. 语言流畅，专业但不晦涩
6. 长度适中，约 1500-2000 字

请开始撰写博客文章：
"""
        
        result = self.model.invoke(prompt)
        return {"blog_post": result}
        
    def _generate_summary(self, state: BlogAssistantState) -> dict:
        """生成博客内容的简介"""
        print("正在生成博客简介...")
        
        prompt = f"""
请为以下技术博客生成一段简洁明了的简介（约 150-200 字）：

{state['blog_post']}

要求：
1. 突出文章的核心价值和主要内容
2. 吸引读者兴趣
3. 简洁有力，信息密度高

请生成简介：
"""
        
        result = self.model.invoke(prompt)
        return {"blog_summary": result}
        
    def _generate_keywords(self, state: BlogAssistantState) -> dict:
        """生成用于推广的关键词"""
        print("正在生成关键词...")
        
        prompt = f"""
请为以下技术博客文章生成一组用于推广的关键词（10-15 个）：

{state['blog_post']}

要求：
1. 关键词应准确反映文章主题
2. 包含 LangGraph 相关术语
3. 适合搜索引擎优化
4. 涵盖技术领域和应用场景
5. 请只返回关键词，每个关键词用逗号分隔

例如：LangGraph, 智能代理, 模块化架构, 人工智能
"""
        
        result = self.model.invoke(prompt)
        
        # 解析关键词列表
        keywords = [kw.strip() for kw in result.replace("\n", ",").split(",") if kw.strip()]
        keywords = [kw for kw in keywords if kw and not kw.startswith("-")]
        
        # 去重
        unique_keywords = []
        for kw in keywords:
            if kw not in unique_keywords:
                unique_keywords.append(kw)
        keywords = unique_keywords
        
        # 如果解析结果不足，手动添加一些相关关键词
        if len(keywords) < 5:
            default_keywords = [
                "LangGraph", "智能代理", "模块化架构", "人工智能", 
                "代理系统", "动态提示", "LLM配置", "工具调用",
                "业务场景", "开发效率", "可复用性", "灵活性"
            ]
            # 合并默认关键词并去重
            for kw in default_keywords:
                if kw not in keywords:
                    keywords.append(kw)
        
        return {"keywords": keywords[:15]}
        
    def run(self) -> BlogAssistantState:
        """运行工作流"""
        print("启动 LangGraph 博客助手工作流...")
        return self.graph.invoke({})


import argparse

if __name__ == "__main__":
    # 解析命令行参数
    parser = argparse.ArgumentParser(description='基于LangGraph的博客助手')
    parser.add_argument('docs_dir', nargs='?', default='c:/1217-rule/langgraph/01/libs/langgraph', help='资料路径')
    parser.add_argument('--model', type=str, default='qwen3:0.6b', help='LLM模型名称')
    parser.add_argument('--temperature', type=float, default=0.7, help='LLM温度参数 (0-1)')
    
    args = parser.parse_args()
    
    # 初始化并运行博客助手
    assistant = BlogAssistant(
        model_name=args.model,
        docs_dir=args.docs_dir,
        temperature=args.temperature
    )
    
    result = assistant.run()
    
    # 保存输出结果
    print("\n=== 工作流完成! ===")
    print("\n--- 博客文章 ---\n")
    print(result["blog_post"])
    print("\n--- 博客简介 ---\n")
    print(result["blog_summary"])
    print("\n--- 关键词 ---\n")
    print(result["keywords"])
    
    # 保存到文件
    with open("langgraph_blog_post.md", "w", encoding="utf-8") as f:
        f.write(result["blog_post"])
    
    with open("langgraph_blog_summary.txt", "w", encoding="utf-8") as f:
        f.write(result["blog_summary"])
    
    with open("langgraph_blog_keywords.txt", "w", encoding="utf-8") as f:
        for keyword in result["keywords"]:
            f.write(f"- {keyword}\n")
    
    print("\n结果已保存到文件:")
    print("  - langgraph_blog_post.md")
    print("  - langgraph_blog_summary.txt")
    print("  - langgraph_blog_keywords.txt")
