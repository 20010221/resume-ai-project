import asyncio
import sys
sys.path.insert(0, '.')

from app.services.feishu_card_service import feishu_card_service

async def test_access_token():
    """测试获取 access token"""
    token = await feishu_card_service.get_access_token()
    if token:
        print(f"[OK] 获取 access_token 成功: {token[:20]}...")
    else:
        print("[FAIL] 获取 access_token 失败")
    return token

async def test_search_user(name: str):
    """测试搜索用户"""
    user_id = await feishu_card_service.search_feishu_user_by_name(name)
    if user_id:
        print(f"[OK] 找到用户 '{name}': {user_id}")
    else:
        print(f"[FAIL] 未找到用户 '{name}'")
    return user_id

async def test_send_card(user_id: str):
    """测试发送卡片"""
    card = {
        "config": {"wide_screen_mode": True},
        "header": {
            "title": {"tag": "plain_text", "content": "测试卡片"},
            "template": "blue"
        },
        "elements": [
            {"tag": "div", "text": {"tag": "plain_text", "content": "这是一条测试消息，验证飞书卡片发送功能"}}
        ]
    }
    message_id = await feishu_card_service.send_card_to_user(user_id, card)
    if message_id:
        print(f"[OK] 卡片发送成功: {message_id}")
    else:
        print("[FAIL] 卡片发送失败")
    return message_id

async def main():
    print("=" * 50)
    print("飞书集成功能测试")
    print("=" * 50)

    print("\n测试1: 获取 Access Token")
    token = await test_access_token()
    if not token:
        print("请检查 FEISHU_APP_ID 和 FEISHU_APP_SECRET 配置")
        return

    print("\n测试2: 搜索飞书用户")
    name = input("请输入要搜索的用户姓名: ").strip()
    if name:
        user_id = await test_search_user(name)

        if user_id:
            print("\n测试3: 发送测试卡片")
            confirm = input(f"是否向用户 '{name}' 发送测试卡片? (y/n): ").strip().lower()
            if confirm == 'y':
                await test_send_card(user_id)

    print("\n" + "=" * 50)
    print("测试完成")
    print("=" * 50)

if __name__ == "__main__":
    asyncio.run(main())
