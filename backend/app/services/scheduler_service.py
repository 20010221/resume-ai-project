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
                await _check_interview_schedule_reminders()
                await _check_interview_reminders()
                await _check_pending_approval_reminders()
            except Exception as e:
                logger.error(f"定时任务执行失败: {str(e)}")
            finally:
                scheduler_running = False
        await asyncio.sleep(60)


async def _cleanup_upload_records():
    """[ENHANCE-UPLOAD] 清理超过24小时的上传记录（仅删记录，不删文件）"""
    max_retries = 3
    retry_delay = 5

    for attempt in range(max_retries):
        try:
            from app.database import supabase

            if supabase is None:
                return

            now = datetime.now()
            cutoff = (now - timedelta(hours=24)).strftime("%Y-%m-%d %H:%M:%S")

            response = supabase.table("upload_records").select("id").lt("created_at", cutoff).execute()
            if response.data:
                record_ids = [r["id"] for r in response.data]
                supabase.table("upload_records").delete().in_("id", record_ids).execute()
                logger.info(f"[ENHANCE-UPLOAD] 已清理 {len(record_ids)} 条超过24小时的上传记录")
            return

        except Exception as e:
            error_str = str(e)
            if attempt < max_retries - 1:
                if "10060" in error_str or "timed out" in error_str.lower() or "Server disconnected" in error_str:
                    logger.warning(f"清理上传记录失败（尝试 {attempt+1}/{max_retries}），{retry_delay}秒后重试: {error_str}")
                    await asyncio.sleep(retry_delay)
                    retry_delay *= 2
                else:
                    logger.error(f"清理上传记录失败: {error_str}")
                    return
            else:
                logger.error(f"清理上传记录失败（已重试{max_retries}次）: {error_str}")
                return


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


async def _check_interview_reminders():
    global _reminder_check_counter
    _reminder_check_counter += 1
    if _reminder_check_counter < 15:
        return
    _reminder_check_counter = 0

    max_retries = 3
    retry_delay = 5

    for attempt in range(max_retries):
        try:
            from app.database import supabase
            from app.models.interview import Interview
            from app.models.candidate import Candidate
            from app.models.job import Job
            from app.schemas.interview import InterviewUpdate
            from app.services.webhook_service import webhook_service
            from app.services.feishu_card_service import feishu_card_service
            from app.services.settings_service import SettingsService
            from app.websocket_manager import manager
            from datetime import datetime

            if supabase is None:
                return

            settings_service = SettingsService()
            settings = settings_service.get_settings()
            reminder_hours = settings.get("system", {}).get("interview_reminder_hours", 1)

            now = datetime.now()
            
            response = supabase.table("interviews").select("*").eq("reminder_enabled", True).lte("reminder_date", now.isoformat()).execute()

            if response.data:
                for interview_row in response.data:
                    interview_id = interview_row["id"]
                    candidate_id = interview_row.get("candidate_id")

                    Interview.update(interview_id, InterviewUpdate(reminder_enabled=False))

                    candidate = Candidate.get_by_id(candidate_id) if candidate_id else None
                    job = Job.get_by_id(candidate.job_id) if candidate and candidate.job_id else None

                    candidate_name = candidate.name if candidate else "未知"
                    job_title = job.title if job else None
                    interviewer = interview_row.get("interviewer", "")
                    hr_name = interview_row.get("hr_name", "")
                    reminder_date = interview_row.get("reminder_date", "")

                    try:
                        await webhook_service.notify_interview_reminder(
                            candidate_name=candidate_name,
                            job_title=job_title,
                            interviewer=interviewer,
                            hr_name=hr_name,
                            reminder_date=reminder_date
                        )
                    except Exception as e:
                        pass

                    try:
                        interview_obj = Interview.get_by_id(interview_id)
                        await feishu_card_service.send_interview_reminder_notification(
                            interview=interview_obj,
                            candidate=candidate,
                            job=job,
                            reminder_date=reminder_date
                        )
                    except Exception as e:
                        pass

                    try:
                        await manager.broadcast("interview_reminder", {"id": interview_id, "candidate_id": candidate_id})
                    except Exception as e:
                        pass

            auto_reminder_response = supabase.table("interviews").select("*").is_("result", "null").not_.is_("interview_date", "null").not_.is_("interviewer", "null").execute()

            if auto_reminder_response.data:
                for interview_row in auto_reminder_response.data:
                    interview_id = interview_row["id"]
                    candidate_id = interview_row.get("candidate_id")
                    interview_date_str = interview_row.get("interview_date")
                    
                    if not interview_date_str:
                        continue
                    
                    try:
                        if "T" in interview_date_str:
                            interview_date = datetime.strptime(interview_date_str.replace("T", " ").split(".")[0], "%Y-%m-%d %H:%M:%S")
                        else:
                            interview_date = datetime.strptime(interview_date_str, "%Y-%m-%d %H:%M")
                    except ValueError:
                        continue

                    reminder_time = interview_date - timedelta(hours=reminder_hours)
                    
                    if now >= reminder_time and now < interview_date:
                        auto_reminder_sent = interview_row.get("auto_reminder_sent", False)
                        
                        if not auto_reminder_sent:
                            candidate = Candidate.get_by_id(candidate_id) if candidate_id else None
                            job = Job.get_by_id(candidate.job_id) if candidate and candidate.job_id else None

                            candidate_name = candidate.name if candidate else "未知"
                            job_title = job.title if job else None
                            interviewer = interview_row.get("interviewer", "")

                            try:
                                await webhook_service.notify_interview_reminder(
                                    candidate_name=candidate_name,
                                    job_title=job_title,
                                    interviewer=interviewer,
                                    hr_name=interview_row.get("hr_name", ""),
                                    reminder_date=interview_date_str
                                )
                            except Exception as e:
                                logger.warning(f"发送自动面试提醒Webhook失败: {e}")

                            try:
                                interview_obj = Interview.get_by_id(interview_id)
                                await feishu_card_service.send_interview_reminder_notification(
                                    interview=interview_obj,
                                    candidate=candidate,
                                    job=job,
                                    reminder_date=interview_date_str
                                )
                            except Exception as e:
                                logger.warning(f"发送自动面试提醒卡片失败: {e}")

                            try:
                                await manager.broadcast("interview_reminder", {
                                    "id": interview_id, 
                                    "candidate_id": candidate_id,
                                    "message": f"面试即将开始：候选人{candidate_name}的面试将在{reminder_hours}小时后开始"
                                })
                            except Exception as e:
                                logger.warning(f"发送自动面试提醒WebSocket失败: {e}")

                            try:
                                supabase.table("interviews").update({"auto_reminder_sent": True}).eq("id", interview_id).execute()
                            except Exception as e:
                                logger.warning(f"更新自动提醒状态失败: {e}")

            return

        except Exception as e:
            error_str = str(e)
            if attempt < max_retries - 1:
                if "10060" in error_str or "timed out" in error_str.lower() or "Server disconnected" in error_str:
                    await asyncio.sleep(retry_delay)
                    retry_delay *= 2
                else:
                    return
            else:
                return


