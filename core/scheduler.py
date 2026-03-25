"""
Job Scheduler for running automated job search and applications hourly
"""
import time
import threading
from datetime import datetime, timedelta
from typing import Callable, List, Optional
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.triggers.cron import CronTrigger
from apscheduler.events import EVENT_JOB_EXECUTED, EVENT_JOB_ERROR

from config.settings import SCHEDULER_CONFIG
from core.logger import logger, log_application_event


class JobApplicationScheduler:
    """Scheduler for automated job application tasks"""
    
    def __init__(self):
        self.scheduler = BackgroundScheduler(timezone=SCHEDULER_CONFIG["timezone"])
        self.jobs = {}
        self.is_running = False
        self._lock = threading.Lock()
        
        # Add listeners for job events
        self.scheduler.add_listener(
            self._on_job_executed, 
            EVENT_JOB_EXECUTED
        )
        self.scheduler.add_listener(
            self._on_job_error, 
            EVENT_JOB_ERROR
        )
    
    def _on_job_executed(self, event):
        """Callback when a job executes successfully"""
        logger.info(f"Job '{event.job_id}' executed successfully")
    
    def _on_job_error(self, event):
        """Callback when a job fails"""
        logger.error(f"Job '{event.job_id}' failed: {event.exception}")
        log_application_event(
            "ERROR",
            f"Scheduled job failed: {event.exception}",
            "scheduler",
            {"job_id": event.job_id}
        )
    
    def add_hourly_job(
        self, 
        func: Callable, 
        job_id: str,
        args: tuple = None,
        kwargs: dict = None,
        start_immediately: bool = False
    ):
        """Add a job to run hourly"""
        with self._lock:
            if job_id in self.jobs:
                logger.warning(f"Job '{job_id}' already exists. Removing old job.")
                self.remove_job(job_id)
            
            trigger = IntervalTrigger(hours=1)
            
            job = self.scheduler.add_job(
                func=func,
                trigger=trigger,
                id=job_id,
                args=args,
                kwargs=kwargs,
                replace_existing=True,
                max_instances=1,  # Prevent concurrent execution
                coalesce=True  # Catch up missed jobs
            )
            
            self.jobs[job_id] = job
            logger.info(f"Added hourly job: {job_id}")
            
            # Run immediately if requested
            if start_immediately:
                func(*(args or ()), **(kwargs or {}))
    
    def add_daily_job(
        self, 
        func: Callable, 
        job_id: str,
        hour: int,
        minute: int = 0,
        args: tuple = None,
        kwargs: dict = None
    ):
        """Add a job to run daily at a specific time"""
        with self._lock:
            if job_id in self.jobs:
                self.remove_job(job_id)
            
            trigger = CronTrigger(hour=hour, minute=minute)
            
            job = self.scheduler.add_job(
                func=func,
                trigger=trigger,
                id=job_id,
                args=args,
                kwargs=kwargs,
                replace_existing=True,
                max_instances=1
            )
            
            self.jobs[job_id] = job
            logger.info(f"Added daily job: {job_id} at {hour:02d}:{minute:02d}")
    
    def add_custom_job(
        self,
        func: Callable,
        job_id: str,
        trigger,
        args: tuple = None,
        kwargs: dict = None
    ):
        """Add a job with a custom trigger"""
        with self._lock:
            if job_id in self.jobs:
                self.remove_job(job_id)
            
            job = self.scheduler.add_job(
                func=func,
                trigger=trigger,
                id=job_id,
                args=args,
                kwargs=kwargs,
                replace_existing=True,
                max_instances=1
            )
            
            self.jobs[job_id] = job
            logger.info(f"Added custom job: {job_id}")
    
    def remove_job(self, job_id: str):
        """Remove a scheduled job"""
        with self._lock:
            try:
                self.scheduler.remove_job(job_id)
                del self.jobs[job_id]
                logger.info(f"Removed job: {job_id}")
            except Exception as e:
                logger.warning(f"Could not remove job '{job_id}': {e}")
    
    def start(self):
        """Start the scheduler"""
        if not self.is_running:
            self.scheduler.start()
            self.is_running = True
            logger.info("Scheduler started")
            log_application_event("INFO", "Scheduler started", "scheduler")
    
    def stop(self):
        """Stop the scheduler"""
        if self.is_running:
            self.scheduler.shutdown()
            self.is_running = False
            logger.info("Scheduler stopped")
            log_application_event("INFO", "Scheduler stopped", "scheduler")
    
    def pause_job(self, job_id: str):
        """Pause a specific job"""
        with self._lock:
            if job_id in self.jobs:
                self.scheduler.pause_job(job_id)
                logger.info(f"Paused job: {job_id}")
    
    def resume_job(self, job_id: str):
        """Resume a paused job"""
        with self._lock:
            if job_id in self.jobs:
                self.scheduler.resume_job(job_id)
                logger.info(f"Resumed job: {job_id}")
    
    def get_job_status(self) -> List[dict]:
        """Get status of all scheduled jobs"""
        status = []
        for job_id, job in self.jobs.items():
            status.append({
                "id": job_id,
                "next_run": job.next_run_time.isoformat() if job.next_run_time else None,
                "trigger": str(job.trigger),
                "paused": job.paused
            })
        return status
    
    def run_job_now(self, job_id: str):
        """Manually trigger a job to run immediately"""
        with self._lock:
            if job_id in self.jobs:
                job = self.jobs[job_id]
                job.modify(next_run_time=datetime.now())
                logger.info(f"Scheduled immediate execution for job: {job_id}")


# Global scheduler instance
scheduler = JobApplicationScheduler()


def schedule_job_search(job_search_func: Callable):
    """Schedule the main job search and application function"""
    scheduler.add_hourly_job(
        func=job_search_func,
        job_id="hourly_job_search",
        start_immediately=False
    )


def schedule_daily_report(report_func: Callable, hour: int = 18, minute: int = 0):
    """Schedule a daily summary report"""
    scheduler.add_daily_job(
        func=report_func,
        job_id="daily_report",
        hour=hour,
        minute=minute
    )


def schedule_cleanup(cleanup_func: Callable, hour: int = 3, minute: int = 0):
    """Schedule database cleanup (runs at 3 AM daily)"""
    scheduler.add_daily_job(
        func=cleanup_func,
        job_id="daily_cleanup",
        hour=hour,
        minute=minute
    )
