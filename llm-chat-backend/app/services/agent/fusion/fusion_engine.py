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
            agent_state: Agent状态（包含搜索结果和Dify检索结果）
            
        Returns:
            FusionResult: 融合结果
        """
        question = agent_state.question
        search_results = agent_state.search_results
        search_success = agent_state.search_success
        dify_results = agent_state.dify_results
        
        # 合并所有来源
        all_sources = []
        
        # 1. 添加Dify知识库来源
        if dify_results:
            for idx, result in enumerate(dify_results, 1):
                dify_source = {
                    "title": result.get("name", "知识库文档"),
                    "link": "#",  # Dify文档没有外部链接
                    "source": "知识库",
                    "snippet": result.get("content", "")[:150] + "..." if len(result.get("content", "")) > 150 else result.get("content", ""),
                    "type": "knowledge_base",  # 标记为知识库来源
                    "score": result.get("score", 0)
                }
                all_sources.append(dify_source)
        
        # 2. 添加搜索来源
        if search_success and search_results:
            for result in search_results:
                if hasattr(result, 'title'):
                    search_source = {
                        "title": result.title,
                        "link": result.link,
                        "source": result.source,
                        "snippet": result.snippet,
                        "type": "web_search"  # 标记为网络搜索来源
                    }
                elif isinstance(result, dict):
                    search_source = {
                        "title": result.get("title", ""),
                        "link": result.get("link", ""),
                        "source": result.get("source", ""),
                        "snippet": result.get("snippet", ""),
                        "type": "web_search"
                    }
                else:
                    continue
                all_sources.append(search_source)
        
        # 如果没有任何来源，直接返回LLM回答
        if not all_sources:
            return FusionResult(
                answer=llm_answer,
                has_search=False,
                sources_summary="",
                sources=[]
            )
        
        # 构建来源摘要
        sources_summary = self._build_sources_summary(all_sources)
        
        # 构建引用链接部分
        sources_section = self._build_sources_section(all_sources)
        
        # 融合回答
        # 策略：LLM回答为主，添加来源引用
        fused_answer = self._fuse_answer(
            llm_answer=llm_answer,
            sources_summary=sources_summary,
            sources_section=sources_section,
            all_sources=all_sources
        )
        
        return FusionResult(
            answer=fused_answer,
            has_search=True,
            sources_summary=sources_summary,
            sources=all_sources
        )
    
    def _build_sources_summary(self, all_sources: List[Any]) -> str:
        """
        构建来源摘要
        
        Args:
            all_sources: 所有来源（包括知识库和网络搜索）
            
        Returns:
            来源摘要文本
        """
        if not all_sources:
            return ""
        
        # 提取来源名称并去重
        sources = []
        for result in all_sources:
            if isinstance(result, dict):
                sources.append(result.get('source', '未知来源'))
        
        unique_sources = list(dict.fromkeys(sources))  # 保持顺序去重
        
        if len(unique_sources) == 1:
            return unique_sources[0]
        elif len(unique_sources) == 2:
            return f"{unique_sources[0]}和{unique_sources[1]}"
        else:
            return f"{unique_sources[0]}、{unique_sources[1]}等{len(unique_sources)}个来源"
    
    def _build_sources_section(self, all_sources: List[Any]) -> str:
        """
        构建引用链接部分
        
        Args:
            all_sources: 所有来源（包括知识库和网络搜索）
            
        Returns:
            格式化的引用文本
        """
        if not all_sources:
            return ""
        
        lines = ["\n---", "📚 参考来源："]
        
        for idx, result in enumerate(all_sources, 1):
            if isinstance(result, dict):
                title = result.get('title', '未知标题')
                link = result.get('link', '')
                source = result.get('source', '未知来源')
                source_type = result.get('type', 'web_search')
            else:
                continue
            
            # 知识库来源特殊标记
            if source_type == 'knowledge_base':
                lines.append(f"{idx}. 📄 [{source}] {title}")
            else:
                lines.append(f"{idx}. [{source}] {title}")
            
            if link and link != "#":
                lines.append(f"   {link}")
        
        lines.append("\n💡 本回答由AI结合医疗知识库及权威医学资料综合分析生成，仅供参考，不构成医疗建议。如有不适请及时就医。")
        
        return "\n".join(lines)
    
    def _fuse_answer(
        self,
        llm_answer: str,
        sources_summary: str,
        sources_section: str,
        all_sources: List[Any]
    ) -> str:
        """
        融合回答
        
        Args:
            llm_answer: LLM回答
            sources_summary: 来源摘要
            sources_section: 来源引用部分
            all_sources: 所有来源
            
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
