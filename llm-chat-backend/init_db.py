"""
数据库初始化脚本
用于重新创建数据库表（开发阶段使用）
"""
import asyncio
from app.models import engine, Base


async def init_db():
    """初始化数据库，删除所有表并重新创建"""
    async with engine.begin() as conn:
        # 删除所有表
        await conn.run_sync(Base.metadata.drop_all)
        print("✅ 已删除所有表")
        
        # 重新创建所有表
        await conn.run_sync(Base.metadata.create_all)
        print("✅ 已重新创建所有表")
    
    await engine.dispose()
    print("✅ 数据库初始化完成")


if __name__ == "__main__":
    print("开始初始化数据库...")
    print("⚠️ 警告：这将删除所有现有数据！")
    print()
    
    asyncio.run(init_db())
