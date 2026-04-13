"""
SerpAPI搜索工具
用于搜索权威医疗网站获取最新信息
"""
import httpx
from typing import List, Dict, Optional, Any
from dataclasses import dataclass
from app.core.config import settings
import asyncio


@dataclass
class SearchResult:
    """搜索结果数据类"""
    title: str
    link: str
    snippet: str
    source: str  # 来源网站名称
    displayed_link: str
    position: int


class SearchTool:
    """
    医疗领域搜索工具
    使用SerpAPI搜索权威医疗网站
    """
    
    # 权威医疗网站域名限定
    MEDICAL_SITES = [
        "who.int",           # 世界卫生组织
        "mayoclinic.org",    # 梅奥诊所
        "webmd.com",         # WebMD
        "gov.cn",            # 中国政府网/卫健委
        "nih.gov",           # 美国国立卫生研究院
        "nhs.uk",            # 英国国家医疗服务体系
        "cdc.gov",           # 美国疾控中心
        "medlineplus.gov",   # MedlinePlus
    ]
    
    def __init__(self):
        self.api_key = settings.SERPAPI_KEY
        self.base_url = "https://serpapi.com/search"
        self.timeout = 10.0
        
    def _build_medical_query(self, query: str) -> str:
        """
        构建医疗领域限定搜索查询
        
        Args:
            query: 用户查询关键词
            
        Returns:
            带网站限定的搜索查询
        """
        # 构建site限定
        site_restrictions = " OR ".join([f"site:{site}" for site in self.MEDICAL_SITES])
        return f"{query} ({site_restrictions})"
    
    async def search(
        self, 
        query: str, 
        num_results: int = 5,
        language: str = "zh-CN"
    ) -> Dict[str, Any]:
        """
        执行医疗领域搜索
        
        Args:
            query: 搜索查询
            num_results: 返回结果数量
            language: 搜索语言
            
        Returns:
            {
                "success": bool,
                "results": List[SearchResult],
                "query": str,
                "error": Optional[str]
            }
        """
        # 检查API Key
        if not self.api_key or self.api_key == "your-serpapi-key":
            return {
                "success": False,
                "results": [],
                "query": query,
                "error": "SerpAPI Key未配置"
            }
        
        # 构建医疗限定查询
        medical_query = self._build_medical_query(query)
        
        params = {
            "engine": "google",
            "q": medical_query,
            "api_key": self.api_key,
            "num": num_results,
            "hl": language,
            "safe": "active",
            "gl": "cn"  # 地理位置中国
        }
        
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                print(f"\n【SerpAPI搜索】查询: {query}")
                print(f"  完整查询: {medical_query}")
                
                response = await client.get(self.base_url, params=params)
                response.raise_for_status()
                
                data = response.json()
                
                # 解析搜索结果
                organic_results = data.get("organic_results", [])
                
                results = []
                for idx, item in enumerate(organic_results[:num_results], 1):
                    result = SearchResult(
                        title=item.get("title", ""),
                        link=item.get("link", ""),
                        snippet=item.get("snippet", ""),
                        source=self._extract_source(item.get("displayed_link", "")),
                        displayed_link=item.get("displayed_link", ""),
                        position=idx
                    )
                    results.append(result)
                
                print(f"  获取到 {len(results)} 条结果")
                
                return {
                    "success": True,
                    "results": results,
                    "query": query,
                    "error": None
                }
                
        except httpx.TimeoutException:
            error_msg = "搜索请求超时"
            print(f"  ❌ {error_msg}")
            return {
                "success": False,
                "results": [],
                "query": query,
                "error": error_msg
            }
            
        except httpx.HTTPError as e:
            error_msg = f"搜索请求失败: {str(e)}"
            print(f"  ❌ {error_msg}")
            return {
                "success": False,
                "results": [],
                "query": query,
                "error": error_msg
            }
            
        except Exception as e:
            error_msg = f"搜索异常: {str(e)}"
            print(f"  ❌ {error_msg}")
            return {
                "success": False,
                "results": [],
                "query": query,
                "error": error_msg
            }
    
    def _extract_source(self, displayed_link: str) -> str:
        """
        从显示链接中提取来源名称
        
        Args:
            displayed_link: 显示的链接
            
        Returns:
            来源网站名称
        """
        domain_map = {
            "who.int": "世界卫生组织(WHO)",
            "mayoclinic.org": "梅奥诊所(Mayo Clinic)",
            "webmd.com": "WebMD",
            "gov.cn": "中国政府网",
            "nhc.gov.cn": "国家卫健委",
            "nih.gov": "美国国立卫生研究院(NIH)",
            "nhs.uk": "英国国家医疗服务体系(NHS)",
            "cdc.gov": "美国疾控中心(CDC)",
            "medlineplus.gov": "MedlinePlus",
        }
        
        displayed_lower = displayed_link.lower()
        for domain, name in domain_map.items():
            if domain in displayed_lower:
                return name
        
        # 默认返回域名
        return displayed_link.split("/")[0] if "/" in displayed_link else displayed_link
    
    def format_results_for_prompt(self, results: List[SearchResult]) -> str:
        """
        将搜索结果格式化为Prompt可用的文本
        
        Args:
            results: 搜索结果列表
            
        Returns:
            格式化后的文本
        """
        if not results:
            return "未找到相关搜索结果。"
        
        formatted = []
        for result in results:
            formatted.append(
                f"[{result.position}] {result.title}\n"
                f"来源: {result.source}\n"
                f"摘要: {result.snippet}\n"
                f"链接: {result.link}\n"
            )
        
        return "\n".join(formatted)
    
    def get_sources_summary(self, results: List[SearchResult]) -> str:
        """
        获取来源摘要（用于展示）
        
        Args:
            results: 搜索结果列表
            
        Returns:
            来源摘要文本
        """
        if not results:
            return ""
        
        sources = list(set([r.source for r in results]))
        if len(sources) == 1:
            return sources[0]
        elif len(sources) == 2:
            return f"{sources[0]}和{sources[1]}"
        else:
            return f"{sources[0]}、{sources[1]}等{len(sources)}个权威来源"


# 全局搜索工具实例
search_tool = SearchTool()
