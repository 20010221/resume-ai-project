from app.models.db_repository import InterviewRepo, CandidateRepo
from app.schemas.interview import InterviewCreate

class InterviewService:
    async def schedule_interview(self, interview_data: InterviewCreate):
        candidate = await CandidateRepo.get_by_id(interview_data.candidate_id)
        if not candidate:
            raise Exception("候选人不存在")

        data = {
            "candidate_id": interview_data.candidate_id,
            "interviewer": interview_data.interviewer,
            "interview_date": interview_data.interview_date,
            "interview_type": interview_data.interview_type,
        }
        interview = await InterviewRepo.create(data)

        await CandidateRepo.update_status(interview_data.candidate_id, "面试中")

        return interview

    async def update_interview_result(self, interview_id, result):
        interview = await InterviewRepo.get_by_id(interview_id)
        if not interview:
            raise Exception("面试不存在")

        await InterviewRepo.update(interview_id, {"result": result})

        candidate_status = "已录用" if result == "通过" else "已拒绝"
        await CandidateRepo.update_status(interview.candidate_id, candidate_status)

        updated = await InterviewRepo.get_by_id(interview_id)
        return updated
