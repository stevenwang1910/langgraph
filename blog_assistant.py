#!/usr/bin/env python3
"""
LangGraph 本地博客助手
从指定目录提取 LangGraph 相关内容，生成技术博客、简介和关键词
"""

import os
import glob
from typing import List, Dict, Any
from dataclasses import dataclass
from langchain_community.llms import Ollama
from langchain_core.prompts import PromptTemplate
from langgraph.graph import StateGraph, END

# 定义状态结构
from dataclasses import field
@dataclass
class BlogAssistantState:
    """定义工作流状态"""
    documents: List[str] = field(default_factory=list)  # 读取的文档内容
    extracted_content: str = ""  # 提取的核心内容
    blog_post: str = ""  # 生成的博客正文
    blog_summary: str = ""  # 博客简介
    keywords: List[str] = field(default_factory=list)  # 关键词列表

# 1. 文档读取节点

def read_documents(state: BlogAssistantState) -> BlogAssistantState:
    """读取指定目录下的所有文档文件"""
    directory = 'c:\\1217-rule\\langgraph\\02\\docs\\docs\\agents'  # Windows 正确路径格式
    print(f"开始读取文档目录: {directory}")
    
    # 验证目录是否存在
    if not os.path.exists(directory):
        print(f"错误: 目录不存在: {directory}")
        print(f"当前工作目录: {os.getcwd()}")
        return BlogAssistantState(documents=[], extracted_content="", blog_post="", blog_summary="", keywords=[])
    
    documents = []
    # 支持的文件类型
    file_patterns = ['*.md', '*.txt', '*.py', '*.js', '*.json']
    
    for pattern in file_patterns:
        search_pattern = os.path.join(directory, '**', pattern)
        print(f"搜索文件: {search_pattern}")
        for file_path in glob.glob(search_pattern, recursive=True):
            print(f"读取文件: {file_path}")
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                    documents.append(f"文件: {file_path}\n\n{content}\n{'='*50}\n")
            except Exception as e:
                print(f"读取文件失败 {file_path}: {e}")
    
    print(f"共读取 {len(documents)} 个文件")
    return BlogAssistantState(documents=documents, extracted_content="", blog_post="", blog_summary="", keywords=[])

# 2. 内容提取节点

def extract_content(state: BlogAssistantState) -> BlogAssistantState:
    """从文档中提取与 LangGraph 使用相关的核心内容"""
    print("开始提取 LangGraph 相关内容...")
    
    llm = Ollama(model="qwen3:0.6b", temperature=0.1)
    
    prompt = PromptTemplate(
        input_variables=["documents"],
        template="""
你是一个专业的技术内容提取专家。请从以下文档中提取所有与 LangGraph 使用相关的核心信息：

{documents}

请重点提取：
1. LangGraph 的核心概念和架构
2. 如何使用 LangGraph 构建多智能体系统
3. LangGraph 的关键特性和优势
4. 实际使用案例和最佳实践
5. 与智能体开发相关的代码示例和配置

请以清晰、结构化的方式组织提取的内容，确保信息准确完整。
        """
    )
    
    chain = prompt | llm
    extracted = chain.invoke({"documents": "\n".join(state.documents)})
    
    print("内容提取完成")
    return BlogAssistantState(
        documents=state.documents,
        extracted_content=extracted,
        blog_post="",
        blog_summary="",
        keywords=[]
    )

# 3. 博客生成节点

def generate_blog(state: BlogAssistantState) -> BlogAssistantState:
    """根据提取的内容生成完整的技术博客正文"""
    print("开始生成技术博客...")
    
    llm = Ollama(model="qwen3:0.6b", temperature=0.3)
    
    prompt = PromptTemplate(
        input_variables=["extracted_content"],
        template="""
你是一个专业的技术博客作家。请根据以下提取的内容，撰写一篇高质量的技术博客文章：

{extracted_content}

博客要求：
1. 结构清晰，包含引言、正文、结论等部分
2. 内容深入浅出，适合技术开发者阅读
3. 重点突出 LangGraph 在智能体开发中的应用
4. 语言流畅，专业且易懂
5. 长度适中，约 1500-2000 字

请生成完整的博客文章，包括标题和所有必要的章节。
        """
    )
    
    chain = prompt | llm
    blog = chain.invoke({"extracted_content": state.extracted_content})
    
    print("博客生成完成")
    return BlogAssistantState(
        documents=state.documents,
        extracted_content=state.extracted_content,
        blog_post=blog,
        blog_summary="",
        keywords=[]
    )

