import asyncio
import logging
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

scheduler_task = None
scheduler_running = False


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
                await _cleanup_rejected_candidates()
                await _update_interview_status()
            except Exception as e:
                logger.error(f"定时任务执行失败: {str(e)}")
            finally:
                scheduler_running = False
        await asyncio.sleep(60)


async def _cleanup_rejected_candidates():
    max_retries = 3
    retry_delay = 5

    for attempt in range(max_retries):
        try:
            from app.database import supabase, get_supabase
            from app.services.resume_service import ResumeService
            import os

            if supabase is None:
                return

            resume_service = ResumeService(get_supabase())

            now = datetime.now()
            cutoff = (now - timedelta(hours=1)).strftime("%Y-%m-%d %H:%M:%S")

            response = supabase.table("candidates").select("id, name, resume_path").eq("status", "待淘汰").lt("status_changed_at", cutoff).execute()
            if response.data:
                for candidate in response.data:
                    cid = candidate["id"]
                    name = candidate["name"]
                    resume_path = candidate.get("resume_path")

                    if resume_path:
                        try:
                            await resume_service.delete_from_any(resume_path)
                            logger.info(f"已删除简历文件: {resume_path}")
                        except Exception as file_error:
                            logger.warning(f"简历文件删除失败: {file_error}")

                    supabase.table("interviews").delete().eq("candidate_id", cid).execute()
                    supabase.table("candidates").delete().eq("id", cid).execute()
                    logger.info(f"已自动清理待淘汰候选人: {name} (ID: {cid})")

                logger.info(f"共清理 {len(response.data)} 名待淘汰候选人")
            return

        except Exception as e:
            error_str = str(e)
            if attempt < max_retries - 1:
                if "10060" in error_str or "timed out" in error_str.lower() or "Server disconnected" in error_str:
                    logger.warning(f"清理待淘汰候选人失败（尝试 {attempt+1}/{max_retries}），{retry_delay}秒后重试: {error_str}")
                    await asyncio.sleep(retry_delay)
                    retry_delay *= 2
                else:
                    logger.error(f"清理待淘汰候选人失败: {error_str}")
                    return
            else:
                logger.error(f"清理待淘汰候选人失败（已重试{max_retries}次）: {error_str}")
                return


async def _update_interview_status():
    max_retries = 3
    retry_delay = 5

    for attempt in range(max_retries):
        try:
            from app.models.candidate import Candidate
            from app.models.interview import Interview
            from app.database import supabase
            from app.schemas.interview import InterviewUpdate
            from app.websocket_manager import manager

            now = datetime.now()
            if supabase is None:
                return

            response1 = supabase.table("candidates").select("id, status").eq("status", "已安排面试").execute()
            response2 = supabase.table("candidates").select("id, status").eq("status", "面试中").execute()
            candidates_to_check = (response1.data or []) + (response2.data or [])

            logger.info(f"检查候选人状态，待处理: {len(candidates_to_check)}")

            for candidate in candidates_to_check:
                candidate_id = candidate["id"]
                current_status = candidate["status"]

                interview_response = supabase.table("interviews").select("*").eq("candidate_id", candidate_id).execute()
                interviews = [i for i in (interview_response.data or []) if not i.get("result")]

                if not interviews:
                    continue

                interview = interviews[0]
                interview_date_str = interview.get("interview_date")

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
                        Interview.update(interview["id"], InterviewUpdate(result="待定", approval_status="pending_hr"))
                        Candidate.update_status(candidate_id, "待HR审批")
                        
                        try:
                            from app.services.webhook_service import webhook_service
                            from app.services.feishu_card_service import feishu_card_service
                            from app.models.job import Job
                            
                            updated_interview = Interview.get_by_id(interview["id"])
                            candidate_obj = Candidate.get_by_id(candidate_id)
                            job = Job.get_by_id(candidate_obj.job_id) if candidate_obj and candidate_obj.job_id else None
                            
                            logger.info(f"[调试] 定时任务触发HR审批通知: candidate_id={candidate_id}, hr_name={updated_interview.hr_name}")
                            
                            try:
                                await webhook_service.notify_hr_approval_required(
                                    candidate_name=candidate_obj.name if candidate_obj else "未知",
                                    job_title=job.title if job else None,
                                    interviewer=updated_interview.interviewer,
                                    interview_result=updated_interview.result or "待填写",
                                    feedback=updated_interview.feedback or "",
                                    hr_name=updated_interview.hr_name
                                )
                                logger.info(f"[调试] 定时任务群聊通知发送完成")
                            except Exception as e:
                                logger.error(f"[调试] 定时任务发送群聊通知失败: {e}", exc_info=True)
                            
                            try:
                                await feishu_card_service.send_hr_approval_notification(
                                    interview=updated_interview,
                                    candidate=candidate_obj,
                                    job=job
                                )
                                logger.info(f"[调试] 定时任务个人卡片通知发送完成")
                            except Exception as e:
                                logger.error(f"[调试] 定时任务发送个人卡片通知失败: {e}", exc_info=True)
                        except Exception as notify_error:
                            logger.error(f"[调试] 定时任务通知流程失败: {notify_error}", exc_info=True)
                        
                        try:
                            await manager.broadcast("interview_approval_updated", {"id": interview["id"], "candidate_id": candidate_id, "action": "auto_pending", "level": "hr"})
                        except Exception as ws_error:
                            logger.warning(f"WebSocket广播失败: {ws_error}")
                        logger.info(f"候选人 {candidate_id} 面试超时30分钟，自动进入审批流程（待HR审批）")
            return

        except Exception as e:
            error_str = str(e)
            if attempt < max_retries - 1:
                if "10060" in error_str or "timed out" in error_str.lower() or "Server disconnected" in error_str:
                    logger.warning(f"更新面试状态失败（尝试 {attempt+1}/{max_retries}），{retry_delay}秒后重试: {error_str}")
                    await asyncio.sleep(retry_delay)
                    retry_delay *= 2
                else:
                    logger.error(f"更新面试状态失败: {error_str}")
                    return
            else:
                logger.error(f"更新面试状态失败（已重试{max_retries}次）: {error_str}")
                return