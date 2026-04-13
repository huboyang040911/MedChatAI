"""
信息融合引擎
融合LLM回答、Dify知识库和搜索结果，生成综合回答
"""
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
import json

from app.services.agent.react_agent import AgentState


@dataclass
class FusionResult:
    """融合结果"""
    answer: str  # 最终回答
    has_search: bool  # 是否使用了搜索
    sources_summary: str  # 来源摘要
    sources: List[Dict]  # 详细来源列表


class FusionEngine:
    """
    信息融合引擎
    策略：以LLM+Dify为主，搜索为补充参考
    """
    
    def __init__(self):
        pass
    
    def fuse(
        self,
        llm_answer: str,
        agent_state: AgentState
    ) -> FusionResult:
        """
        融合信息生成最终回答
        
        Args:
            llm_answer: LLM生成的回答（基于Dify知识库）
            agent_state: Agent状态（包含搜索结果）
            
        Returns:
            FusionResult: 融合结果
        """
        question = agent_state.question
        search_results = agent_state.search_results
        search_success = agent_state.search_success
        
        # 如果没有搜索结果或搜索失败，直接返回LLM回答
        if not search_success or not search_results:
            return FusionResult(
                answer=llm_answer,
                has_search=False,
                sources_summary="",
                sources=[]
            )
        
        # 构建来源摘要
        sources_summary = self._build_sources_summary(search_results)
        
        # 构建引用链接部分
        sources_section = self._build_sources_section(search_results)
        
        # 融合回答
        # 策略：LLM回答为主，添加来源引用
        fused_answer = self._fuse_answer(
            llm_answer=llm_answer,
            sources_summary=sources_summary,
            sources_section=sources_section,
            search_results=search_results
        )
        
        return FusionResult(
            answer=fused_answer,
            has_search=True,
            sources_summary=sources_summary,
            sources=agent_state.sources
        )
    
    def _build_sources_summary(self, search_results: List[Any]) -> str:
        """
        构建来源摘要
        
        Args:
            search_results: 搜索结果
            
        Returns:
            来源摘要文本
        """
        if not search_results:
            return ""
        
        # 提取来源名称并去重
        sources = []
        for result in search_results:
            if hasattr(result, 'source'):
                sources.append(result.source)
            elif isinstance(result, dict):
                sources.append(result.get('source', '未知来源'))
        
        unique_sources = list(dict.fromkeys(sources))  # 保持顺序去重
        
        if len(unique_sources) == 1:
            return unique_sources[0]
        elif len(unique_sources) == 2:
            return f"{unique_sources[0]}和{unique_sources[1]}"
        else:
            return f"{unique_sources[0]}、{unique_sources[1]}等{len(unique_sources)}个权威来源"
    
    def _build_sources_section(self, search_results: List[Any]) -> str:
        """
        构建引用链接部分
        
        Args:
            search_results: 搜索结果
            
        Returns:
            格式化的引用文本
        """
        if not search_results:
            return ""
        
        lines = ["\n---", "📚 参考来源："]
        
        for idx, result in enumerate(search_results, 1):
            if hasattr(result, 'title') and hasattr(result, 'link'):
                title = result.title
                link = result.link
                source = result.source
            elif isinstance(result, dict):
                title = result.get('title', '未知标题')
                link = result.get('link', '')
                source = result.get('source', '未知来源')
            else:
                continue
            
            lines.append(f"{idx}. [{source}] {title}")
            lines.append(f"   {link}")
        
        lines.append("\n💡 本回答由AI结合医疗知识库及权威医学资料综合分析生成，仅供参考，不构成医疗建议。如有不适请及时就医。")
        
        return "\n".join(lines)
    
    def _fuse_answer(
        self,
        llm_answer: str,
        sources_summary: str,
        sources_section: str,
        search_results: List[Any]
    ) -> str:
        """
        融合回答
        
        Args:
            llm_answer: LLM回答
            sources_summary: 来源摘要
            sources_section: 来源引用部分
            search_results: 搜索结果
            
        Returns:
            融合后的回答
        """
        # 检查LLM回答是否已包含免责声明
        has_disclaimer = "不构成医疗建议" in llm_answer or "仅供参考" in llm_answer
        
        # 构建融合回答
        parts = []
        
        # 1. 主要内容（LLM回答）
        parts.append(llm_answer.strip())
        
        # 2. 补充说明（如果有来源）
        if sources_summary:
            # 检查是否需要在回答中提及来源
            # 策略：如果LLM回答较短，添加补充说明
            if len(llm_answer) < 200:
                supplement = f"\n\n本回答参考了{sources_summary}的相关内容。"
                parts.append(supplement)
        
        # 3. 来源引用部分
        parts.append(sources_section)
        
        # 4. 如果LLM回答没有免责声明，添加一个
        if not has_disclaimer:
            parts.append("\n⚠️ 温馨提示：以上信息仅供参考，不能替代专业医生的诊断和建议。如有健康问题，请及时咨询专业医疗机构。")
        
        return "\n".join(parts)
    
    def enhance_prompt_with_search(
        self,
        base_prompt: str,
        search_results: List[Any]
    ) -> str:
        """
        使用搜索结果增强Prompt
        
        Args:
            base_prompt: 基础Prompt
            search_results: 搜索结果
            
        Returns:
            增强后的Prompt
        """
        if not search_results:
            return base_prompt
        
        # 格式化搜索结果
        search_context = self._format_search_for_prompt(search_results)
        
        enhanced_prompt = f"""{base_prompt}

【补充参考信息】
以下是从权威医疗网站搜索到的相关信息，供你参考：

{search_context}

请注意：
1. 以上搜索信息仅供参考，可能存在时效性问题
2. 请以你的专业医疗知识为主，搜索信息为辅
3. 如果搜索信息与知识库内容矛盾，以知识库为准
4. 不要直接复制搜索内容，请综合理解后回答
"""
        
        return enhanced_prompt
    
    def _format_search_for_prompt(self, search_results: List[Any]) -> str:
        """
        格式化搜索结果用于Prompt
        
        Args:
            search_results: 搜索结果
            
        Returns:
            格式化文本
        """
        if not search_results:
            return "无搜索结果"
        
        formatted = []
        for idx, result in enumerate(search_results[:3], 1):  # 只取前3条
            if hasattr(result, 'title'):
                title = result.title
                snippet = result.snippet
                source = result.source
            elif isinstance(result, dict):
                title = result.get('title', '')
                snippet = result.get('snippet', '')
                source = result.get('source', '')
            else:
                continue
            
            formatted.append(
                f"[{idx}] {title}（来源：{source}）\n"
                f"摘要：{snippet}\n"
            )
        
        return "\n".join(formatted)


# 全局融合引擎实例
fusion_engine = FusionEngine()
