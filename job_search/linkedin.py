"""
LinkedIn job search implementation
Uses web scraping since LinkedIn API is restricted
"""
import re
import json
import urllib.parse
from typing import List, Optional
from datetime import datetime, timedelta
from bs4 import BeautifulSoup

from job_search.base import BaseJobSearcher, JobListing
from core.logger import logger


class LinkedInSearcher(BaseJobSearcher):
    """Job searcher for LinkedIn (linkedin.com/jobs)"""
    
    def __init__(self):
        super().__init__("linkedin")
        self.base_url = "https://www.linkedin.com/jobs/search"
    
    def search_jobs(
        self, 
        keywords: List[str] = None, 
        location: str = "remote"
    ) -> List[JobListing]:
        """Search for jobs on LinkedIn"""
        jobs = []
        
        # Use primary keywords from user profile
        search_keywords = keywords or ["backend developer", "nodejs developer", "software engineer"]
        
        for keyword in search_keywords[:3]:  # Limit to top 3 keywords
            try:
                page_jobs = self._search_single_keyword(keyword, location)
                jobs.extend(page_jobs)
                
                if len(jobs) >= self.max_jobs:
                    break
                    
            except Exception as e:
                logger.error(f"Error searching LinkedIn for '{keyword}': {e}")
                continue
        
        # Remove duplicates based on job_id
        seen_ids = set()
        unique_jobs = []
        for job in jobs:
            if job.job_id not in seen_ids:
                seen_ids.add(job.job_id)
                unique_jobs.append(job)
        
        logger.info(f"LinkedIn: Found {len(unique_jobs)} unique jobs")
        return self.filter_relevant_jobs(unique_jobs)
    
    def _search_single_keyword(self, keyword: str, location: str) -> List[JobListing]:
        """Search LinkedIn with a single keyword"""
        jobs = []
        
        # Build search URL
        params = {
            "keywords": keyword,
            "location": location,
            "f_WT": "2",  # Remote filter
            "f_E": "2,3",  # Mid-Senior level
            "sortBy": "DD",  # Sort by date
        }
        
        url = f"{self.base_url}?{urllib.parse.urlencode(params)}"
        
        response = self._make_request(url)
        if not response:
            return jobs
        
        soup = BeautifulSoup(response.content, "html.parser")
        
        # LinkedIn job cards
        job_cards = soup.find_all("div", class_="base-card")
        
        for card in job_cards[:10]:  # Limit per keyword
            try:
                job = self._parse_job_card(card)
                if job:
                    jobs.append(job)
            except Exception as e:
                logger.warning(f"Error parsing LinkedIn job card: {e}")
                continue
        
        return jobs
    
    def _parse_job_card(self, card) -> Optional[JobListing]:
        """Parse a LinkedIn job card"""
        # Job title
        title_elem = card.find("h3", class_="base-search-card__title")
        if not title_elem:
            return None
        
        title = title_elem.text.strip()
        
        # Company name
        company_elem = card.find("h4", class_="base-search-card__subtitle")
        company = company_elem.text.strip() if company_elem else "Unknown"
        
        # Job URL
        link_elem = card.find("a", class_="base-card__full-link")
        job_url = link_elem.get("href", "") if link_elem else ""
        
        # Extract job ID from URL
        job_id = self._extract_job_id(job_url)
        if not job_id:
            job_id = f"linkedin_{hash(job_url)}"
        
        # Location
        location_elem = card.find("span", class_="job-search-card__location")
        location = location_elem.text.strip() if location_elem else "Remote"
        
        # Posted date
        time_elem = card.find("time")
        posted_date = None
        if time_elem and time_elem.get("datetime"):
            posted_date = time_elem.get("datetime")
        
        # Check if remote
        is_remote = "remote" in location.lower() or "remote" in title.lower()
        
        return JobListing(
            job_id=job_id,
            title=title,
            company=company,
            location=location,
            description="",  # Will be filled by get_job_details
            url=job_url,
            source="linkedin",
            posted_date=posted_date,
            remote=is_remote,
            application_url=job_url
        )
    
    def _extract_job_id(self, url: str) -> Optional[str]:
        """Extract job ID from LinkedIn URL"""
        patterns = [
            r'/jobs/view/(\d+)',
            r'currentJobId=(\d+)',
            r'jobs/view/[^/]+-(\d+)',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                return f"linkedin_{match.group(1)}"
        
        return None
    
    def get_job_details(self, job_url: str) -> Optional[JobListing]:
        """Get detailed job information from LinkedIn"""
        try:
            response = self._make_request(job_url)
            if not response:
                return None
            
            soup = BeautifulSoup(response.content, "html.parser")
            
            # Try to find JSON-LD data
            script_elem = soup.find("script", type="application/ld+json")
            if script_elem:
                try:
                    data = json.loads(script_elem.string)
                    return self._parse_jsonld_job(data, job_url)
                except json.JSONDecodeError:
                    pass
            
            # Fallback to HTML parsing
            return self._parse_html_job(soup, job_url)
            
        except Exception as e:
            logger.error(f"Error getting LinkedIn job details: {e}")
            return None
    
    def _parse_jsonld_job(self, data: dict, job_url: str) -> Optional[JobListing]:
        """Parse job from JSON-LD data"""
        if not isinstance(data, dict):
            return None
        
        # Handle @graph format
        if "@graph" in data:
            for item in data["@graph"]:
                if item.get("@type") == "JobPosting":
                    data = item
                    break
        
        if data.get("@type") != "JobPosting":
            return None
        
        job_id = self._extract_job_id(job_url) or f"linkedin_{hash(job_url)}"
        
        # Extract company info
        company = "Unknown"
        hiring_org = data.get("hiringOrganization", {})
        if isinstance(hiring_org, dict):
            company = hiring_org.get("name", "Unknown")
        
        # Extract location
        location = "Remote"
        job_location = data.get("jobLocation", {})
        if isinstance(job_location, dict):
            address = job_location.get("address", {})
            if isinstance(address, dict):
                location = address.get("addressLocality", "Remote")
        
        # Check for remote
        is_remote = data.get("jobLocationType") == "TELECOMMUTE" or "remote" in location.lower()
        
        # Extract application info
        application_email = None
        application_url = job_url
        
        apply_url = data.get("url", "")
        if apply_url and "mailto:" in apply_url:
            application_email = apply_url.replace("mailto:", "").split("?")[0]
        
        return JobListing(
            job_id=job_id,
            title=data.get("title", ""),
            company=company,
            location=location,
            description=data.get("description", ""),
            url=job_url,
            source="linkedin",
            posted_date=data.get("datePosted"),
            salary=data.get("estimatedSalary", {}).get("value", {}).get("value", ""),
            job_type=data.get("employmentType", ""),
            remote=is_remote,
            application_url=application_url if not application_email else None,
            application_email=application_email,
            requirements=data.get("skills", []),
            raw_data=data
        )
    
    def _parse_html_job(self, soup: BeautifulSoup, job_url: str) -> Optional[JobListing]:
        """Parse job from HTML when JSON-LD is not available"""
        job_id = self._extract_job_id(job_url) or f"linkedin_{hash(job_url)}"
        
        # Title
        title_elem = soup.find("h1", class_="top-card-layout__title")
        title = title_elem.text.strip() if title_elem else ""
        
        # Company
        company_elem = soup.find("a", class_="topcard__org-name-link")
        if not company_elem:
            company_elem = soup.find("span", class_="topcard__flavor")
        company = company_elem.text.strip() if company_elem else "Unknown"
        
        # Location
        location_elem = soup.find("span", class_="topcard__flavor--bullet")
        location = location_elem.text.strip() if location_elem else "Remote"
        
        # Description
        desc_elem = soup.find("div", class_="description__text")
        description = desc_elem.get_text(separator="\n", strip=True) if desc_elem else ""
        
        # Criteria (employment type, seniority, etc.)
        criteria = soup.find_all("li", class_="description__job-criteria-item")
        job_type = ""
        for criterion in criteria:
            label = criterion.find("h3", class_="description__job-criteria-subheader")
            value = criterion.find("span", class_="description__job-criteria-text")
            if label and value:
                if "employment" in label.text.lower():
                    job_type = value.text.strip()
        
        is_remote = "remote" in location.lower()
        
        return JobListing(
            job_id=job_id,
            title=title,
            company=company,
            location=location,
            description=description,
            url=job_url,
            source="linkedin",
            job_type=job_type,
            remote=is_remote,
            application_url=job_url
        )
