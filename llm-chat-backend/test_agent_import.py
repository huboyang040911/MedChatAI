"""
测试Agent模块导入
"""
import asyncio
import sys

async def test_imports():
    """测试所有导入是否正常"""
    print("=" * 60)
    print("测试Agent模块导入")
    print("=" * 60)
    
    try:
        # 1. 测试搜索工具
        print("\n1. 测试搜索工具导入...")
        from app.services.agent.tools.search_tool import search_tool, SearchTool
        print("   ✓ search_tool 导入成功")
        
        # 2. 测试ReAct Agent
        print("\n2. 测试ReAct Agent导入...")
        from app.services.agent.react_agent import react_agent, ReActAgent, AgentState
        print("   ✓ react_agent 导入成功")
        
        # 3. 测试融合引擎
        print("\n3. 测试融合引擎导入...")
        from app.services.agent.fusion.fusion_engine import fusion_engine, FusionEngine
        print("   ✓ fusion_engine 导入成功")
        
        # 4. 测试Agent LLM服务
        print("\n4. 测试Agent LLM服务导入...")
        from app.services.agent_llm_service import agent_llm_service, AgentLLMService
        print("   ✓ agent_llm_service 导入成功")
        
        # 5. 测试配置
        print("\n5. 测试配置读取...")
        from app.core.config import settings
        print(f"   ✓ SERPAPI_KEY 配置: {'已配置' if settings.SERPAPI_KEY else '未配置'}")
        print(f"   ✓ DIFY_API_KEY 配置: {'已配置' if settings.DIFY_API_KEY else '未配置'}")
        
        print("\n" + "=" * 60)
        print("所有模块导入成功！")
        print("=" * 60)
        
        return True
        
    except Exception as e:
        print(f"\n❌ 导入失败: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    # 添加项目根目录到Python路径
    import os
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    
    result = asyncio.run(test_imports())
    sys.exit(0 if result else 1)
