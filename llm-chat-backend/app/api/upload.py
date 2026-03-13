from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession
import os
import uuid
from pathlib import Path
from app.schemas.common import ResponseModel
from app.api.deps import get_current_user
from app.core.config import settings

router = APIRouter(prefix="/upload", tags=["文件上传"])


def get_file_extension(filename: str) -> str:
    """获取文件扩展名"""
    return Path(filename).suffix.lower()


def is_allowed_file(filename: str) -> bool:
    """检查文件类型是否允许"""
    ext = get_file_extension(filename)
    return ext in settings.ALLOWED_EXTENSIONS


@router.post("/image", response_model=ResponseModel[dict])
async def upload_image(
    file: UploadFile = File(...),
    user_id: int = Depends(get_current_user)
):
    """
    上传图片
    
    上传图片文件，返回图片访问 URL
    
    - **file**: 图片文件（支持 jpg, jpeg, png, gif, webp）
    """
    # 检查文件类型
    if not is_allowed_file(file.filename):
        raise HTTPException(
            status_code=400,
            detail=f"不支持的文件类型。允许的类型: {', '.join(settings.ALLOWED_EXTENSIONS)}"
        )
    
    # 检查文件大小
    content = await file.read()
    if len(content) > settings.MAX_FILE_SIZE:
        raise HTTPException(
            status_code=400,
            detail=f"文件大小超过限制。最大允许: {settings.MAX_FILE_SIZE / 1024 / 1024}MB"
        )
    
    # 生成唯一文件名
    ext = get_file_extension(file.filename)
    filename = f"{uuid.uuid4().hex}{ext}"
    
    # 确保上传目录存在
    upload_dir = Path(settings.UPLOAD_DIR)
    upload_dir.mkdir(parents=True, exist_ok=True)
    
    # 保存文件
    file_path = upload_dir / filename
    with open(file_path, "wb") as f:
        f.write(content)
    
    # 返回访问 URL
    file_url = f"/uploads/images/{filename}"
    
    return ResponseModel(
        code=200,
        message="上传成功",
        data={"url": file_url}
    )


@router.get("/images/{filename}")
async def get_image(filename: str):
    """
    获取图片
    
    通过文件名获取上传的图片
    """
    file_path = Path(settings.UPLOAD_DIR) / filename
    
    if not file_path.exists():
        raise HTTPException(
            status_code=404,
            detail="图片不存在"
        )
    
    return FileResponse(file_path)
