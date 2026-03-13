"""
百度云 OCR 服务
文档: https://ai.baidu.com/ai-doc/OCR/zk3h7xz52
"""
import httpx
import base64
from typing import Optional, Dict, Any
from urllib.parse import urlencode
from datetime import datetime, timedelta
from app.core.config import settings


class BaiduOCRService:
    """百度云 OCR 服务封装"""
    
    def __init__(self):
        self.api_key = settings.BAIDU_OCR_API_KEY
        self.secret_key = settings.BAIDU_OCR_SECRET_KEY
        self.access_token: Optional[str] = None
        self.token_expire_time: Optional[datetime] = None
        
        # OCR API 地址
        self.ocr_api_url = "https://aip.baidubce.com/rest/2.0/ocr/v1/general_basic"
        self.token_api_url = "https://aip.baidubce.com/oauth/2.0/token"
        
        print(f"【OCR 服务初始化】")
        print(f"  从 settings 读取的 API Key: '{self.api_key}'")
        print(f"  从 settings 读取的 Secret Key: '{self.secret_key[:20]}...'" if self.secret_key else "  Secret Key: None")
        print(f"  API Key 长度: {len(self.api_key) if self.api_key else 0}")
        print(f"  Secret Key 长度: {len(self.secret_key) if self.secret_key else 0}")
        
        # 检查是否是默认值
        if not self.api_key or self.api_key == "your-baidu-ocr-api-key":
            print("  ⚠️ 警告: API Key 未配置或使用了示例值")
        if not self.secret_key or self.secret_key == "your-baidu-ocr-secret-key":
            print("  ⚠️ 警告: Secret Key 未配置或使用了示例值")
    
    async def _get_access_token(self) -> Optional[str]:
        """
        获取百度云 Access Token
        
        Returns:
            access_token 或 None（如果获取失败）
        """
        # 检查现有 token 是否有效
        if self.access_token and self.token_expire_time:
            if datetime.now() < self.token_expire_time:
                print(f"  使用缓存的 Access Token")
                return self.access_token
        
        print(f"\n  【获取 Access Token】")
        print(f"    API Key: '{self.api_key}'")
        print(f"    Secret Key: '{self.secret_key[:20]}...'" if self.secret_key else "    Secret Key: None")
        
        if not self.api_key or not self.secret_key:
            print("    ❌ 错误: API Key 或 Secret Key 为空")
            return None
        
        if self.api_key == "your-baidu-ocr-api-key" or self.secret_key == "your-baidu-ocr-secret-key":
            print("    ❌ 错误: 使用了示例值，请配置真实的 API Key 和 Secret Key")
            return None
        
        try:
            async with httpx.AsyncClient() as client:
                # 使用 URL 参数方式（官方文档推荐）
                url = f"{self.token_api_url}?grant_type=client_credentials&client_id={self.api_key}&client_secret={self.secret_key}"
                
                print(f"    请求 URL: {self.token_api_url}")
                print(f"    请求方式: GET (URL 参数)")
                
                response = await client.get(url, timeout=30.0)
                
                print(f"    响应状态码: {response.status_code}")
                
                result = response.json()
                print(f"    响应内容: {result}")
                
                if response.status_code == 401:
                    print(f"    ❌ 401 错误: API Key 或 Secret Key 不正确")
                    return None
                
                if "access_token" in result:
                    self.access_token = result["access_token"]
                    expires_in = result.get("expires_in", 2592000)
                    self.token_expire_time = datetime.now() + timedelta(seconds=expires_in - 86400)
                    print(f"    ✅ 成功获取 Access Token")
                    return self.access_token
                elif "error" in result:
                    print(f"    ❌ 错误: {result['error_description']}")
                    return None
                else:
                    print(f"    ❌ 未知响应: {result}")
                    return None
                    
        except Exception as e:
            print(f"    ❌ 异常: {str(e)}")
            import traceback
            traceback.print_exc()
            return None
    
    async def recognize_image(self, image_data: bytes) -> Optional[str]:
        """
        识别图片中的文字
        
        Args:
            image_data: 图片二进制数据
            
        Returns:
            识别出的文字内容（多行文字用换行符连接），失败返回 None
        """
        print(f"\n  【OCR 识别】")
        print(f"    图片大小: {len(image_data)} bytes")
        
        # 获取 access token
        access_token = await self._get_access_token()
        if not access_token:
            print(f"    ❌ 无法获取 Access Token")
            return None
        
        try:
            # 将图片转为 base64
            image_base64 = base64.b64encode(image_data).decode("utf-8")
            print(f"    Base64 长度: {len(image_base64)}")
            
            async with httpx.AsyncClient() as client:
                params = {
                    "image": image_base64,
                    "language_type": "CHN_ENG",
                    "detect_direction": "true",
                }
                
                url = f"{self.ocr_api_url}?access_token={access_token}"
                
                response = await client.post(
                    url,
                    headers={"Content-Type": "application/x-www-form-urlencoded"},
                    data=params,
                    timeout=30.0
                )
                
                result = response.json()
                
                if "words_result" in result:
                    words_list = [item["words"] for item in result["words_result"]]
                    recognized_text = "\n".join(words_list)
                    print(f"    ✅ 识别成功: {len(words_list)} 行文字")
                    return recognized_text
                elif "error_code" in result:
                    print(f"    ❌ OCR 错误: {result.get('error_msg')} (代码: {result['error_code']})")
                    return None
                else:
                    print(f"    ⚠️ 未知响应: {result}")
                    return None
                    
        except Exception as e:
            print(f"    ❌ 异常: {str(e)}")
            import traceback
            traceback.print_exc()
            return None


# 全局 OCR 服务实例
ocr_service = BaiduOCRService()
