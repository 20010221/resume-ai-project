import asyncio
import logging
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

scheduler_task = None
scheduler_running = False
_reminder_check_counter = 0
_reminder_counter = 0


def start_scheduler():
    global scheduler_task
    if scheduler_task is None:
        scheduler_task = asyncio.create_task(_run_scheduler())
        logger.info("定时任务调度器已启动")


async def _run_scheduler():
    global scheduler_running
    while True:
        if scheduler_running:
            logger.warning("上一次定时任务尚未完成，跳过本次执行")
        else:
            scheduler_running = True
            try:
                await _cleanup_upload_records()
                await _cleanup_rejected_candidates()
                await _update_interview_status()
                await _check_interview_reminders()
                await _check_pending_approval_reminders()
            except Exception as e:
                logger.error(f"定时任务执行失败: {str(e)}")
            finally:
                scheduler_running = False
        await asyncio.sleep(60)


async def _cleanup_upload_records():
    try:
        from app.models.db_repository import UploadRecordRepo

        now = datetime.now()
        cutoff = (now - timedelta(hours=24)).strftime("%Y-%m-%d %H:%M:%S")

        count = await UploadRecordRepo.cleanup_old(cutoff)
        if count > 0:
            logger.info(f"已清理 {count} 条超过24小时的上传记录")
    except Exception as e:
        logger.error(f"清理上传记录失败: {str(e)}")


async def _cleanup_rejected_candidates():
    try:
        from app.models.db_repository import CandidateRepo, InterviewRepo
        from app.services.resume_service import ResumeService

        resume_service = ResumeService()

        now = datetime.now()
        cutoff = (now - timedelta(hours=1)).strftime("%Y-%m-%d %H:%M:%S")

        candidates = await CandidateRepo.get_candidates_for_cleanup(cutoff)
        for cid, name, resume_path in candidates:
            if resume_path:
                try:
                    await resume_service.delete_from_any(resume_path)
                    logger.info(f"已删除简历文件: {resume_path}")
                except Exception as file_error:
                    logger.warning(f"简历文件删除失败: {file_error}")

            await InterviewRepo.delete_by_candidate_id(cid)
            await CandidateRepo.delete(cid)
            logger.info(f"已自动清理待淘汰候选人: {name} (ID: {cid})")

        if candidates:
            logger.info(f"共清理 {len(candidates)} 名待淘汰候选人")
    except Exception as e:
        logger.error(f"清理待淘汰候选人失败: {str(e)}")


async def _update_interview_status():
    try:
        from app.models.db_repository import CandidateRepo, InterviewRepo, JobRepo
        from app.websocket_manager import manager

        now = datetime.now()

        scheduled = await CandidateRepo.get_by_status("已安排面试")
        interviewing = await CandidateRepo.get_by_status("面试中")
        candidates_to_check = list(scheduled) + list(interviewing)

        logger.info(f"检查候选人状态，待处理: {len(candidates_to_check)}")

        for candidate in candidates_to_check:
            candidate_id = candidate.id
            current_status = candidate.status

            interviews = await InterviewRepo.get_by_candidate_id(candidate_id)
            pending_interviews = [i for i in interviews if not i.result]

            if not pending_interviews:
                continue

            interview = pending_interviews[0]
            interview_date_str = interview.interview_date

            if not interview_date_str:
                continue

            try:
                if "T" in interview_date_str:
                    interview_date = datetime.strptime(interview_date_str.replace("T", " ").split(".")[0], "%Y-%m-%d %H:%M:%S")
                else:
                    interview_date = datetime.strptime(interview_date_str, "%Y-%m-%d %H:%M")
            except ValueError:
                continue

            if now >= interview_date + timedelta(minutes=30):
                if current_status in ["已安排面试", "面试中"]:
                    await InterviewRepo.update(interview.id, {"result": "待定", "approval_status": "pending_hr"})
                    await CandidateRepo.update_status(candidate_id, "待HR审批")

                    try:
                        from app.services.webhook_service import webhook_service
                        from app.services.feishu_card_service import feishu_card_service

                        updated_interview = await InterviewRepo.get_by_id(interview.id)
                        candidate_obj = await CandidateRepo.get_by_id(candidate_id)
                        job = await JobRepo.get_by_id(candidate_obj.job_id) if candidate_obj and candidate_obj.job_id else None

                        try:
                            await webhook_service.notify_hr_approval_required(
                                candidate_name=candidate_obj.name if candidate_obj else "未知",
                                job_title=job.title if job else None,
                                interviewer=updated_interview.interviewer,
                                interview_result=updated_interview.result or "待填写",
                                feedback=updated_interview.feedback or "",
                                hr_name=updated_interview.hr_name
                            )
                        except Exception as e:
                            logger.error(f"定时任务发送群聊通知失败: {e}")

                        try:
                            await feishu_card_service.send_hr_approval_notification(
                                interview=updated_interview,
                                candidate=candidate_obj,
                                job=job
                            )
                        except Exception as e:
                            logger.error(f"定时任务发送个人卡片通知失败: {e}")
                    except Exception as notify_error:
                        logger.error(f"定时任务通知流程失败: {notify_error}")

                    try:
                        await manager.broadcast("interview_approval_updated", {"id": interview.id, "candidate_id": candidate_id, "action": "auto_pending", "level": "hr"})
                    except Exception as ws_error:
                        logger.warning(f"WebSocket广播失败: {ws_error}")
                    logger.info(f"候选人 {candidate_id} 面试超时30分钟，自动进入审批流程（待HR审批）")
    except Exception as e:
        logger.error(f"更新面试状态失败: {str(e)}")


