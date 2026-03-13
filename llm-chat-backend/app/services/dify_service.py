"""
Dify 知识库服务
文档: https://docs.dify.ai/guides/knowledge-base/retrieval
"""
import httpx
from typing import Optional, List, Dict, Any
from app.core.config import settings


class DifyKnowledgeService:
    """Dify 知识库检索服务封装"""
    
    def __init__(self):
        self.api_key = settings.DIFY_API_KEY
        self.dataset_id = settings.DIFY_DATASET_ID
        self.api_base = settings.DIFY_API_BASE
        
        print(f"【Dify 服务初始化】")
        print(f"  API Base: {self.api_base}")
        print(f"  Dataset ID: {self.dataset_id}")
        print(f"  API Key: {self.api_key[:10]}..." if self.api_key else "  API Key: 未配置")
        
        if not self.api_key or self.api_key == "your-dify-api-key":
            print("  ⚠️ 警告: Dify API Key 未配置")
        if not self.dataset_id or self.dataset_id == "your-dify-dataset-id":
            print("  ⚠️ 警告: Dify Dataset ID 未配置")
    
    async def retrieve_knowledge(
        self, 
        query: str, 
        top_k: int = 2, 
        score_threshold: float = 0.5
    ) -> List[Dict[str, Any]]:
        """
        从 Dify 知识库检索相关内容
        
        Args:
            query: 查询内容
            top_k: 返回结果数量
            score_threshold: 相似度阈值
            
        Returns:
            检索结果列表，每个结果包含 document_id, content, name, score
        """
        print(f"\n【Dify 知识库检索】")
        print(f"  查询内容: {query}")
        print(f"  Top K: {top_k}")
        print(f"  相似度阈值: {score_threshold}")
        
        if not self.api_key or not self.dataset_id:
            print("  ⚠️ Dify 未配置，跳过检索")
            return []
        
        try:
            url = f"{self.api_base}/datasets/{self.dataset_id}/retrieve"
            
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "query": query,
                "retrieval_model": {
                    "search_method": "hybrid_search",
                    "reranking_enable": False,
                    "top_k": top_k,
                    "score_threshold_enabled": True,
                    "score_threshold": score_threshold
                }
            }
            
            print(f"  请求 URL: {url}")
            print(f"  请求参数: {payload}")
            
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    url,
                    headers=headers,
                    json=payload,
                    timeout=30.0
                )
                
                print(f"  响应状态码: {response.status_code}")
                
                if response.status_code != 200:
                    print(f"  ❌ 请求失败: {response.text}")
                    return []
                
                result = response.json()
                print(f"  响应内容: {result}")
                
                # 解析检索结果
                records = result.get("records", [])
                print(f"  检索到 {len(records)} 条记录")
                
                # 格式化结果
                formatted_results = []
                for idx, record in enumerate(records, 1):
                    segment = record.get("segment", {})
                    document = segment.get("document", {})
                    
                    formatted_record = {
                        "document_id": segment.get("document_id"),
                        "content": segment.get("content"),
                        "name": document.get("name"),
                        "score": record.get("score", 0)
                    }
                    
                    print(f"  结果 {idx}:")
                    print(f"    文档: {formatted_record['name']}")
                    print(f"    ID: {formatted_record['document_id']}")
                    print(f"    相似度: {formatted_record['score']:.4f}")
                    print(f"    内容: {formatted_record['content'][:100]}...")
                    
                    formatted_results.append(formatted_record)
                
                print(f"  ✅ 成功检索到 {len(formatted_results)} 条有效结果")
                return formatted_results
                
        except Exception as e:
            print(f"  ❌ 检索异常: {str(e)}")
            import traceback
            traceback.print_exc()
            return []
    
    def format_knowledge_for_prompt(self, records: List[Dict[str, Any]]) -> str:
        """
        将检索结果格式化为提示词
        
        Args:
            records: 检索结果列表
            
        Returns:
            格式化后的知识库文本
        """
        if not records:
            return ""
        
        formatted_text = "【知识库参考】\n"
        
        for idx, record in enumerate(records, 1):
            formatted_text += f"\n{idx}. 📄 《{record['name']}》(来源ID: {record['document_id']})\n"
            formatted_text += f"   相关内容: {record['content']}\n"
            formatted_text += f"   相似度: {record['score']:.2f}\n"
        
        formatted_text += "\n【引用要求】\n"
        formatted_text += "- 回答时请明确标注信息来源，例如：'根据《文档名》的记载...'\n"
        formatted_text += "- 如果多个来源信息冲突，请说明并给出综合建议\n"
        
        return formatted_text


# 全局 Dify 服务实例
dify_service = DifyKnowledgeService()