async def _check_pending_approval_reminders():
    global _reminder_counter
    _reminder_counter += 1
    if _reminder_counter < 30:
        return
    _reminder_counter = 0

    try:
        from app.database import supabase
        from app.websocket_manager import manager

        if supabase is None:
            return

        hr_reminders = {}
        director_reminders = {}
        boss_count = 0

        pending_hr_resp = supabase.table("interviews").select("hr_name").eq("approval_status", "pending_hr").execute()
        for row in (pending_hr_resp.data or []):
            hr_name = row.get("hr_name")
            if hr_name:
                hr_reminders[hr_name] = hr_reminders.get(hr_name, 0) + 1

        pending_interviewer_resp = supabase.table("interviews").select("interviewer").eq("approval_status", "pending_interviewer").execute()
        for row in (pending_interviewer_resp.data or []):
            interviewer_str = row.get("interviewer", "")
            if interviewer_str:
                for name in interviewer_str.replace("、", ",").replace("，", ",").split(","):
                    name = name.strip()
                    if name:
                        director_reminders[name] = director_reminders.get(name, 0) + 1

        pending_boss_resp = supabase.table("interviews").select("id").eq("approval_status", "pending_boss").execute()
        boss_count = len(pending_boss_resp.data or [])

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


async def _check_interview_schedule_reminders():
    """检查面试安排提醒 - 通过初筛后需要提醒HR安排面试"""
    global _reminder_check_counter
    _reminder_check_counter += 1
    if _reminder_check_counter < 15:
        return
    _reminder_check_counter = 0

    max_retries = 3
    retry_delay = 5

    for attempt in range(max_retries):
        try:
            from app.database import supabase
            from app.models.candidate import Candidate
            from app.models.job import Job
            from app.services.settings_service import SettingsService
            from app.services.webhook_service import webhook_service
            from app.websocket_manager import manager

            if supabase is None:
                return

            settings_service = SettingsService()
            settings = settings_service.get_settings()
            reminder_minutes = settings.get("system", {}).get("interview_schedule_reminder_minutes", 60)

            now = datetime.now()
            cutoff_time = (now - timedelta(minutes=reminder_minutes)).strftime("%Y-%m-%d %H:%M:%S")

            response = supabase.table("candidates").select("*").eq("status", "通过初筛").lt("status_changed_at", cutoff_time).execute()
            
            if not response.data:
                return

            for candidate_row in response.data:
                candidate_id = candidate_row["id"]
                candidate_name = candidate_row.get("name", "未知")
                job_id = candidate_row.get("job_id")
                
                interview_response = supabase.table("interviews").select("id").eq("candidate_id", candidate_id).execute()
                if interview_response.data:
                    has_scheduled = any(
                        i.get("interview_date") or i.get("interviewer")
                        for i in interview_response.data
                    )
                    if has_scheduled:
                        continue

                job = Job.get_by_id(job_id) if job_id else None
                job_title = job.title if job else "未知岗位"

                try:
                    await webhook_service.notify_interview_schedule_reminder(
                        candidate_name=candidate_name,
                        job_title=job_title,
                        reminder_minutes=reminder_minutes
                    )
                except Exception as e:
                    logger.warning(f"发送面试安排提醒Webhook失败: {e}")

                try:
                    await manager.broadcast("interview_schedule_reminder", {
                        "candidate_id": candidate_id,
                        "candidate_name": candidate_name,
                        "job_title": job_title,
                        "message": f"候选人{candidate_name}({job_title})通过初筛已超过{reminder_minutes}分钟，请及时安排面试"
                    })
                except Exception as e:
                    logger.warning(f"发送面试安排提醒WebSocket失败: {e}")

            logger.info(f"面试安排提醒检查完成，共{len(response.data)}位候选人需要提醒")
            return

        except Exception as e:
            error_str = str(e)
            if attempt < max_retries - 1:
                if "10060" in error_str or "timed out" in error_str.lower() or "Server disconnected" in error_str:
                    logger.warning(f"面试安排提醒检查失败（尝试 {attempt+1}/{max_retries}），{retry_delay}秒后重试: {error_str}")
                    await asyncio.sleep(retry_delay)
                    retry_delay *= 2
                else:
                    logger.error(f"面试安排提醒检查失败: {error_str}")
                    return
            else:
                logger.error(f"面试安排提醒检查失败（已重试{max_retries}次）: {error_str}")
                return