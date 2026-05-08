"""
流式消息处理 API
支持 SSE (Server-Sent Events) 流式响应
"""
from fastapi import APIRouter, Depends, HTTPException, Path as FastApiPath, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from pathlib import Path
import json
import time
from datetime import datetime

from app.models import get_db
from app.schemas.message import MessageCreate
from app.services.message_service import MessageService
from app.services.conversation_service import ConversationService
from app.services.llm_service import llm_service
from app.services.ocr_service import ocr_service
from app.services.dify_service import dify_service
from app.services.user_service import UserService
from app.services.agent_llm_service import agent_llm_service
from app.api.deps import get_current_user

router = APIRouter(prefix="/conversations", tags=["消息管理-流式"])


@router.post("/{conversation_id}/messages/stream")
async def send_message_stream(
    conversation_id: int = FastApiPath(..., description="对话ID"),
    message_data: MessageCreate = None,
    use_profile: bool = Query(False, description="是否在回答中参考用户个人信息"),
    use_agent: bool = Query(False, description="是否启用智能体搜索功能"),
    user_id: int = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    发送消息（流式响应）
    
    向指定对话发送消息，并以 SSE 流式方式返回 AI 回复。
    响应包含：首token时间、逐字生成的内容
    
    SSE 事件格式：
    - event: start - 开始生成，包含首token时间
    - event: token - 逐字内容
    - event: search_status - 搜索状态（仅启用智能体时）
    - event: sources - 来源信息（仅启用智能体时）
    - event: end - 生成完成，包含完整消息ID
    
    参数：
    - use_profile: 是否在回答中参考用户个人信息（年龄、性别、既往病史等）
    - use_agent: 是否启用智能体搜索功能（会搜索权威医疗网站获取最新信息）
    """
    print(f"\n{'='*60}")
    print(f"【收到流式消息请求】")
    print(f"对话ID: {conversation_id}")
    print(f"用户ID: {user_id}")
    print(f"消息内容: {message_data.content}")
    print(f"使用个人信息: {use_profile}")
    print(f"启用智能体搜索: {use_agent}")
    print(f"{'='*60}\n")
    
    # 检查对话是否存在且属于当前用户
    conversation = await ConversationService.get_conversation(db, conversation_id, user_id)
    if not conversation:
        raise HTTPException(status_code=404, detail="对话不存在")
    
    # 获取用户基本信息（用于称呼）
    user = await UserService.get_user_by_id(db, user_id)
    print(f"【获取用户信息】昵称: {user.nickname if user else 'None'}, 年龄: {user.age if user else 'None'}")
    
    # 如果不使用个人信息，则只保留昵称，其他信息置空
    if not use_profile:
        if user:
            # 创建一个新对象，只保留昵称
            from types import SimpleNamespace
            user = SimpleNamespace(
                nickname=user.nickname,
                age=None,
                gender=None,
                pmh=None
            )
    
    # 处理图片 OCR
    ocr_results = []
    if message_data.images and len(message_data.images) > 0:
        print(f"【开始处理图片 OCR】共 {len(message_data.images)} 张图片")
        for idx, image_url in enumerate(message_data.images):
            try:
                if image_url.startswith('/uploads/'):
                    base_dir = Path(__file__).parent.parent.parent
                    relative_path = image_url.replace('/uploads/', '')
                    full_path = base_dir / 'uploads' / relative_path
                    
                    if full_path.exists():
                        with open(full_path, 'rb') as f:
                            image_data = f.read()
                        
                        recognized_text = await ocr_service.recognize_image(image_data)
                        if recognized_text:
                            ocr_results.append(f"[图片文字识别结果]:\n{recognized_text}")
                        
            except Exception as e:
                print(f"OCR 识别失败: {str(e)}")
                continue
    
    # 从 Dify 知识库检索
    print(f"【开始 Dify 知识库检索】")
    knowledge_records = await dify_service.retrieve_knowledge(
        query=message_data.content,
        top_k=2,
        score_threshold=0.5
    )
    knowledge_text = dify_service.format_knowledge_for_prompt(knowledge_records)
    
    # 构建系统提示词
    system_prompt = build_medical_prompt_stream(
        user_query=message_data.content,
        ocr_results=ocr_results,
        knowledge_text=knowledge_text,
        user=user
    )
    
    # 创建用户消息
    user_message = await MessageService.create_message(
        db=db,
        conversation_id=conversation_id,
        role="user",
        content=message_data.content,
        images=message_data.images
    )
    
    # 获取对话历史
    history = await MessageService.get_message_history(db, conversation_id, limit=20)
    
    # 更新对话标题（如果是第一条消息）
    if len(history) == 1:
        title = message_data.content[:20] if len(message_data.content) <= 20 else message_data.content[:20] + "..."
        await ConversationService.update_conversation_title(db, conversation_id, user_id, title)
    
    # 流式生成响应
    async def generate_stream():
        """生成 SSE 流"""
        full_content = ""
        first_token_time = None
        start_time = time.time()
        
        print(f"\n【开始流式生成】")
        print(f"  使用智能体: {use_agent}")
        
        # 如果启用智能体，使用AgentLLMService
        if use_agent:
            # 构建用户profile
            user_profile = None
            if use_profile and user:
                user_profile = {
                    "nickname": user.nickname,
                    "age": user.age,
                    "gender": user.gender,
                    "pmh": user.pmh
                }
            
            # 使用Agent流式生成
            token_count = 0
            sources_info = None
            
            async for chunk in agent_llm_service.chat_with_agent_stream(
                messages=history,
                user_profile=user_profile,
                search_enabled=True
            ):
                # 检查是否是JSON格式的控制消息
                if chunk.startswith('{"type":'):
                    try:
                        control_msg = json.loads(chunk)
                        msg_type = control_msg.get('type')
                        
                        if msg_type == 'search_status':
                            # 转发搜索状态事件
                            yield f"event: search_status\ndata: {json.dumps(control_msg)}\n\n"
                            continue
                        elif msg_type == 'sources':
                            # 保存来源信息，稍后发送
                            sources_info = control_msg
                            continue
                    except json.JSONDecodeError:
                        pass
                
                # 记录首token时间
                if first_token_time is None:
                    first_token_time = time.time() - start_time
                    print(f"  首token响应时间: {first_token_time:.3f}s")
                    
                    # 发送开始事件，包含首token时间
                    yield f"event: start\ndata: {json.dumps({'first_token_time': first_token_time})}\n\n"
                
                full_content += chunk
                token_count += 1
                
                # 调试日志（每20个token打印一次）
                if token_count <= 5 or token_count % 20 == 0:
                    print(f"  发送token #{token_count}: {repr(chunk[:20])}")
                
                # 发送token事件
                yield f"event: token\ndata: {json.dumps({'token': chunk})}\n\n"
            
            # 发送来源信息事件
            if sources_info:
                yield f"event: sources\ndata: {json.dumps(sources_info)}\n\n"
        
        else:
            # 原有逻辑：调用流式 LLM
            token_count = 0
            async for token in llm_service.chat_completion_stream_with_system_prompt(
                messages=history,
                system_prompt=system_prompt
            ):
                # 记录首token时间
                if first_token_time is None:
                    first_token_time = time.time() - start_time
                    print(f"  首token响应时间: {first_token_time:.3f}s")
                    
                    # 发送开始事件，包含首token时间
                    yield f"event: start\ndata: {json.dumps({'first_token_time': first_token_time})}\n\n"
                
                full_content += token
                token_count += 1
                
                # 调试日志（每20个token打印一次）
                if token_count <= 5 or token_count % 20 == 0:
                    print(f"  发送token #{token_count}: {repr(token)}")
                
                # 发送token事件
                yield f"event: token\ndata: {json.dumps({'token': token})}\n\n"
        
        # 保存AI回复到数据库
        assistant_message = await MessageService.create_message(
            db=db,
            conversation_id=conversation_id,
            role="assistant",
            content=full_content,
            images=[],
            first_token_time=first_token_time  # 保存首token响应时间
        )
        
        total_time = time.time() - start_time
        print(f"  总生成时间: {total_time:.3f}s")
        print(f"  总字数: {len(full_content)}")
        
        # 发送结束事件
        yield f"event: end\ndata: {json.dumps({'message_id': assistant_message.id, 'total_time': total_time})}\n\n"
        
        print(f"\n{'='*60}")
        print(f"【流式生成完成】")
        print(f"{'='*60}\n")
    
    return StreamingResponse(
        generate_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",  # 禁用 Nginx 缓冲
        }
    )


def build_medical_prompt_stream(user_query: str, ocr_results: list, knowledge_text: str, user=None) -> str:
    """构建流式响应的医疗领域系统提示词"""
    
    # 构建用户信息部分
    user_info_text = ""
    if user:
        user_info_parts = []
        if user.nickname:
            user_info_parts.append(f"昵称：{user.nickname}")
        if user.age:
            user_info_parts.append(f"年龄：{user.age}岁")
        if user.gender and user.gender != "保密":
            user_info_parts.append(f"性别：{user.gender}")
        if user.pmh:
            # 只显示部分既往病史（前100字符）
            pmh_display = user.pmh[:100] + "..." if len(user.pmh) > 100 else user.pmh
            user_info_parts.append(f"既往病史：{pmh_display}")
        
        if user_info_parts:
            user_info_text = "\n【用户基本信息】\n" + "\n".join([f"- {part}" for part in user_info_parts])
            user_info_text += "\n\n请根据以上用户信息，在回答中适当考虑用户的个人情况，提供更有针对性的建议。"
    
    # 确定称呼
    greeting_name = user.nickname if user and user.nickname else "朋友"
    
    prompt = f"""【系统角色】
你是一位亲切友好的医疗领域智能助手 🏥。你的任务是帮助用户解答医疗健康相关问题，提供专业、易懂的回答。

【回答格式要求】
1. **使用 Markdown 格式**：标题、列表、加粗等
2. **分段清晰**：每段不宜过长，适当换行
3. **使用序号列表**：当提供多个建议或步骤时，使用 1. 2. 3. 编号
4. **关键信息加粗**：使用 **加粗** 突出重要内容
5. **适当使用小标题**：用 ### 或 #### 分隔不同部分
6. **添加适当的 emoji 表情**：让对话更轻松 😊

【回答风格要求】
1. 语言亲切自然，像朋友一样交流
2. 保持医学专业性，确保信息准确可靠
3. 结构清晰，便于阅读理解
4. 时刻提醒用户：⚠️ 以上建议仅供参考，不能替代专业医师的诊断和治疗，如有不适请及时就医
5. 使用用户的昵称"{greeting_name}"来称呼用户，让对话更亲切
{user_info_text}

【用户问题】
"""
    prompt += user_query
    prompt += "\n"
    
    if ocr_results:
        prompt += "\n【图片解析内容】\n"
        for idx, ocr_result in enumerate(ocr_results, 1):
            prompt += f"{idx}. {ocr_result}\n"
        prompt += "\n请根据图片中的内容以及用户的问题，完成用户的要求。\n"
    
    if knowledge_text:
        prompt += "\n" + knowledge_text
    
    prompt += f"""
【最终回答要求】
1. **开头问候**：用亲切的语气回应用户的问题，称呼用户为"{greeting_name}"
2. **结构化回答**：使用 Markdown 格式，分段清晰
3. **重点突出**：关键信息使用 **加粗** 标记
4. **分点说明**：多个建议用 1. 2. 3. 列出
5. **添加 emoji**：适当位置添加表情让对话更愉快
6. **标注来源**：如果引用了知识库内容，请明确标注
7. **个性化建议**：结合用户的基本信息（如年龄、性别、既往病史等）提供针对性建议
8. **免责声明**：最后务必添加：⚠️ **以上建议仅供参考，如有身体不适请及时就医**

【输出示例格式】
你好呀{greeting_name}！😊 关于你的问题，我来为你解答：

### 📋 问题分析
（简要分析用户的问题，可结合用户的基本信息）

### 💡 建议方案
1. **第一点建议**
   详细说明...

2. **第二点建议**
   详细说明...

### ⚠️ 注意事项
- 注意点1
- 注意点2

**以上建议仅供参考，如有身体不适请及时就医** 🏥
"""
    
    return prompt
