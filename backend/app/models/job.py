import logging
from datetime import datetime, timezone
from collections import Counter
from app.database import supabase
from typing import List, Dict, Optional

logger = logging.getLogger(__name__)

class Job:
    def __init__(self, id: int, title: str, salary_range: str, description: str, requirements: str, department: str,
                 job_category: str, experience: str, education: str, created_at: str, status: str = "online", interview_rounds: str = "initial_and_retest",
                 today_count: int = 0, total_count: int = 0):
        self.id = id
        self.title = title
        self.salary_range = salary_range or ""
        self.description = description
        self.requirements = requirements
        self.department = department
        self.job_category = job_category or ""
        self.experience = experience
        self.education = education
        self.created_at = created_at
        self.status = status or "online"
        self.interview_rounds = interview_rounds or "initial_and_retest"
        self.today_count = today_count
        self.total_count = total_count

    @classmethod
    def create_table(cls):
        pass

    @classmethod
    def _get_resume_counts(cls) -> tuple:
        try:
            today_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0).isoformat()
            today_response = supabase.table("candidates").select("job_id").gte("created_at", today_start).execute()
            total_response = supabase.table("candidates").select("job_id").execute()
            today_counter = Counter(c["job_id"] for c in today_response.data if c.get("job_id"))
            total_counter = Counter(c["job_id"] for c in total_response.data if c.get("job_id"))
            return today_counter, total_counter
        except Exception as e:
            logger.warning(f"获取投递统计失败: {str(e)}")
            return Counter(), Counter()

    @classmethod
    def create(cls, title: str, salary_range: str = "", description: str = "", requirements: str = "", department: str = "",
               job_category: str = "", experience: str = "", education: str = "", status: str = "online", interview_rounds: str = "initial_and_retest") -> 'Job':
        logger.info(f"开始创建岗位: title={title}, department={department}")

        data = {
            "title": title,
            "salary_range": salary_range or "",
            "description": description,
            "requirements": requirements,
            "department": department,
            "job_category": job_category or "",
            "experience": experience or "",
            "education": education or "",
            "status": status or "online",
            "interview_rounds": interview_rounds or "initial_and_retest"
        }
        logger.info(f"在Supabase创建岗位: {data}")

        try:
            response = supabase.table("jobs").insert(data).execute()
            logger.info(f"Supabase响应: {response}")

            if response.data:
                row = response.data[0]
                logger.info(f"在Supabase创建岗位成功，ID={row.get('id')}")
                return cls(
                    id=row.get("id"),
                    title=row.get("title"),
                    salary_range=row.get("salary_range", ""),
                    description=row.get("description"),
                    requirements=row.get("requirements"),
                    department=row.get("department", ""),
                    job_category=row.get("job_category", ""),
                    experience=row.get("experience", ""),
                    education=row.get("education", ""),
                    created_at=row.get("created_at", ""),
                    status=row.get("status", "online"),
                    interview_rounds=row.get("interview_rounds", "initial_and_retest")
                )
            else:
                logger.error(f"Supabase返回空数据，响应: {response}")
                return None
        except Exception as e:
            logger.error(f"在Supabase创建岗位失败: {str(e)}")
            raise Exception(f"创建岗位失败: {str(e)}")

    @classmethod
    def get_by_id(cls, id: int) -> Optional['Job']:
        try:
            response = supabase.table("jobs").select("*").eq("id", id).execute()
            if not response.data:
                return None
            row = response.data[0]
            logger.info(f"从Supabase获取岗位ID={id}成功")
            return cls(
                id=row["id"],
                title=row["title"],
                salary_range=row.get("salary_range", ""),
                description=row["description"],
                requirements=row["requirements"],
                department=row["department"],
                job_category=row.get("job_category", ""),
                experience=row.get("experience", ""),
                education=row.get("education", ""),
                created_at=row["created_at"],
                status=row.get("status", "online"),
                interview_rounds=row.get("interview_rounds", "initial_and_retest")
            )
        except Exception as e:
            logger.error(f"从Supabase获取岗位ID={id}失败: {str(e)}")
            raise Exception(f"获取岗位详情失败: {str(e)}")

    @classmethod
    def get_all(cls, search: str = None, online_only: bool = False) -> List['Job']:
        try:
            query = supabase.table("jobs").select("*")
            
            if online_only:
                query = query.eq("status", "online")
            
            if search:
                query = query.or_(f"title.ilike.%{search}%,department.ilike.%{search}%")
            
            response = query.order("created_at", desc=True).execute()
            
            today_counter, total_counter = cls._get_resume_counts()
            
            jobs = []
            for row in response.data:
                job_id = row["id"]
                jobs.append(cls(
                    id=job_id,
                    title=row["title"],
                    salary_range=row.get("salary_range", ""),
                    description=row["description"],
                    requirements=row["requirements"],
                    department=row["department"],
                    job_category=row.get("job_category", ""),
                    experience=row.get("experience", ""),
                    education=row.get("education", ""),
                    created_at=row["created_at"],
                    status=row.get("status", "online"),
                    interview_rounds=row.get("interview_rounds", "initial_and_retest"),
                    today_count=today_counter.get(job_id, 0),
                    total_count=total_counter.get(job_id, 0)
                ))
            logger.info(f"从Supabase获取岗位列表成功，共{len(jobs)}条")
            return jobs
        except Exception as e:
            logger.error(f"从Supabase获取岗位列表失败: {str(e)}")
            raise Exception(f"获取岗位列表失败: {str(e)}")

    @classmethod
    def get_by_category(cls, category: str, online_only: bool = False) -> List['Job']:
        try:
            query = supabase.table("jobs").select("*").eq("job_category", category)
            
            if online_only:
                query = query.eq("status", "online")
            
            response = query.order("created_at", desc=True).execute()
            
            today_counter, total_counter = cls._get_resume_counts()
            
            jobs = []
            for row in response.data:
                job_id = row["id"]
                jobs.append(cls(
                    id=job_id,
                    title=row["title"],
                    salary_range=row.get("salary_range", ""),
                    description=row["description"],
                    requirements=row["requirements"],
                    department=row["department"],
                    job_category=row.get("job_category", ""),
                    experience=row.get("experience", ""),
                    education=row.get("education", ""),
                    created_at=row["created_at"],
                    status=row.get("status", "online"),
                    interview_rounds=row.get("interview_rounds", "initial_and_retest"),
                    today_count=today_counter.get(job_id, 0),
                    total_count=total_counter.get(job_id, 0)
                ))
            logger.info(f"从Supabase获取岗位分类={category}成功，共{len(jobs)}条")
            return jobs
        except Exception as e:
            logger.error(f"从Supabase获取岗位分类失败: {str(e)}")
            raise Exception(f"获取岗位列表失败: {str(e)}")

    def update(self, title: str, salary_range: str = "", description: str = "", requirements: str = "", department: str = "",
               job_category: str = "", experience: str = "", education: str = "", status: str = None, interview_rounds: str = None) -> 'Job':
        data = {
            "title": title,
            "salary_range": salary_range or "",
            "description": description,
            "requirements": requirements,
            "department": department,
            "job_category": job_category,
            "experience": experience,
            "education": education
        }
        if status is not None:
            data["status"] = status
        if interview_rounds is not None:
            data["interview_rounds"] = interview_rounds
        try:
            supabase.table("jobs").update(data).eq("id", self.id).execute()
            logger.info(f"在Supabase更新岗位成功，ID={self.id}")
            self.title = title
            self.salary_range = salary_range or ""
            self.description = description
            self.requirements = requirements
            self.department = department
            self.job_category = job_category
            self.experience = experience
            self.education = education
            if status is not None:
                self.status = status
            if interview_rounds is not None:
                self.interview_rounds = interview_rounds
            return self
        except Exception as e:
            logger.error(f"在Supabase更新岗位失败: {str(e)}")
            raise Exception(f"更新岗位失败: {str(e)}")

    def delete(self):
        try:
            supabase.table("jobs").delete().eq("id", self.id).execute()
            logger.info(f"在Supabase删除岗位成功，ID={self.id}")
        except Exception as e:
            logger.error(f"在Supabase删除岗位失败: {str(e)}")
            raise Exception(f"删除岗位失败: {str(e)}")

    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "title": self.title,
            "salary_range": self.salary_range,
            "description": self.description,
            "requirements": self.requirements,
            "department": self.department,
            "job_category": self.job_category,
            "experience": self.experience,
            "education": self.education,
            "created_at": self.created_at,
            "status": self.status,
            "interview_rounds": self.interview_rounds,
            "today_count": self.today_count,
            "total_count": self.total_count
        }
