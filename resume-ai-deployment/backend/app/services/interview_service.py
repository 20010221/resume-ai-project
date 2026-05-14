from app.models.interview import Interview
from app.models.candidate import Candidate
from app.schemas.interview import InterviewCreate

class InterviewService:
    def schedule_interview(self, interview_data: InterviewCreate):
        """安排面试"""
        # 检查候选人是否存在
        candidate = Candidate.get_by_id(interview_data.candidate_id)
        if not candidate:
            raise Exception("候选人不存在")
        
        # 创建面试记录
        interview = Interview.create(interview_data)
        
        # 更新候选人状态为面试中
        from app.schemas.candidate import CandidateUpdate
        candidate_update = CandidateUpdate(status="面试中")
        Candidate.update(interview_data.candidate_id, candidate_update)
        
        return interview
    
    def update_interview_result(self, interview_id, result):
        """更新面试结果"""
        # 获取面试信息
        interview = Interview.get_by_id(interview_id)
        if not interview:
            raise Exception("面试不存在")
        
        # 更新面试结果
        from app.schemas.interview import InterviewUpdate
        interview_update = InterviewUpdate(result=result)
        updated_interview = Interview.update(interview_id, interview_update)
        
        # 根据面试结果更新候选人状态
        candidate_status = "已录用" if result == "通过" else "已拒绝"
        from app.schemas.candidate import CandidateUpdate
        candidate_update = CandidateUpdate(status=candidate_status)
        Candidate.update(interview.candidate_id, candidate_update)
        
        return updated_interview
