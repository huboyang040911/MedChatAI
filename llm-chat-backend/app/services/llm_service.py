import httpx
from typing import List, Dict, Optional, AsyncGenerator
from app.core.config import settings
from app.models.message import Message
import json


class LLMService:
    def __init__(self):
        self.api_key = settings.KIMI_API_KEY
        self.api_base = settings.KIMI_API_BASE
        self.model = settings.KIMI_MODEL
        self.client = httpx.AsyncClient(
            base_url=self.api_base,
            headers={"Authorization": f"Bearer {self.api_key}"},
            timeout=60.0
        )
    
    def _format_messages(self, messages: List[Message]) -> List[Dict[str, str]]:
        """将数据库消息格式化为 Kimi API 格式"""
        formatted = []
        for msg in messages:
            formatted.append({
                "role": msg.role,
                "content": msg.content
            })
        return formatted
    
    async def chat_completion(
        self,
        messages: List[Message],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None
    ) -> str:
        """
        非流式对话补全
        
        Args:
            messages: 历史消息列表
            temperature: 温度参数
            max_tokens: 最大生成 token 数
            
        Returns:
            AI 回复内容
        """
        if not self.api_key:
            # 如果没有配置 API Key，返回模拟回复
            return "【模拟回复】这是一个测试回复。请在 .env 文件中配置 KIMI_API_KEY 以使用真实的 AI 回复功能。"
        
        try:
            formatted_messages = self._format_messages(messages)
            
            payload = {
                "model": self.model,
                "messages": formatted_messages,
                "temperature": temperature,
                "stream": False
            }
            
            if max_tokens:
                payload["max_tokens"] = max_tokens
            
            response = await self.client.post(
                "/chat/completions",
                json=payload
            )
            response.raise_for_status()
            
            result = response.json()
            return result["choices"][0]["message"]["content"]
            
        except httpx.HTTPError as e:
            return f"调用 Kimi API 失败: {str(e)}"
        except Exception as e:
            return f"发生错误: {str(e)}"
    
    async def chat_completion_with_system_prompt(
        self,
        messages: List[Message],
        system_prompt: str,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None
    ) -> str:
        """
        非流式对话补全（带系统提示词）
        
        Args:
            messages: 历史消息列表
            system_prompt: 系统提示词
            temperature: 温度参数
            max_tokens: 最大生成 token 数
            
        Returns:
            AI 回复内容
        """
        print(f"\n  【LLM 调用】")
        print(f"    使用模型: {self.model}")
        print(f"    消息数量: {len(messages)}")
        print(f"    系统提示词长度: {len(system_prompt)} 字符")
        
        if not self.api_key:
            print(f"    ⚠️ 未配置 API Key，返回模拟回复")
            return "【模拟回复】这是一个测试回复。请在 .env 文件中配置 KIMI_API_KEY 以使用真实的 AI 回复功能。"
        
        try:
            # 构建消息列表，第一条是系统提示词
            formatted_messages = [
                {
                    "role": "system",
                    "content": system_prompt
                }
            ]
            
            # 添加历史消息
            for msg in messages:
                formatted_messages.append({
                    "role": msg.role,
                    "content": msg.content
                })
            
            print(f"    格式化后消息数量: {len(formatted_messages)}")
            print(f"    第一条消息角色: {formatted_messages[0]['role']}")
            print(f"    最后一条消息角色: {formatted_messages[-1]['role']}")
            
            payload = {
                "model": self.model,
                "messages": formatted_messages,
                "temperature": temperature,
                "stream": False
            }
            
            if max_tokens:
                payload["max_tokens"] = max_tokens
            
            print(f"    发送请求到 Kimi API...")
            
            response = await self.client.post(
                "/chat/completions",
                json=payload
            )
            
            print(f"    响应状态码: {response.status_code}")
            
            response.raise_for_status()
            
            result = response.json()
            content = result["choices"][0]["message"]["content"]
            
            print(f"    ✅ 成功获取回复，长度: {len(content)} 字符")
            
            return content
            
        except httpx.HTTPError as e:
            print(f"    ❌ HTTP 错误: {str(e)}")
            return f"调用 Kimi API 失败: {str(e)}"
        except Exception as e:
            print(f"    ❌ 异常: {str(e)}")
            import traceback
            traceback.print_exc()
            return f"发生错误: {str(e)}"
    
    async def chat_completion_stream_with_system_prompt(
        self,
        messages: List[Message],
        system_prompt: str,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None
    ) -> AsyncGenerator[str, None]:
        """
        流式对话补全（带系统提示词）
        
        Args:
            messages: 历史消息列表
            system_prompt: 系统提示词
            temperature: 温度参数
            max_tokens: 最大生成 token 数
            
        Yields:
            逐字生成的 AI 回复内容
        """
        print(f"\n  【LLM 流式调用】")
        print(f"    使用模型: {self.model}")
        print(f"    消息数量: {len(messages)}")
        print(f"    系统提示词长度: {len(system_prompt)} 字符")
        
        if not self.api_key:
            print(f"    ⚠️ 未配置 API Key，返回模拟回复")
            yield "【模拟回复】这是一个测试回复。请在 .env 文件中配置 KIMI_API_KEY 以使用真实的 AI 回复功能。"
            return
        
        try:
            # 构建消息列表，第一条是系统提示词
            formatted_messages = [
                {
                    "role": "system",
                    "content": system_prompt
                }
            ]
            
            # 添加历史消息
            for msg in messages:
                formatted_messages.append({
                    "role": msg.role,
                    "content": msg.content
                })
            
            print(f"    格式化后消息数量: {len(formatted_messages)}")
            print(f"    第一条消息角色: {formatted_messages[0]['role']}")
            print(f"    最后一条消息角色: {formatted_messages[-1]['role']}")
            
            payload = {
                "model": self.model,
                "messages": formatted_messages,
                "temperature": temperature,
                "stream": True
            }
            
            if max_tokens:
                payload["max_tokens"] = max_tokens
            
            print(f"    发送流式请求到 Kimi API...")
            
            async with self.client.stream(
                "POST",
                "/chat/completions",
                json=payload
            ) as response:
                print(f"    响应状态码: {response.status_code}")
                response.raise_for_status()
                
                token_count = 0
                async for line in response.aiter_lines():
                    if line.startswith("data: "):
                        data = line[6:]
                        if data == "[DONE]":
                            print(f"    流式传输完成，共 {token_count} 个 token")
                            break
                        try:
                            chunk = json.loads(data)
                            delta = chunk["choices"][0]["delta"]
                            if "content" in delta:
                                token_count += 1
                                yield delta["content"]
                        except (json.JSONDecodeError, KeyError):
                            continue
                            
        except Exception as e:
            print(f"    ❌ 流式调用异常: {str(e)}")
            import traceback
            traceback.print_exc()
            yield f"发生错误: {str(e)}"
    
    async def chat_completion_stream(
        self,
        messages: List[Message],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None
    ) -> AsyncGenerator[str, None]:
        """
        流式对话补全（预留接口）
        
        Args:
            messages: 历史消息列表
            temperature: 温度参数
            max_tokens: 最大生成 token 数
            
        Yields:
            逐字生成的 AI 回复内容
        """
        if not self.api_key:
            yield "【模拟回复】这是一个测试回复。请在 .env 文件中配置 KIMI_API_KEY 以使用真实的 AI 回复功能。"
            return
        
        try:
            formatted_messages = self._format_messages(messages)
            
            payload = {
                "model": self.model,
                "messages": formatted_messages,
                "temperature": temperature,
                "stream": True
            }
            
            if max_tokens:
                payload["max_tokens"] = max_tokens
            
            async with self.client.stream(
                "POST",
                "/chat/completions",
                json=payload
            ) as response:
                response.raise_for_status()
                
                async for line in response.aiter_lines():
                    if line.startswith("data: "):
                        data = line[6:]
                        if data == "[DONE]":
                            break
                        try:
                            chunk = json.loads(data)
                            delta = chunk["choices"][0]["delta"]
                            if "content" in delta:
                                yield delta["content"]
                        except (json.JSONDecodeError, KeyError):
                            continue
                            
        except Exception as e:
            yield f"发生错误: {str(e)}"
    
    async def simple_chat_completion(
        self,
        system_prompt: str,
        user_message: str,
        temperature: float = 0.3,
        max_tokens: Optional[int] = 500
    ) -> str:
        """
        简单文本补全（用于关键词提取、判断等辅助任务）
        
        Args:
            system_prompt: 系统提示词
            user_message: 用户消息
            temperature: 温度参数（默认0.3，更确定性）
            max_tokens: 最大生成 token 数
            
        Returns:
            AI 回复内容
        """
        if not self.api_key:
            print(f"    ⚠️ 未配置 API Key，返回空字符串")
            return ""
        
        try:
            formatted_messages = [
                {
                    "role": "system",
                    "content": system_prompt
                },
                {
                    "role": "user",
                    "content": user_message
                }
            ]
            
            payload = {
                "model": self.model,
                "messages": formatted_messages,
                "temperature": temperature,
                "stream": False
            }
            
            if max_tokens:
                payload["max_tokens"] = max_tokens
            
            response = await self.client.post(
                "/chat/completions",
                json=payload
            )
            
            response.raise_for_status()
            
            result = response.json()
            content = result["choices"][0]["message"]["content"]
            
            return content.strip()
            
        except Exception as e:
            print(f"    ❌ 简单文本补全失败: {str(e)}")
            return ""
    
    async def close(self):
        """关闭 HTTP 客户端"""
        await self.client.aclose()


# 全局 LLM 服务实例
llm_service = LLMService()
