"""
RemoteOK job search implementation
"""
import json
from typing import List, Optional
from datetime import datetime

from job_search.base import BaseJobSearcher, JobListing
from core.logger import logger


class RemoteOKSearcher(BaseJobSearcher):
    """Job searcher for RemoteOK (remoteok.com)"""
    
    def __init__(self):
        super().__init__("remoteok")
        self.api_url = "https://remoteok.com/api"
    
    def search_jobs(self, keywords: List[str] = None, location: str = "remote") -> List[JobListing]:
        """Search for remote jobs on RemoteOK"""
        jobs = []
        
        try:
            # RemoteOK API returns all jobs, we'll filter them
            response = self._make_request(self.api_url)
            if not response:
                return jobs
            
            data = response.json()
            
            # Skip the first item (it's usually legal info)
            for item in data[1:] if len(data) > 1 else data:
                try:
                    job = self._parse_job(item)
                    if job:
                        jobs.append(job)
                        
                        if len(jobs) >= self.max_jobs:
                            break
                            
                except Exception as e:
                    logger.warning(f"Error parsing RemoteOK job: {e}")
                    continue
            
            logger.info(f"RemoteOK: Found {len(jobs)} jobs")
            
        except Exception as e:
            logger.error(f"Error searching RemoteOK: {e}")
        
        return self.filter_relevant_jobs(jobs)
    
    def _parse_job(self, item: dict) -> Optional[JobListing]:
        """Parse a RemoteOK job item"""
        if not item.get("position") or not item.get("company"):
            return None
        
        # Generate unique job ID
        job_id = f"remoteok_{item.get('id', '')}_{item.get('slug', '')}"
        
        # Extract application URL/email
        apply_url = item.get("apply_url") or item.get("url")
        application_email = None
        
        # Check for email in apply URL
        if apply_url and "mailto:" in apply_url:
            application_email = apply_url.replace("mailto:", "").split("?")[0]
        
        # Parse tags/keywords
        tags = item.get("tags", [])
        if isinstance(tags, str):
            tags = [t.strip() for t in tags.split(",")]
        
        # Build description from various fields
        description_parts = []
        if item.get("description"):
            description_parts.append(item["description"])
        if tags:
            description_parts.append(f"Tags: {', '.join(tags)}")
        
        description = "\n\n".join(description_parts) if description_parts else ""
        
        # Parse salary
        salary = None
        if item.get("salary"):
            salary = item["salary"]
        
        # Parse location (RemoteOK is always remote)
        location = item.get("location", "Remote")
        
        return JobListing(
            job_id=job_id,
            title=item.get("position", ""),
            company=item.get("company", ""),
            location=location,
            description=description,
            url=item.get("url", ""),
            source="remoteok",
            posted_date=self._parse_date(item.get("date", "")) if item.get("date") else None,
            salary=salary,
            job_type="Full-time" if "full" in str(item.get("type", "")).lower() else "Contract",
            remote=True,
            application_url=apply_url if not application_email else None,
            application_email=application_email,
            requirements=tags,
            raw_data=item
        )
    
    def get_job_details(self, job_url: str) -> Optional[JobListing]:
        """Get detailed job information"""
        # RemoteOK API returns full details in the initial search
        # For individual job details, we'd need to scrape the page
        logger.warning("RemoteOK get_job_details not fully implemented")
        return None