async def _check_interview_reminders():
    global _reminder_check_counter
    _reminder_check_counter += 1
    if _reminder_check_counter < 15:
        return
    _reminder_check_counter = 0

    try:
        from app.models.db_repository import InterviewRepo, CandidateRepo, JobRepo
        from app.services.webhook_service import webhook_service
        from app.services.feishu_card_service import feishu_card_service
        from app.websocket_manager import manager

        interviews = await InterviewRepo.get_with_reminders()
        if not interviews:
            return

        for interview in interviews:
            interview_id = interview.id
            candidate_id = interview.candidate_id

            await InterviewRepo.update(interview_id, {"reminder_enabled": False})

            candidate = await CandidateRepo.get_by_id(candidate_id) if candidate_id else None
            job = await JobRepo.get_by_id(candidate.job_id) if candidate and candidate.job_id else None

            candidate_name = candidate.name if candidate else "未知"
            job_title = job.title if job else None
            interviewer = interview.interviewer or ""
            hr_name = interview.hr_name or ""
            reminder_date = interview.reminder_date or ""

            try:
                await webhook_service.notify_interview_reminder(
                    candidate_name=candidate_name,
                    job_title=job_title,
                    interviewer=interviewer,
                    hr_name=hr_name,
                    reminder_date=reminder_date
                )
            except Exception:
                pass

            try:
                await feishu_card_service.send_interview_reminder_notification(
                    interview=interview,
                    candidate=candidate,
                    job=job,
                    reminder_date=reminder_date
                )
            except Exception:
                pass

            try:
                await manager.broadcast("interview_reminder", {"id": interview_id, "candidate_id": candidate_id})
            except Exception:
                pass
    except Exception as e:
        logger.error(f"面试提醒检查失败: {e}")


async def _check_pending_approval_reminders():
    global _reminder_counter
    _reminder_counter += 1
    if _reminder_counter < 30:
        return
    _reminder_counter = 0

    try:
        from app.models.db_repository import InterviewRepo
        from app.websocket_manager import manager

        hr_reminders = {}
        director_reminders = {}
        boss_count = 0

        pending_hr = await InterviewRepo.get_by_approval_status("pending_hr")
        for interview in pending_hr:
            hr_name = interview.hr_name
            if hr_name:
                hr_reminders[hr_name] = hr_reminders.get(hr_name, 0) + 1

        pending_interviewer = await InterviewRepo.get_by_approval_status("pending_interviewer")
        for interview in pending_interviewer:
            interviewer_str = interview.interviewer or ""
            if interviewer_str:
                for name in interviewer_str.replace("、", ",").replace("，", ",").split(","):
                    name = name.strip()
                    if name:
                        director_reminders[name] = director_reminders.get(name, 0) + 1

        pending_boss = await InterviewRepo.get_by_approval_status("pending_boss")
        boss_count = len(pending_boss)

        for hr_name, count in hr_reminders.items():
            try:
                await manager.broadcast("personal_reminder", {
                    "message": f"您有{count}项面试待审批",
                    "target_role": "hr",
                    "target_name": hr_name
                })
            except Exception as e:
                logger.warning(f"发送HR审批提醒WebSocket失败: {e}")

        for director_name, count in director_reminders.items():
            try:
                await manager.broadcast("personal_reminder", {
                    "message": f"您有{count}项面试待审批",
                    "target_role": "director",
                    "target_name": director_name
                })
            except Exception as e:
                logger.warning(f"发送面试官审批提醒WebSocket失败: {e}")

        if boss_count > 0:
            try:
                await manager.broadcast("personal_reminder", {
                    "message": f"您有{boss_count}项面试待审批",
                    "target_role": "boss",
                    "target_name": None
                })
            except Exception as e:
                logger.warning(f"发送Boss审批提醒WebSocket失败: {e}")

        logger.info(f"审批提醒检查完成: HR({len(hr_reminders)}人), 面试官({len(director_reminders)}人), Boss({boss_count}项)")
    except Exception as e:
        logger.error(f"审批提醒检查失败: {e}")