# 4. 简介生成节点

def generate_summary(state: BlogAssistantState) -> BlogAssistantState:
    """生成博客内容的简介"""
    print("开始生成博客简介...")
    
    llm = Ollama(model="qwen3:0.6b", temperature=0.2)
    
    prompt = PromptTemplate(
        input_variables=["blog_post"],
        template="""
请为以下技术博客生成一段简洁明了的简介（约 150-200 字）：

{blog_post}

简介要求：
1. 准确概括博客的核心内容
2. 突出 LangGraph 的关键价值
3. 吸引读者阅读全文
4. 语言简洁，信息丰富
        """
    )
    
    chain = prompt | llm
    summary = chain.invoke({"blog_post": state.blog_post})
    
    print("简介生成完成")
    return BlogAssistantState(
        documents=state.documents,
        extracted_content=state.extracted_content,
        blog_post=state.blog_post,
        blog_summary=summary,
        keywords=[]
    )

# 5. 关键词提取节点

def extract_keywords(state: BlogAssistantState) -> BlogAssistantState:
    """提取用于推广的关键词"""
    print("开始提取关键词...")
    
    llm = Ollama(model="qwen3:0.6b", temperature=0.1)
    
    prompt = PromptTemplate(
        input_variables=["blog_post"],
        template="""
请从以下技术博客中提取 10-15 个最相关的关键词，用于 SEO 和推广：

{blog_post}

关键词要求：
1. 与 LangGraph 和智能体开发高度相关
2. 包含核心功能、特性和应用场景
3. 适合技术内容的搜索引擎优化
4. 用逗号分隔关键词列表
        """
    )
    
    chain = prompt | llm
    keywords_text = chain.invoke({"blog_post": state.blog_post})
    keywords = [kw.strip() for kw in keywords_text.split(',')]
    
    print("关键词提取完成")
    return BlogAssistantState(
        documents=state.documents,
        extracted_content=state.extracted_content,
        blog_post=state.blog_post,
        blog_summary=state.blog_summary,
        keywords=keywords
    )

# 6. 结果保存节点

def save_results(state: BlogAssistantState) -> BlogAssistantState:
    """保存生成的所有结果到文件"""
    print("开始保存结果文件...")
    
    # 保存完整博客
    with open('langgraph_blog_post.md', 'w', encoding='utf-8') as f:
        f.write(state.blog_post)
    
    # 保存博客简介
    with open('langgraph_blog_summary.txt', 'w', encoding='utf-8') as f:
        f.write(state.blog_summary)
    
    # 保存关键词
    with open('langgraph_blog_keywords.txt', 'w', encoding='utf-8') as f:
        f.write(', '.join(state.keywords))
    
    print("所有结果已保存:")
    print("  - langgraph_blog_post.md: 完整博客正文")
    print("  - langgraph_blog_summary.txt: 博客简介")
    print("  - langgraph_blog_keywords.txt: 关键词列表")
    
    return state

# 构建工作流图
def build_workflow():
    """构建 LangGraph 工作流"""
    print("正在构建工作流...")
    
    workflow = StateGraph(BlogAssistantState)
    
    # 添加节点
    workflow.add_node("read_documents", read_documents)
    workflow.add_node("extract_content", extract_content)
    workflow.add_node("generate_blog", generate_blog)
    workflow.add_node("generate_summary", generate_summary)
    workflow.add_node("extract_keywords", extract_keywords)
    workflow.add_node("save_results", save_results)
    
    # 定义边
    workflow.set_entry_point("read_documents")
    workflow.add_edge("read_documents", "extract_content")
    workflow.add_edge("extract_content", "generate_blog")
    workflow.add_edge("generate_blog", "generate_summary")
    workflow.add_edge("generate_summary", "extract_keywords")
    workflow.add_edge("extract_keywords", "save_results")
    workflow.add_edge("save_results", END)
    
    # 编译工作流
    app = workflow.compile()
    
    print("工作流构建完成")
    return app

if __name__ == "__main__":
    print("="*50)
    print("LangGraph 本地博客助手")
    print("="*50)
    
    # 构建并运行工作流
    app = build_workflow()
    print("\n开始执行工作流...")
    
    # 运行工作流
    final_state = app.invoke({})
    
    print("\n" + "="*50)
    print("工作流执行完成！")
    print("="*50)
