import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import sqlite3
from app.database import get_supabase, db_path

def migrate_jobs():
    print("开始迁移岗位数据...")
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM jobs")
    jobs = cursor.fetchall()
    conn.close()
    
    if not jobs:
        print("没有岗位数据需要迁移")
        return
    
    supabase = get_supabase()
    success_count = 0
    
    for job in jobs:
        try:
            data = {
                "id": job["id"],
                "title": job["title"],
                "description": job["description"],
                "requirements": job["requirements"],
                "department": job["department"],
                "job_category": job["job_category"] or "",
                "experience": job["experience"] or "",
                "education": job["education"] or "",
                "created_at": job["created_at"]
            }
            supabase.table("jobs").insert(data).execute()
            success_count += 1
            print(f"✓ 岗位 {job['id']}: {job['title']} 迁移成功")
        except Exception as e:
            print(f"✗ 岗位 {job['id']}: {job['title']} 迁移失败: {str(e)}")
    
    print(f"岗位数据迁移完成: {success_count}/{len(jobs)}")

def migrate_candidates():
    print("\n开始迁移候选人数据...")
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM candidates")
    candidates = cursor.fetchall()
    conn.close()
    
    if not candidates:
        print("没有候选人数据需要迁移")
        return
    
    supabase = get_supabase()
    success_count = 0
    
    for candidate in candidates:
        try:
            data = {
                "id": candidate["id"],
                "name": candidate["name"],
                "email": candidate["email"],
                "phone": candidate["phone"] if candidate["phone"] else None,
                "job_category": candidate["job_category"] if candidate["job_category"] else None,
                "job_id": candidate["job_id"] if candidate["job_id"] else None,
                "resume_path": candidate["resume_path"] if candidate["resume_path"] else None,
                "status": candidate["status"],
                "read_status": candidate["read_status"] if candidate["read_status"] else "未读",
                "score": candidate["score"] if candidate["score"] else None,
                "education": candidate["education"] if candidate["education"] else None,
                "major": candidate["major"] if candidate["major"] else None,
                "work_years": candidate["work_years"] if candidate["work_years"] else None,
                "skills": candidate["skills"] if candidate["skills"] else None,
                "score_reason": candidate["score_reason"] if candidate["score_reason"] else None,
                "score_highlights": candidate["score_highlights"] if candidate["score_highlights"] else None,
                "score_concerns": candidate["score_concerns"] if candidate["score_concerns"] else None,
                "recommendation": candidate["recommendation"] if candidate["recommendation"] else None,
                "created_at": candidate["created_at"]
            }
            supabase.table("candidates").insert(data).execute()
            success_count += 1
            print(f"✓ 候选人 {candidate['id']}: {candidate['name']} 迁移成功")
        except Exception as e:
            print(f"✗ 候选人 {candidate['id']}: {candidate['name']} 迁移失败: {str(e)}")
    
    print(f"候选人数据迁移完成: {success_count}/{len(candidates)}")

def migrate_interviews():
    print("\n开始迁移面试数据...")
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM interviews")
    interviews = cursor.fetchall()
    conn.close()
    
    if not interviews:
        print("没有面试数据需要迁移")
        return
    
    supabase = get_supabase()
    success_count = 0
    
    for interview in interviews:
        try:
            data = {
                "id": interview["id"],
                "candidate_id": interview["candidate_id"],
                "interviewer": interview["interviewer"] if interview["interviewer"] else None,
                "interview_date": interview["interview_date"] if interview["interview_date"] else None,
                "interview_type": interview["interview_type"] if interview["interview_type"] else None,
                "feedback": interview["feedback"] if interview["feedback"] else None,
                "result": interview["result"] if interview["result"] else None,
                "rejection_reason": interview["rejection_reason"] if interview["rejection_reason"] else None,
                "rejection_details": interview["rejection_details"] if interview["rejection_details"] else None,
                "onboarding_date": interview["onboarding_date"] if interview["onboarding_date"] else None,
                "created_at": interview["created_at"]
            }
            supabase.table("interviews").insert(data).execute()
            success_count += 1
            print(f"✓ 面试 {interview['id']} 迁移成功")
        except Exception as e:
            print(f"✗ 面试 {interview['id']} 迁移失败: {str(e)}")
    
    print(f"面试数据迁移完成: {success_count}/{len(interviews)}")

def verify_migration():
    print("\n验证迁移结果...")
    supabase = get_supabase()
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    cursor.execute("SELECT COUNT(*) FROM jobs")
    sqlite_jobs = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM candidates")
    sqlite_candidates = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM interviews")
    sqlite_interviews = cursor.fetchone()[0]
    
    conn.close()
    
    supabase_jobs = supabase.table("jobs").select("id", count="exact").execute()
    supabase_candidates = supabase.table("candidates").select("id", count="exact").execute()
    supabase_interviews = supabase.table("interviews").select("id", count="exact").execute()
    
    print(f"\n数据对比:")
    print(f"岗位: SQLite={sqlite_jobs}, Supabase={supabase_jobs.count if hasattr(supabase_jobs, 'count') else len(supabase_jobs.data)}")
    print(f"候选人: SQLite={sqlite_candidates}, Supabase={supabase_candidates.count if hasattr(supabase_candidates, 'count') else len(supabase_candidates.data)}")
    print(f"面试: SQLite={sqlite_interviews}, Supabase={supabase_interviews.count if hasattr(supabase_interviews, 'count') else len(supabase_interviews.data)}")

def main():
    print("=" * 60)
    print("SQLite 到 Supabase 数据迁移脚本")
    print("=" * 60)
    
    try:
        migrate_jobs()
        migrate_candidates()
        migrate_interviews()
        verify_migration()
        
        print("\n" + "=" * 60)
        print("数据迁移完成！")
        print("=" * 60)
        print("\n注意：")
        print("1. SQLite数据库文件已保留，位于: database/data.db")
        print("2. 如需回滚，可以删除Supabase中的数据并重新运行此脚本")
        print("3. 建议在生产环境使用前先在测试环境验证")
        
    except Exception as e:
        print(f"\n迁移过程中出现错误: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
