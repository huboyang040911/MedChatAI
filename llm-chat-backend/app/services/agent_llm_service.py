"""
增强版LLM服务
集成ReAct Agent的智能搜索功能
"""
from typing import List, Dict, Optional, AsyncGenerator, Any
import time
import asyncio
import json

from app.models.message import Message
from app.services.llm_service import llm_service
from app.services.dify_service import DifyKnowledgeService
from app.services.agent.react_agent import react_agent, AgentState
from app.services.agent.fusion.fusion_engine import fusion_engine, FusionResult


class AgentLLMService:
    """
    集成Agent的LLM服务
    在原有LLM服务基础上增加智能搜索和融合能力
    """
    
    def __init__(self):
        self.dify_service = DifyKnowledgeService()
    
    async def chat_with_agent(
        self,
        messages: List[Message],
        user_profile: Optional[Dict[str, Any]] = None,
        search_enabled: bool = False,
        temperature: float = 0.7
    ) -> Dict[str, Any]:
        """
        带Agent的聊天（非流式）
        
        Args:
            messages: 历史消息列表
            user_profile: 用户个人信息
            search_enabled: 是否启用搜索
            temperature: 温度参数
            
        Returns:
            {
                "content": str,  # 最终回答内容
                "has_search": bool,  # 是否使用了搜索
                "sources": List[Dict],  # 来源列表
                "sources_summary": str,  # 来源摘要
                "search_metadata": Dict  # 搜索元数据
            }
        """
        start_time = time.time()
        
        # 获取最后一条用户消息
        last_message = messages[-1] if messages else None
        if not last_message or last_message.role != "user":
            return {
                "content": "无法获取用户问题",
                "has_search": False,
                "sources": [],
                "sources_summary": "",
                "search_metadata": {"error": "无效的消息列表"}
            }
        
        question = last_message.content
        
        print(f"\n{'='*60}")
        print(f"【AgentLLMService】开始处理")
        print(f"  问题: {question[:50]}...")
        print(f"  搜索启用: {search_enabled}")
        print(f"{'='*60}")
        
        # Step 1: 执行ReAct Agent流程
        print("\n[Step 1] 执行ReAct Agent...")
        agent_start = time.time()
        
        # 将Message对象列表转换为字典列表，用于传递给Agent
        conversation_history = [
            {"role": msg.role, "content": msg.content}
            for msg in messages
        ]
        
        agent_state = await react_agent.run(
            question=question,
            user_profile=user_profile,
            search_enabled=search_enabled,
            conversation_history=conversation_history
        )
        
        agent_time = time.time() - agent_start
        print(f"  Agent耗时: {agent_time:.2f}s")
        
        # Step 2: 构建系统提示词
        print("\n[Step 2] 构建系统提示词...")
        system_prompt = await self._build_system_prompt(
            question=question,
            user_profile=user_profile,
            dify_results=agent_state.dify_results
        )
        
        # Step 3: 调用LLM生成回答
        print("\n[Step 3] 调用LLM生成回答...")
        llm_start = time.time()
        
        # 如果需要搜索，使用增强的Prompt
        if agent_state.search_success and agent_state.search_results:
            system_prompt = fusion_engine.enhance_prompt_with_search(
                system_prompt,
                agent_state.search_results
            )
        
        llm_answer = await llm_service.chat_completion_with_system_prompt(
            messages=messages,
            system_prompt=system_prompt,
            temperature=temperature
        )
        
        llm_time = time.time() - llm_start
        print(f"  LLM耗时: {llm_time:.2f}s")
        
        # Step 4: 融合回答
        print("\n[Step 4] 融合回答...")
        fusion_result = fusion_engine.fuse(llm_answer, agent_state)
        
        total_time = time.time() - start_time
        print(f"\n{'='*60}")
        print(f"【AgentLLMService】处理完成")
        print(f"  总耗时: {total_time:.2f}s")
        print(f"  使用搜索: {fusion_result.has_search}")
        print(f"{'='*60}")
        
        return {
            "content": fusion_result.answer,
            "has_search": fusion_result.has_search,
            "sources": fusion_result.sources,
            "sources_summary": fusion_result.sources_summary,
            "search_metadata": {
                "enabled": search_enabled,
                "success": agent_state.search_success,
                "query": agent_state.search_query,
                "result_count": len(agent_state.search_results),
                "agent_time": agent_time,
                "llm_time": llm_time,
                "total_time": total_time
            }
        }
    
    async def chat_with_agent_stream(
        self,
        messages: List[Message],
        user_profile: Optional[Dict[str, Any]] = None,
        search_enabled: bool = False,
        temperature: float = 0.7
    ) -> AsyncGenerator[str, None]:
        """
        带Agent的聊天（流式）
        
        流式输出格式：
        - 首先输出搜索状态（JSON格式，type=search_status）
        - 然后输出LLM生成的内容（纯文本）
        - 最后输出来源信息（JSON格式，type=sources）
        
        Args:
            messages: 历史消息列表
            user_profile: 用户个人信息
            search_enabled: 是否启用搜索
            temperature: 温度参数
        """
        start_time = time.time()
        
        # 获取最后一条用户消息
        last_message = messages[-1] if messages else None
        if not last_message or last_message.role != "user":
            yield "无法获取用户问题"
            return
        
        question = last_message.content
        
        print(f"\n{'='*60}")
        print(f"【AgentLLMService Stream】开始处理")
        print(f"  问题: {question[:50]}...")
        print(f"  搜索启用: {search_enabled}")
        print(f"{'='*60}")
        
        # Step 1: 执行ReAct Agent流程（先执行完，获取搜索结果）
        print("\n[Step 1] 执行ReAct Agent...")
        agent_start = time.time()
        
        # 将Message对象列表转换为字典列表，用于传递给Agent
        conversation_history = [
            {"role": msg.role, "content": msg.content}
            for msg in messages
        ]
        
        # 发送搜索状态
        if search_enabled:
            search_status = {
                "type": "search_status",
                "status": "searching",
                "message": "正在分析问题并搜索权威医疗资料..."
            }
            yield json.dumps(search_status, ensure_ascii=False) + "\n"
        
        agent_state = await react_agent.run(
            question=question,
            user_profile=user_profile,
            search_enabled=search_enabled,
            conversation_history=conversation_history
        )
        
        agent_time = time.time() - agent_start
        print(f"  Agent耗时: {agent_time:.2f}s")
        
        # 发送搜索完成状态
        if search_enabled:
            search_status = {
                "type": "search_status",
                "status": "completed" if agent_state.search_success else "failed",
                "message": f"搜索完成，获取{len(agent_state.search_results)}条结果" if agent_state.search_success else "搜索失败，使用知识库回答",
                "result_count": len(agent_state.search_results)
            }
            yield json.dumps(search_status, ensure_ascii=False) + "\n"
        
        # Step 2: 构建系统提示词
        print("\n[Step 2] 构建系统提示词...")
        system_prompt = await self._build_system_prompt(
            question=question,
            user_profile=user_profile,
            dify_results=agent_state.dify_results
        )
        
        # 如果需要搜索，使用增强的Prompt
        if agent_state.search_success and agent_state.search_results:
            system_prompt = fusion_engine.enhance_prompt_with_search(
                system_prompt,
                agent_state.search_results
            )
        
        # Step 3: 流式调用LLM
        print("\n[Step 3] 流式调用LLM...")
        
        full_answer = ""
        async for token in llm_service.chat_completion_stream_with_system_prompt(
            messages=messages,
            system_prompt=system_prompt,
            temperature=temperature
        ):
            full_answer += token
            yield token
        
        llm_time = time.time() - start_time - agent_time
        print(f"  LLM耗时: {llm_time:.2f}s")
        
        # Step 4: 融合并添加来源信息
        print("\n[Step 4] 融合回答并添加来源...")
        fusion_result = fusion_engine.fuse(full_answer, agent_state)
        
        # 如果使用了搜索，在流末尾添加来源信息
        if fusion_result.has_search:
            # 发送来源信息（JSON格式）
            sources_info = {
                "type": "sources",
                "has_search": True,
                "sources_summary": fusion_result.sources_summary,
                "sources": fusion_result.sources
            }
            yield json.dumps(sources_info, ensure_ascii=False)
        
        total_time = time.time() - start_time
        print(f"\n{'='*60}")
        print(f"【AgentLLMService Stream】处理完成")
        print(f"  总耗时: {total_time:.2f}s")
        print(f"  使用搜索: {fusion_result.has_search}")
        print(f"{'='*60}")
    
    async def _build_system_prompt(
        self,
        question: str,
        user_profile: Optional[Dict[str, Any]] = None,
        dify_results: Optional[List[Dict]] = None
    ) -> str:
        """
        构建系统提示词
        
        Args:
            question: 用户问题
            user_profile: 用户个人信息
            dify_results: Dify知识库检索结果
            
        Returns:
            系统提示词
        """
        # 基础系统提示词
        base_prompt = """你是一位专业的医疗AI助手，为用户提供准确、权威的医疗健康信息。

【角色定位】
- 你是用户的医疗健康顾问，提供专业的健康建议
- 你的回答基于医学知识和权威医疗资料
- 你始终保持客观、谨慎、专业的态度

【回答原则】
1. 准确性：提供准确的医学信息，不确定时明确告知
2. 安全性：强调严重症状需及时就医，不延误治疗
3. 个性化：结合用户的年龄、性别、病史提供针对性建议
4. 易懂性：用通俗易懂的语言解释医学概念
5. 全面性：从预防、治疗、康复等多角度提供建议

【限制说明】
- 你不能替代专业医生的诊断和治疗
- 你不提供具体的处方药用法用量
- 遇到紧急情况，你必须建议立即就医
- 对于复杂疾病，你建议咨询专科医生

【输出格式】
- 结构清晰，使用段落和列表
- 重要信息使用加粗标注
- 必要时使用Markdown表格对比信息
- 最后必须包含安全提示"""
        
        # 添加用户个人信息
        profile_section = ""
        if user_profile:
            profile_parts = []
            if user_profile.get('age'):
                profile_parts.append(f"年龄：{user_profile['age']}岁")
            if user_profile.get('gender'):
                profile_parts.append(f"性别：{user_profile['gender']}")
            if user_profile.get('pmh'):
                profile_parts.append(f"既往病史：{user_profile['pmh']}")
            
            if profile_parts:
                profile_section = f"\n\n【用户个人信息】\n" + "\n".join(profile_parts)
        
        # 添加Dify知识库检索结果
        knowledge_section = ""
        if dify_results:
            knowledge_parts = []
            for idx, result in enumerate(dify_results[:3], 1):
                content = result.get('content', '')
                if content:
                    knowledge_parts.append(f"[{idx}] {content[:300]}...")
            
            if knowledge_parts:
                knowledge_section = f"\n\n【相关医学知识】\n" + "\n\n".join(knowledge_parts)
        
        # 组合完整提示词
        full_prompt = base_prompt + profile_section + knowledge_section
        
        return full_prompt


# 导入json用于流式输出
import json

# 全局服务实例
agent_llm_service = AgentLLMService()
