"""
Base class for job search implementations
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Any
from datetime import datetime
import re
import time
import requests
from bs4 import BeautifulSoup

from config.user_profile import USER_PROFILE
from config.settings import JOB_SEARCH_CONFIG
from core.logger import logger


@dataclass
class JobListing:
    """Data class representing a job listing"""
    job_id: str
    title: str
    company: str
    location: str
    description: str
    url: str
    source: str
    posted_date: Optional[str] = None
    salary: Optional[str] = None
    job_type: Optional[str] = None  # full-time, contract, etc.
    remote: bool = False
    application_url: Optional[str] = None
    application_email: Optional[str] = None
    requirements: List[str] = field(default_factory=list)
    raw_data: Dict = field(default_factory=dict)
    
    def to_dict(self) -> Dict:
        return {
            "job_id": self.job_id,
            "title": self.title,
            "company": self.company,
            "location": self.location,
            "description": self.description[:500] + "..." if len(self.description) > 500 else self.description,
            "url": self.url,
            "source": self.source,
            "posted_date": self.posted_date,
            "salary": self.salary,
            "job_type": self.job_type,
            "remote": self.remote,
            "application_url": self.application_url,
            "application_email": self.application_email,
        }


class BaseJobSearcher(ABC):
    """Base class for job search implementations"""
    
    def __init__(self, source_name: str):
        self.source_name = source_name
        self.user_profile = USER_PROFILE
        self.keywords = USER_PROFILE["search_keywords"]
        self.excluded_keywords = USER_PROFILE["excluded_keywords"]
        self.request_delay = JOB_SEARCH_CONFIG["request_delay"]
        self.timeout = JOB_SEARCH_CONFIG["request_timeout"]
        self.retry_attempts = JOB_SEARCH_CONFIG["retry_attempts"]
        self.max_jobs = JOB_SEARCH_CONFIG["max_jobs_per_source"]
        
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.5",
            "Accept-Encoding": "gzip, deflate, br",
            "DNT": "1",
            "Connection": "keep-alive",
        })
    
    @abstractmethod
    def search_jobs(self, keywords: List[str] = None, location: str = "remote") -> List[JobListing]:
        """Search for jobs and return a list of JobListing objects"""
        pass
    
    @abstractmethod
    def get_job_details(self, job_url: str) -> Optional[JobListing]:
        """Get detailed information about a specific job"""
        pass
    
    def filter_relevant_jobs(self, jobs: List[JobListing]) -> List[JobListing]:
        """Filter jobs based on relevance to user's profile"""
        relevant_jobs = []
        
        for job in jobs:
            if self._is_job_relevant(job):
                relevant_jobs.append(job)
        
        logger.info(f"Filtered {len(jobs)} jobs to {len(relevant_jobs)} relevant jobs")
        return relevant_jobs
    
    def _is_job_relevant(self, job: JobListing) -> bool:
        """Check if a job is relevant to the user's profile"""
        # Check excluded keywords
        job_text = f"{job.title} {job.description}".lower()
        
        for excluded in self.excluded_keywords:
            if excluded.lower() in job_text:
                logger.debug(f"Job excluded due to keyword '{excluded}': {job.title}")
                return False
        
        # Check if job matches desired roles
        title_lower = job.title.lower()
        role_matches = any(
            role.lower() in title_lower 
            for role in self.user_profile["job_preferences"]["roles"]
        )
        
        # Check if job matches skills
        skill_matches = 0
        all_skills = (
            self.user_profile["skills"]["backend"] +
            self.user_profile["skills"]["frontend"] +
            self.user_profile["skills"]["dev_tools"]
        )
        
        for skill in all_skills:
            if skill.lower() in job_text:
                skill_matches += 1
        
        # Job is relevant if it matches a desired role OR has multiple skill matches
        is_relevant = role_matches or skill_matches >= 2
        
        if not is_relevant:
            logger.debug(f"Job not relevant: {job.title} at {job.company}")
        
        return is_relevant
    
    def _make_request(self, url: str, method: str = "GET", **kwargs) -> Optional[requests.Response]:
        """Make HTTP request with retry logic and rate limiting"""
        for attempt in range(self.retry_attempts):
            try:
                # Rate limiting
                time.sleep(self.request_delay)
                
                response = self.session.request(
                    method=method,
                    url=url,
                    timeout=self.timeout,
                    **kwargs
                )
                response.raise_for_status()
                return response
                
            except requests.RequestException as e:
                logger.warning(f"Request failed (attempt {attempt + 1}/{self.retry_attempts}): {e}")
                if attempt < self.retry_attempts - 1:
                    time.sleep(self.request_delay * (attempt + 1))
                else:
                    logger.error(f"Request failed after {self.retry_attempts} attempts: {url}")
                    return None
        
        return None
    
    def _extract_email_from_text(self, text: str) -> Optional[str]:
        """Extract email address from text"""
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        match = re.search(email_pattern, text)
        return match.group(0) if match else None
    
    def _parse_date(self, date_str: str) -> Optional[str]:
        """Parse various date formats to ISO format"""
        date_formats = [
            "%Y-%m-%d",
            "%d-%m-%Y",
            "%m/%d/%Y",
            "%B %d, %Y",
            "%b %d, %Y",
            "%Y-%m-%dT%H:%M:%S",
            "%Y-%m-%dT%H:%M:%S.%fZ",
        ]
        
        for fmt in date_formats:
            try:
                parsed = datetime.strptime(date_str.strip(), fmt)
                return parsed.isoformat()
            except ValueError:
                continue
        
        return None
    
    def _clean_text(self, text: str) -> str:
        """Clean and normalize text"""
        if not text:
            return ""
        
        # Remove extra whitespace
        text = " ".join(text.split())
        
        # Remove special characters but keep basic punctuation
        text = re.sub(r'[^\w\s.,;:!?()-]', '', text)
        
        return text.strip()


class JobSearchManager:
    """Manager class to coordinate multiple job searchers"""
    
    def __init__(self):
        self.searchers: Dict[str, BaseJobSearcher] = {}
    
    def register_searcher(self, searcher: BaseJobSearcher):
        """Register a job searcher"""
        self.searchers[searcher.source_name] = searcher
        logger.info(f"Registered job searcher: {searcher.source_name}")
    
    def search_all_sources(self, keywords: List[str] = None) -> Dict[str, List[JobListing]]:
        """Search all registered sources"""
        results = {}
        
        for name, searcher in self.searchers.items():
            try:
                logger.info(f"Searching {name}...")
                jobs = searcher.search_jobs(keywords)
                results[name] = jobs
                logger.info(f"Found {len(jobs)} jobs from {name}")
            except Exception as e:
                logger.error(f"Error searching {name}: {e}")
                results[name] = []
        
        return results
    
    def get_all_jobs(self, keywords: List[str] = None) -> List[JobListing]:
        """Get all jobs from all sources as a flat list"""
        all_jobs = []
        results = self.search_all_sources(keywords)
        
        for source_jobs in results.values():
            all_jobs.extend(source_jobs)
        
        return all_jobs
