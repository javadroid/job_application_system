"""
Main orchestrator for the Automated Job Application System
"""
import sys
import time
import argparse
from datetime import datetime
from typing import List, Dict
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from config.user_profile import USER_PROFILE, JOB_BOARDS
from config.settings import SCHEDULER_CONFIG
from core.database import db, JobApplication
from core.logger import logger, log_application_event, ApplicationLogger
from core.scheduler import scheduler, schedule_job_search, schedule_daily_report
from job_search import (
    JobSearchManager,
    LinkedInSearcher,
    IndeedSearcher,
    RemoteOKSearcher,
    WeWorkRemotelySearcher,
)
from application import email_sender, form_filler


class JobApplicationSystem:
    """
    Main orchestrator for the automated job application system
    """
    
    def __init__(self):
        self.search_manager = JobSearchManager()
        self._setup_searchers()
        self.applications_today = 0
        self.max_applications_per_day = SCHEDULER_CONFIG["max_applications_per_day"]
        
    def _setup_searchers(self):
        """Setup job searchers based on configuration"""
        if JOB_BOARDS["linkedin"]["enabled"]:
            self.search_manager.register_searcher(LinkedInSearcher())
        
        if JOB_BOARDS["indeed"]["enabled"]:
            self.search_manager.register_searcher(IndeedSearcher())
        
        if JOB_BOARDS["remoteok"]["enabled"]:
            self.search_manager.register_searcher(RemoteOKSearcher())
        
        if JOB_BOARDS["weworkremotely"]["enabled"]:
            self.search_manager.register_searcher(WeWorkRemotelySearcher())
    
    def run_job_search(self) -> Dict:
        """
        Run a complete job search and application cycle
        
        Returns:
            Dict with search results and application statistics
        """
        with ApplicationLogger("job_search_cycle"):
            logger.info("=" * 60)
            logger.info("Starting Job Search Cycle")
            logger.info("=" * 60)
            
            results = {
                "start_time": datetime.now().isoformat(),
                "jobs_found": 0,
                "new_jobs": 0,
                "applications_sent": 0,
                "applications_failed": 0,
                "errors": []
            }
            
            try:
                # Search all job sources
                all_jobs = self.search_manager.get_all_jobs()
                results["jobs_found"] = len(all_jobs)
                
                logger.info(f"Total jobs found: {len(all_jobs)}")
                
                # Process each job
                for job in all_jobs:
                    try:
                        # Check if already applied
                        if db.is_duplicate(job.job_id, job.company, job.title):
                            logger.info(f"Skipping duplicate: {job.title} at {job.company}")
                            continue
                        
                        # Check daily limit
                        if self.applications_today >= self.max_applications_per_day:
                            logger.info("Daily application limit reached")
                            break
                        
                        # Apply to job
                        application_result = self._apply_to_job(job)
                        
                        if application_result["success"]:
                            results["applications_sent"] += 1
                            results["new_jobs"] += 1
                            self.applications_today += 1
                        else:
                            results["applications_failed"] += 1
                            results["errors"].append(application_result["message"])
                        
                        # Rate limiting
                        time.sleep(2)
                        
                    except Exception as e:
                        logger.error(f"Error processing job {job.job_id}: {e}")
                        results["applications_failed"] += 1
                        results["errors"].append(str(e))
                
            except Exception as e:
                logger.error(f"Error in job search cycle: {e}")
                results["errors"].append(str(e))
            
            results["end_time"] = datetime.now().isoformat()
            
            # Log search history
            db.log_search(
                job_source="all",
                keywords=",".join(USER_PROFILE["search_keywords"][:3]),
                location="remote",
                jobs_found=results["jobs_found"],
                new_jobs=results["new_jobs"],
                applied_jobs=results["applications_sent"]
            )
            
            logger.info("=" * 60)
            logger.info(f"Job Search Cycle Complete")
            logger.info(f"Jobs Found: {results['jobs_found']}")
            logger.info(f"Applications Sent: {results['applications_sent']}")
            logger.info(f"Applications Failed: {results['applications_failed']}")
            logger.info("=" * 60)
            
            return results
    
    def _apply_to_job(self, job) -> Dict:
        """
        Apply to a single job
        
        Returns:
            Dict with 'success' and 'message' keys
        """
        logger.info(f"Applying to: {job.title} at {job.company}")
        
        # Create application record
        application = JobApplication(
            job_id=job.job_id,
            job_title=job.title,
            company_name=job.company,
            company_email=job.application_email,
            job_url=job.url,
            job_source=job.source,
            job_location=job.location,
            job_type=job.job_type or "Full-time",
            salary_range=job.salary,
            job_description=job.description[:2000],  # Limit description length
            application_method="unknown",
            application_url=job.application_url,
            status="pending"
        )
        
        # Save to database
        application_id = db.add_application(application)
        
        # Determine application method
        if job.application_email:
            # Apply via email
            result = self._apply_via_email(job, application_id)
            application.application_method = "email"
            
        elif job.application_url:
            # Apply via form
            result = self._apply_via_form(job, application_id)
            application.application_method = "form"
            
        else:
            result = {
                "success": False,
                "message": "No application method found"
            }
        
        # Update application status
        if result["success"]:
            db.update_application(
                application_id,
                status="applied",
                applied_at=datetime.now().isoformat(),
                application_method=application.application_method,
                notes=result.get("message", "")
            )
            
            log_application_event(
                "INFO",
                f"Successfully applied to {job.company} for {job.title}",
                "application_system",
                {"job_id": job.job_id, "method": application.application_method}
            )
        else:
            db.update_application(
                application_id,
                status="failed",
                error_message=result.get("message", ""),
                application_method=application.application_method
            )
        
        return result
    
    def _apply_via_email(self, job, application_id: int) -> Dict:
        """Apply to a job via email"""
        # Determine template based on job/industry
        template = "default"
        if any(word in job.description.lower() for word in ["fintech", "finance", "payment", "bank"]):
            template = "fintech"
        elif any(word in job.description.lower() for word in ["blockchain", "web3", "crypto", "solidity"]):
            template = "blockchain"
        
        # Generate company-specific reason
        company_reason = f"of {job.company}'s innovative work in the industry"
        
        return email_sender.send_application(
            recipient_email=job.application_email,
            job_title=job.title,
            company_name=job.company,
            template_name=template,
            company_reason=company_reason
        )
    
    def _apply_via_form(self, job, application_id: int) -> Dict:
        """Apply to a job via online form"""
        # For safety, we'll just fill the form but not submit
        # In production, you might want to enable auto-submit
        return form_filler.apply_to_job(
            application_url=job.application_url,
            job_title=job.title,
            company=job.company
        )
    
    def get_statistics(self) -> Dict:
        """Get application statistics"""
        return db.get_statistics()
    
    def get_recent_applications(self, limit: int = 20) -> List[Dict]:
        """Get recent applications"""
        applications = db.get_all_applications(limit=limit)
        return [app.to_dict() for app in applications]
    
    def reset_daily_counter(self):
        """Reset the daily application counter"""
        self.applications_today = 0
        logger.info("Daily application counter reset")
    
    def start_scheduler(self):
        """Start the hourly scheduler"""
        logger.info("Starting job application scheduler...")
        
        # Schedule hourly job search
        schedule_job_search(self.run_job_search)
        
        # Schedule daily report
        schedule_daily_report(self._send_daily_report, hour=18, minute=0)
        
        # Schedule daily counter reset
        schedule_daily_report(self.reset_daily_counter, hour=0, minute=1)
        
        # Start the scheduler
        scheduler.start()
        
        log_application_event(
            "INFO",
            "Scheduler started",
            "application_system",
            {"interval_hours": SCHEDULER_CONFIG["check_interval_hours"]}
        )
        
        logger.info("Scheduler started. Press Ctrl+C to stop.")
        
        try:
            # Keep the main thread alive
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            logger.info("Stopping scheduler...")
            scheduler.stop()
    
    def _send_daily_report(self):
        """Send daily application report"""
        stats = self.get_statistics()
        
        report = f"""
Daily Job Application Report
============================
Date: {datetime.now().strftime('%Y-%m-%d')}

Today's Applications: {stats.get('today_applications', 0)}
This Week: {stats.get('week_applications', 0)}
Total Applications: {stats.get('total_applications', 0)}

Status Breakdown:
{self._format_status_breakdown(stats.get('by_status', {}))}

By Source:
{self._format_source_breakdown(stats.get('by_source', {}))}

Response Rate: {stats.get('response_rate', 0)}%
        """
        
        logger.info("Daily Report:\n" + report)
        
        # Could also send email report here
        log_application_event("INFO", "Daily report generated", "application_system")
    
    def _format_status_breakdown(self, status_dict: Dict) -> str:
        """Format status breakdown for report"""
        if not status_dict:
            return "  No data available"
        return "\n".join([f"  {status}: {count}" for status, count in status_dict.items()])
    
    def _format_source_breakdown(self, source_dict: Dict) -> str:
        """Format source breakdown for report"""
        if not source_dict:
            return "  No data available"
        return "\n".join([f"  {source}: {count}" for source, count in source_dict.items()])


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(description="Automated Job Application System")
    parser.add_argument(
        "--run-once",
        action="store_true",
        help="Run job search once and exit"
    )
    parser.add_argument(
        "--start-scheduler",
        action="store_true",
        help="Start the hourly scheduler"
    )
    parser.add_argument(
        "--stats",
        action="store_true",
        help="Show application statistics"
    )
    parser.add_argument(
        "--recent",
        type=int,
        metavar="N",
        help="Show N recent applications"
    )
    
    args = parser.parse_args()
    
    system = JobApplicationSystem()
    
    if args.run_once:
        results = system.run_job_search()
        print(f"\nResults:")
        print(f"  Jobs Found: {results['jobs_found']}")
        print(f"  Applications Sent: {results['applications_sent']}")
        print(f"  Applications Failed: {results['applications_failed']}")
        
    elif args.start_scheduler:
        system.start_scheduler()
        
    elif args.stats:
        stats = system.get_statistics()
        print("\nApplication Statistics:")
        print(f"  Total Applications: {stats.get('total_applications', 0)}")
        print(f"  Today's Applications: {stats.get('today_applications', 0)}")
        print(f"  This Week: {stats.get('week_applications', 0)}")
        print(f"  Response Rate: {stats.get('response_rate', 0)}%")
        print("\nBy Status:")
        for status, count in stats.get('by_status', {}).items():
            print(f"  {status}: {count}")
        
    elif args.recent:
        applications = system.get_recent_applications(args.recent)
        print(f"\nRecent {len(applications)} Applications:")
        for app in applications:
            print(f"  - {app['job_title']} at {app['company_name']} ({app['status']})")
    
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
