import asyncio
from app.database import get_supabase

async def main():
    supabase = get_supabase()

    # 查找分数为0或NULL的候选人
    print("查找分数为0或NULL的候选人:")
    response = supabase.table("candidates").select("id, name, status, score, resume_path, created_at").or_("score.eq.0,score.is.null").order("created_at", desc=True).limit(10).execute()

    for c in response.data:
        print(f"  ID: {c['id']}, 姓名: {c['name']}, 状态: {c['status']}, 分数: {c['score']}, 简历: {'有' if c.get('resume_path') else '无'}")

if __name__ == "__main__":
    asyncio.run(main())
