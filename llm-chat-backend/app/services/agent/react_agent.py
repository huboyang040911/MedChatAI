"""
ReAct Agent控制器
实现单轮ReAct范式：Thought -> Action -> Observation -> Answer
"""
import json
import asyncio
from typing import Dict, List, Optional, Any, AsyncGenerator
from dataclasses import dataclass, field
from datetime import datetime
import httpx

from app.core.config import settings
from app.services.agent.tools.search_tool import search_tool, SearchResult
from app.services.dify_service import DifyKnowledgeService
from app.services.llm_service import llm_service


@dataclass
class AgentState:
    """Agent状态"""
    question: str
    user_profile: Dict[str, Any] = field(default_factory=dict)
    search_enabled: bool = False
    
    # 中间结果
    search_results: List[SearchResult] = field(default_factory=list)
    dify_results: List[Dict] = field(default_factory=list)
    
    # 最终输出
    final_answer: str = ""
    sources: List[Dict] = field(default_factory=list)
    search_success: bool = False
    
    # 元数据
    search_query: str = ""
    start_time: datetime = field(default_factory=datetime.now)


class ReActAgent:
    """
    ReAct智能体
    实现单轮推理-行动范式
    """
    
    def __init__(self):
        self.dify_service = DifyKnowledgeService()
        self.search_tool = search_tool
        
    async def run(
        self,
        question: str,
        user_profile: Optional[Dict] = None,
        search_enabled: bool = False,
        conversation_history: Optional[List[Dict]] = None
    ) -> AgentState:
        """
        执行ReAct流程
        
        Args:
            question: 用户问题
            user_profile: 用户个人信息（年龄、性别、病史等）
            search_enabled: 是否启用搜索
            conversation_history: 对话历史
            
        Returns:
            AgentState: 包含完整结果的状态对象
        """
        # 初始化状态
        state = AgentState(
            question=question,
            user_profile=user_profile or {},
            search_enabled=search_enabled
        )
        
        print(f"\n{'='*60}")
        print(f"【ReAct Agent】开始处理")
        print(f"  问题: {question}")
        print(f"  搜索启用: {search_enabled}")
        print(f"  对话历史长度: {len(conversation_history) if conversation_history else 0}")
        print(f"{'='*60}")
        
        # Step 1: Thought - 分析问题并决策
        print("\n[Step 1] Thought: 分析问题...")
        
        # 使用LLM判断是否需要搜索
        needs_search = await self._analyze_needs_search_by_llm(
            conversation_history=conversation_history,
            current_question=question,
            search_enabled=search_enabled
        )
        print(f"  最终决策: {'需要搜索' if needs_search else '不需要搜索'}")
        
        # Step 2: Action - 并行执行搜索和知识库检索
        print("\n[Step 2] Action: 执行检索...")
        
        # 使用LLM提取搜索关键词（考虑上下文）
        if needs_search:
            search_query = await self._extract_keywords_by_llm(
                conversation_history=conversation_history,
                current_question=question
            )
        else:
            # 不搜索时，仍使用简单提取用于Dify检索
            search_query = self._extract_search_query(question)
        
        state.search_query = search_query
        print(f"  最终搜索关键词: {search_query}")
        
        # 并行执行Dify检索和SerpAPI搜索
        tasks = []
        
        # Dify知识库检索
        tasks.append(self._retrieve_dify(search_query))
        
        # SerpAPI搜索（仅在需要时）
        if needs_search:
            tasks.append(self._execute_search(search_query))
        else:
            # 不搜索时返回空结果
            tasks.append(self._empty_search_result())
        
        # 等待所有任务完成
        dify_results, search_result = await asyncio.gather(*tasks)
        
        state.dify_results = dify_results
        state.search_results = search_result.get("results", [])
        state.search_success = search_result.get("success", False)
        
        print(f"  Dify检索到 {len(state.dify_results)} 条结果")
        print(f"  搜索获取到 {len(state.search_results)} 条结果")
        print(f"  搜索成功: {state.search_success}")
        
        # Step 3: Observation - 整理观察结果
        print("\n[Step 3] Observation: 整理信息...")
        
        # Step 4: Generate Answer - 生成综合回答
        print("\n[Step 4] Generate: 生成回答...")
        
        # 构建sources用于展示
        state.sources = self._build_sources(state.search_results)
        
        print(f"\n{'='*60}")
        print(f"【ReAct Agent】处理完成")
        print(f"  总耗时: {(datetime.now() - state.start_time).total_seconds():.2f}s")
        print(f"{'='*60}")
        
        return state
    
    def _analyze_needs_search(self, question: str, search_enabled: bool) -> bool:
        """
        分析是否需要搜索
        
        Args:
            question: 用户问题
            search_enabled: 是否启用搜索
            
        Returns:
            是否需要搜索
        """
        if not search_enabled:
            return False
        
        # 简单启发式：检查是否包含医疗相关关键词
        medical_keywords = [
            "病", "症", "药", "治疗", "医院", "医生", "检查", "手术",
            "感冒", "发烧", "咳嗽", "疼痛", "血压", "血糖", "血脂",
            "心脏", "肝", "肾", "胃", "肺", "脑", "癌症", "糖尿病",
            "高血压", "新冠", "疫苗", "过敏", "炎症", "感染",
            "disease", "symptom", "treatment", "medicine", "doctor"
        ]
        
        question_lower = question.lower()
        needs_search = any(keyword in question_lower for keyword in medical_keywords)
        
        return needs_search
    
    async def _extract_keywords_by_llm(
        self,
        conversation_history: Optional[List[Dict]] = None,
        current_question: str = ""
    ) -> str:
        """
        使用LLM从对话上下文中提取医学关键词
        
        Args:
            conversation_history: 对话历史（最近3轮）
            current_question: 当前用户问题
            
        Returns:
            提取的关键词
        """
        print(f"\n    【LLM关键词提取】开始")
        print(f"      当前问题: {current_question[:50]}...")
        
        try:
            # 构建上下文文本
            context_parts = []
            if conversation_history:
                # 取最近3轮对话（6条消息）
                recent_messages = conversation_history[-6:] if len(conversation_history) >= 6 else conversation_history
                for msg in recent_messages:
                    role = msg.get('role', 'user')
                    content = msg.get('content', '')
                    if role == 'user':
                        context_parts.append(f"用户: {content}")
                    else:
                        # AI回复截断，避免过长
                        context_parts.append(f"AI: {content[:100]}...")
            
            context_str = "\n".join(context_parts) if context_parts else "无历史对话"
            
            system_prompt = """你是一个医学关键词提取专家。你的任务是从对话上下文中提取用于医疗搜索的核心关键词。

要求：
1. 提取核心医学实体：疾病名称、症状、药物名称、检查项目、治疗方式等
2. 结合上下文理解用户的真实意图，不要只看最后一条消息
3. 去除无关的修饰词、疑问词、语气词
4. 保留关键的时间、程度等限定词（如"急性"、"慢性"、"严重"等）
5. 输出3-5个关键词，用空格分隔
6. 只输出关键词，不要输出其他内容

示例：
对话：
用户: 我最近总是头痛
AI: 头痛可能由多种原因引起...
用户: 应该吃什么药？

关键词: 头痛 治疗 药物"""

            user_message = f"""对话上下文：
{context_str}

请提取关键词："""

            print(f"      调用LLM提取关键词...")
            keywords = await llm_service.simple_chat_completion(
                system_prompt=system_prompt,
                user_message=user_message,
                temperature=0.3,
                max_tokens=100
            )
            
            if keywords:
                print(f"      ✅ 提取成功: {keywords}")
                return keywords
            else:
                print(f"      ⚠️ LLM返回空结果，回退到规则提取")
                return self._extract_search_query(current_question)
                
        except Exception as e:
            print(f"      ❌ LLM提取失败: {str(e)}")
            print(f"      回退到规则提取")
            return self._extract_search_query(current_question)
    
    async def _analyze_needs_search_by_llm(
        self,
        conversation_history: Optional[List[Dict]] = None,
        current_question: str = "",
        search_enabled: bool = False
    ) -> bool:
        """
        使用LLM判断是否需要联网搜索
        
        Args:
            conversation_history: 对话历史
            current_question: 当前用户问题
            search_enabled: 是否启用搜索功能
            
        Returns:
            是否需要搜索
        """
        if not search_enabled:
            print(f"\n    【搜索判断】搜索功能未启用")
            return False
        
        print(f"\n    【LLM搜索判断】开始")
        print(f"      当前问题: {current_question[:50]}...")
        
        try:
            # 构建上下文
            context_parts = []
            if conversation_history:
                recent_messages = conversation_history[-4:] if len(conversation_history) >= 4 else conversation_history
                for msg in recent_messages:
                    role = msg.get('role', 'user')
                    content = msg.get('content', '')
                    if role == 'user':
                        context_parts.append(f"用户: {content}")
            
            context_str = "\n".join(context_parts) if context_parts else "无历史对话"
            
            system_prompt = """你是一个医疗搜索判断专家。你的任务是判断用户的问题是否需要联网搜索最新的医疗信息。

**重要原则**：
- 必须结合对话上下文理解用户的真实意图
- 涉及用药、治疗建议的问题应优先搜索，确保安全性和准确性
- 不确定时，倾向于搜索以获取权威信息

判断标准：

1. **需要搜索的情况**：
   - 涉及药物治疗的问题（是否需要吃药、吃什么药、药物副作用等）
   - 涉及最新医疗资讯（新药上市、最新治疗方案、疫情动态）
   - 需要权威来源验证的医学建议
   - 时效性强的问题（当前流行病、最新指南）
   - 具体的诊断或治疗建议
   - 结合上下文才能理解的复杂问题

2. **不需要搜索的情况**：
   - 纯粹的医学常识科普（如"什么是高血压"）
   - 一般性的健康生活方式建议（如"如何预防感冒"）
   - 明确的科普性问题，不涉及具体治疗

回答要求：
- 只回答"是"或"否"
- 不要输出其他内容"""

            user_message = f"""对话上下文：
{context_str}

当前问题：{current_question}

是否需要联网搜索？"""

            print(f"      调用LLM判断...")
            answer = await llm_service.simple_chat_completion(
                system_prompt=system_prompt,
                user_message=user_message,
                temperature=0.1,
                max_tokens=10
            )
            
            needs_search = answer.strip() == "是"
            print(f"      ✅ 判断结果: {'需要搜索' if needs_search else '不需要搜索'}")
            return needs_search
            
        except Exception as e:
            print(f"      ❌ LLM判断失败: {str(e)}")
            print(f"      回退到规则判断")
            return self._analyze_needs_search(current_question, search_enabled)
    
    def _extract_search_query(self, question: str) -> str:
        """
        从问题中提取搜索关键词
        
        Args:
            question: 用户问题
            
        Returns:
            搜索关键词
        """
        # 简单实现：去除常见疑问词和标点，保留核心内容
        # 实际项目中可以使用LLM进行关键词提取
        
        # 去除常见前缀
        prefixes = ["请问", "我想知道", "什么是", "怎么", "如何", "为什么", "是否"]
        query = question
        for prefix in prefixes:
            if query.startswith(prefix):
                query = query[len(prefix):]
        
        # 去除标点
        punctuation = "？?。，,!！."
        for p in punctuation:
            query = query.replace(p, " ")
        
        # 限制长度
        query = query.strip()[:50]
        
        return query if query else question[:50]
    
    async def _retrieve_dify(self, query: str) -> List[Dict]:
        """
        检索Dify知识库
        
        Args:
            query: 查询关键词
            
        Returns:
            检索结果列表
        """
        try:
            results = await self.dify_service.retrieve_knowledge(
                query=query,
                top_k=3,
                score_threshold=0.5
            )
            return results
        except Exception as e:
            print(f"  Dify检索失败: {e}")
            return []
    
    async def _execute_search(self, query: str) -> Dict:
        """
        执行SerpAPI搜索
        
        Args:
            query: 搜索查询
            
        Returns:
            搜索结果
        """
        return await self.search_tool.search(
            query=query,
            num_results=5
        )
    
    async def _empty_search_result(self) -> Dict:
        """返回空搜索结果"""
        return {
            "success": False,
            "results": [],
            "query": "",
            "error": "搜索未启用"
        }
    
    def _build_sources(self, search_results: List[SearchResult]) -> List[Dict]:
        """
        构建来源列表
        
        Args:
            search_results: 搜索结果
            
        Returns:
            来源列表
        """
        sources = []
        for result in search_results:
            sources.append({
                "title": result.title,
                "link": result.link,
                "source": result.source,
                "snippet": result.snippet
            })
        return sources
    
    def get_sources_summary(self, state: AgentState) -> str:
        """
        获取来源摘要
        
        Args:
            state: Agent状态
            
        Returns:
            来源摘要文本
        """
        if not state.search_success or not state.search_results:
            return ""
        
        return self.search_tool.get_sources_summary(state.search_results)
    
    def format_sources_for_display(self, state: AgentState) -> str:
        """
        格式化来源用于展示
        
        Args:
            state: Agent状态
            
        Returns:
            格式化的来源文本
        """
        if not state.sources:
            return ""
        
        lines = []
        for idx, source in enumerate(state.sources, 1):
            lines.append(f"{idx}. [{source['source']}] {source['title']}")
            lines.append(f"   {source['link']}")
        
        return "\n".join(lines)


# 导入asyncio用于并行执行
import asyncio

# 全局Agent实例
react_agent = ReActAgent()
