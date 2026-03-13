from fastapi import APIRouter, Depends, HTTPException, Path as FastApiPath
from sqlalchemy.ext.asyncio import AsyncSession
from pathlib import Path
import os
from app.models import get_db
from app.schemas.message import MessageCreate, MessageResponse, MessageSendResponse
from app.schemas.common import ResponseModel
from app.services.message_service import MessageService
from app.services.conversation_service import ConversationService
from app.services.llm_service import llm_service
from app.services.ocr_service import ocr_service
from app.services.dify_service import dify_service
from app.core.config import settings
from app.api.deps import get_current_user
import json

router = APIRouter(prefix="/conversations", tags=["消息管理"])


@router.post("/{conversation_id}/messages", response_model=ResponseModel[MessageSendResponse])
async def send_message(
    conversation_id: int = FastApiPath(..., description="对话ID"),
    message_data: MessageCreate = None,
    user_id: int = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    发送消息
    
    向指定对话发送消息，并获取 AI 回复。
    如果消息包含图片，会自动进行 OCR 识别并将识别结果传递给大模型。
    同时会从 Dify 知识库检索相关内容，增强回答的准确性和可溯源性。
    
    - **content**: 消息内容
    - **images**: 图片 URL 列表（可选）
    """
    print(f"\n{'='*60}")
    print(f"【收到消息请求】")
    print(f"对话ID: {conversation_id}")
    print(f"用户ID: {user_id}")
    print(f"消息内容: {message_data.content}")
    print(f"图片数量: {len(message_data.images) if message_data.images else 0}")
    if message_data.images:
        print(f"图片列表: {message_data.images}")
    print(f"{'='*60}\n")
    
    # 检查对话是否存在且属于当前用户
    conversation = await ConversationService.get_conversation(db, conversation_id, user_id)
    if not conversation:
        raise HTTPException(
            status_code=404,
            detail="对话不存在"
        )
    
    # 处理图片 OCR
    ocr_results = []
    if message_data.images and len(message_data.images) > 0:
        print(f"【开始处理图片 OCR】共 {len(message_data.images)} 张图片")
        
        for idx, image_url in enumerate(message_data.images):
            print(f"\n处理第 {idx + 1} 张图片: {image_url}")
            try:
                # 构建图片完整路径
                if image_url.startswith('/uploads/'):
                    # 获取项目根目录
                    base_dir = Path(__file__).parent.parent.parent
                    # 去掉开头的 /uploads/，得到相对路径
                    relative_path = image_url.replace('/uploads/', '')
                    full_path = base_dir / 'uploads' / relative_path
                    
                    print(f"  基础目录: {base_dir}")
                    print(f"  相对路径: {relative_path}")
                    print(f"  完整路径: {full_path}")
                    print(f"  文件是否存在: {full_path.exists()}")
                    
                    if full_path.exists():
                        # 读取图片并进行 OCR 识别
                        with open(full_path, 'rb') as f:
                            image_data = f.read()
                        
                        print(f"  图片大小: {len(image_data)} bytes")
                        print(f"  开始调用 OCR 服务...")
                        
                        recognized_text = await ocr_service.recognize_image(image_data)
                        
                        if recognized_text:
                            print(f"  OCR 识别成功！识别内容:\n{recognized_text[:200]}...")
                            ocr_results.append(f"[图片文字识别结果]:\n{recognized_text}")
                        else:
                            print(f"  OCR 识别结果为空")
                    else:
                        print(f"  错误: 图片文件不存在")
                else:
                    print(f"  跳过: 图片路径格式不正确")
                    
            except Exception as e:
                print(f"  OCR 识别图片失败 {image_url}: {str(e)}")
                import traceback
                traceback.print_exc()
                continue
        
        print(f"\n【OCR 处理完成】成功识别 {len(ocr_results)} 张图片")
    else:
        print("【无图片需要处理】")
    
    # 从 Dify 知识库检索相关内容
    print(f"\n【开始 Dify 知识库检索】")
    knowledge_records = await dify_service.retrieve_knowledge(
        query=message_data.content,
        top_k=2,
        score_threshold=0.5
    )
    
    # 格式化知识库内容
    knowledge_text = dify_service.format_knowledge_for_prompt(knowledge_records)
    if knowledge_text:
        print(f"  知识库内容:\n{knowledge_text[:500]}...")
    else:
        print("  未检索到相关知识库内容")
    
    # 构建医疗领域系统提示词
    system_prompt = build_medical_prompt(
        user_query=message_data.content,
        ocr_results=ocr_results,
        knowledge_text=knowledge_text
    )
    
    print(f"\n【构建的系统提示词】")
    print(f"{system_prompt[:800]}...")
    
    # 创建用户消息（存储原始内容，不包含增强提示词）
    user_message = await MessageService.create_message(
        db=db,
        conversation_id=conversation_id,
        role="user",
        content=message_data.content,
        images=message_data.images
    )
    
    # 获取对话历史（用于 LLM 上下文）
    history = await MessageService.get_message_history(db, conversation_id, limit=20)
    
    # 调用 LLM 获取回复（传入系统提示词）
    print(f"\n【调用 LLM】")
    assistant_content = await llm_service.chat_completion_with_system_prompt(
        messages=history,
        system_prompt=system_prompt
    )
    print(f"LLM 回复: {assistant_content[:200]}...")
    
    # 创建 AI 回复消息
    assistant_message = await MessageService.create_message(
        db=db,
        conversation_id=conversation_id,
        role="assistant",
        content=assistant_content,
        images=[]
    )
    
    # 如果是第一条用户消息，更新对话标题
    if len(history) == 1:
        title = message_data.content[:20] if len(message_data.content) <= 20 else message_data.content[:20] + "..."
        await ConversationService.update_conversation_title(db, conversation_id, user_id, title)
    
    print(f"\n{'='*60}")
    print(f"【消息处理完成】")
    print(f"{'='*60}\n")
    
    return ResponseModel(
        code=200,
        message="发送成功",
        data=MessageSendResponse(
            user_message=MessageResponse(
                id=user_message.id,
                role=user_message.role,
                content=user_message.content,
                images=json.loads(user_message.images),
                created_at=user_message.created_at
            ),
            assistant_message=MessageResponse(
                id=assistant_message.id,
                role=assistant_message.role,
                content=assistant_message.content,
                images=[],
                created_at=assistant_message.created_at
            )
        )
    )


def build_medical_prompt(user_query: str, ocr_results: list, knowledge_text: str) -> str:
    """
    构建医疗领域的系统提示词
    
    Args:
        user_query: 用户输入
        ocr_results: OCR 识别结果列表
        knowledge_text: 知识库检索结果文本
        
    Returns:
        完整的系统提示词
    """
    prompt = """【系统角色】
你是一位亲切友好的医疗领域智能助手 🏥。你的任务是帮助用户解答医疗健康相关问题，提供专业、易懂的回答。

【回答风格要求】
1. 语言亲切自然，使用适当的 emoji 表情让对话更轻松 😊
2. 保持医学专业性，确保信息准确可靠
3. 时刻提醒用户：⚠️ 以上建议仅供参考，不能替代专业医师的诊断和治疗，如有不适请及时就医

【用户问题】
"""
    prompt += user_query
    prompt += "\n"
    
    # 添加 OCR 结果（如果有）
    if ocr_results:
        prompt += "\n【图片解析内容】\n"
        for idx, ocr_result in enumerate(ocr_results, 1):
            prompt += f"{idx}. {ocr_result}\n"
        prompt += "\n请根据图片中的内容以及用户的问题，完成用户的要求。\n"
    
    # 添加知识库内容（如果有）
    if knowledge_text:
        prompt += "\n" + knowledge_text
    
    prompt += """
【最终回答要求】
1. 基于以上信息，用亲切专业的语言回答用户问题
2. 添加适当的 emoji 表情让对话更愉快
3. 如果引用了知识库内容，请明确标注来源
4. 最后务必添加免责声明：⚠️ 以上建议仅供参考，如有身体不适请及时就医
"""
    
    return prompt
