"""
Indeed job search implementation
"""
import re
import json
import urllib.parse
from typing import List, Optional
from datetime import datetime
from bs4 import BeautifulSoup

from job_search.base import BaseJobSearcher, JobListing
from core.logger import logger


class IndeedSearcher(BaseJobSearcher):
    """Job searcher for Indeed (indeed.com)"""
    
    def __init__(self):
        super().__init__("indeed")
        self.base_url = "https://www.indeed.com/jobs"
        self.country_sites = {
            "us": "https://www.indeed.com",
            "uk": "https://www.indeed.co.uk",
            "ca": "https://ca.indeed.com",
            "au": "https://au.indeed.com",
        }
    
    def search_jobs(
        self, 
        keywords: List[str] = None, 
        location: str = "remote"
    ) -> List[JobListing]:
        """Search for jobs on Indeed"""
        jobs = []
        
        search_keywords = keywords or ["backend developer", "nodejs developer", "software engineer"]
        
        for keyword in search_keywords[:3]:
            try:
                page_jobs = self._search_single_keyword(keyword, location)
                jobs.extend(page_jobs)
                
                if len(jobs) >= self.max_jobs:
                    break
                    
            except Exception as e:
                logger.error(f"Error searching Indeed for '{keyword}': {e}")
                continue
        
        # Remove duplicates
        seen_ids = set()
        unique_jobs = []
        for job in jobs:
            if job.job_id not in seen_ids:
                seen_ids.add(job.job_id)
                unique_jobs.append(job)
        
        logger.info(f"Indeed: Found {len(unique_jobs)} unique jobs")
        return self.filter_relevant_jobs(unique_jobs)
    
    def _search_single_keyword(self, keyword: str, location: str) -> List[JobListing]:
        """Search Indeed with a single keyword"""
        jobs = []
        
        # Build search URL
        params = {
            "q": keyword,
            "l": location,
            "remote": "1",
            "explvl": "mid_level,senior_level",
            "sort": "date",
            "fromage": "7",  # Last 7 days
        }
        
        url = f"{self.base_url}?{urllib.parse.urlencode(params)}"
        
        response = self._make_request(url)
        if not response:
            return jobs
        
        soup = BeautifulSoup(response.content, "html.parser")
        
        # Indeed job cards - class names may vary
        job_cards = soup.find_all("div", class_=re.compile("job_seen_beacon|slider_container"))
        
        if not job_cards:
            # Try alternative selectors
            job_cards = soup.find_all("div", {"data-testid": "jobTitle"})
            job_cards = [card.parent for card in job_cards if card.parent]
        
        for card in job_cards[:10]:
            try:
                job = self._parse_job_card(card)
                if job:
                    jobs.append(job)
            except Exception as e:
                logger.warning(f"Error parsing Indeed job card: {e}")
                continue
        
        return jobs
    
    def _parse_job_card(self, card) -> Optional[JobListing]:
        """Parse an Indeed job card"""
        # Job title - try multiple selectors
        title_elem = (
            card.find("h2", class_="jobTitle") or
            card.find("a", class_=re.compile("jcs-JobTitle")) or
            card.find("span", {"title": True})
        )
        
        if not title_elem:
            return None
        
        title = title_elem.get_text(strip=True)
        
        # Company name
        company_elem = (
            card.find("span", {"data-testid": "company-name"}) or
            card.find("span", class_="companyName") or
            card.find("a", {"data-testid": "company-name"})
        )
        company = company_elem.get_text(strip=True) if company_elem else "Unknown"
        
        # Job URL
        link_elem = card.find("a", href=True)
        job_url = ""
        if link_elem:
            href = link_elem.get("href", "")
            if href.startswith("/"):
                job_url = f"https://www.indeed.com{href}"
            elif href.startswith("http"):
                job_url = href
        
        # Extract job ID
        job_id = self._extract_job_id(job_url) or f"indeed_{hash(job_url)}"
        
        # Location
        location_elem = (
            card.find("div", {"data-testid": "text-location"}) or
            card.find("div", class_="companyLocation")
        )
        location = location_elem.get_text(strip=True) if location_elem else "Remote"
        
        # Posted date
        date_elem = (
            card.find("span", {"data-testid": "myJobsStateDate"}) or
            card.find("span", class_="date")
        )
        posted_date = None
        if date_elem:
            posted_text = date_elem.get_text(strip=True)
            posted_date = self._parse_relative_date(posted_text)
        
        # Salary
        salary_elem = card.find("div", {"data-testid": "jobSalary"})
        salary = salary_elem.get_text(strip=True) if salary_elem else None
        
        # Job type
        job_type_elem = card.find("div", {"data-testid": "job-type"})
        job_type = job_type_elem.get_text(strip=True) if job_type_elem else None
        
        is_remote = "remote" in location.lower() or "remote" in title.lower()
        
        return JobListing(
            job_id=job_id,
            title=title,
            company=company,
            location=location,
            description="",  # Will be filled by get_job_details
            url=job_url,
            source="indeed",
            posted_date=posted_date,
            salary=salary,
            job_type=job_type,
            remote=is_remote,
            application_url=job_url
        )
    
    def _extract_job_id(self, url: str) -> Optional[str]:
        """Extract job ID from Indeed URL"""
        patterns = [
            r'jk=([a-zA-Z0-9]+)',
            r'/viewjob\?jk=([a-zA-Z0-9]+)',
            r'/rc/clk\?jk=([a-zA-Z0-9]+)',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                return f"indeed_{match.group(1)}"
        
        return None
    
    def _parse_relative_date(self, date_text: str) -> Optional[str]:
        """Parse relative date like '2 days ago'"""
        try:
            date_text = date_text.lower()
            
            if "today" in date_text or "just posted" in date_text:
                return datetime.now().isoformat()
            
            if "yesterday" in date_text:
                return (datetime.now() - timedelta(days=1)).isoformat()
            
            # Extract number
            match = re.search(r'(\d+)\s+(day|hour|minute|week)', date_text)
            if match:
                num = int(match.group(1))
                unit = match.group(2)
                
                if unit == "day":
                    delta = timedelta(days=num)
                elif unit == "hour":
                    delta = timedelta(hours=num)
                elif unit == "minute":
                    delta = timedelta(minutes=num)
                elif unit == "week":
                    delta = timedelta(weeks=num)
                else:
                    return None
                
                return (datetime.now() - delta).isoformat()
            
            return None
            
        except Exception:
            return None
    
    def get_job_details(self, job_url: str) -> Optional[JobListing]:
        """Get detailed job information from Indeed"""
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
                    if isinstance(data, dict) and data.get("@type") == "JobPosting":
                        return self._parse_jsonld_job(data, job_url)
                except json.JSONDecodeError:
                    pass
            
            # Fallback to HTML parsing
            return self._parse_html_job(soup, job_url)
            
        except Exception as e:
            logger.error(f"Error getting Indeed job details: {e}")
            return None
    
    def _parse_jsonld_job(self, data: dict, job_url: str) -> Optional[JobListing]:
        """Parse job from JSON-LD data"""
        job_id = self._extract_job_id(job_url) or f"indeed_{hash(job_url)}"
        
        company = data.get("hiringOrganization", {}).get("name", "Unknown")
        
        job_location = data.get("jobLocation", {}).get("address", {})
        location = job_location.get("addressLocality", "Remote")
        if job_location.get("addressRegion"):
            location += f", {job_location['addressRegion']}"
        
        is_remote = data.get("jobLocationType") == "TELECOMMUTE"
        
        # Extract salary
        salary = None
        base_salary = data.get("baseSalary", {})
        if base_salary:
            value = base_salary.get("value", {})
            if value:
                min_val = value.get("minValue", "")
                max_val = value.get("maxValue", "")
                unit = value.get("unitText", "")
                if min_val and max_val:
                    salary = f"${min_val} - ${max_val} {unit}"
        
        return JobListing(
            job_id=job_id,
            title=data.get("title", ""),
            company=company,
            location=location,
            description=data.get("description", ""),
            url=job_url,
            source="indeed",
            posted_date=data.get("datePosted"),
            salary=salary,
            job_type=data.get("employmentType", ""),
            remote=is_remote,
            application_url=job_url,
            raw_data=data
        )
    
    def _parse_html_job(self, soup: BeautifulSoup, job_url: str) -> Optional[JobListing]:
        """Parse job from HTML"""
        job_id = self._extract_job_id(job_url) or f"indeed_{hash(job_url)}"
        
        # Title
        title_elem = soup.find("h1", class_=re.compile("jobsearch-JobInfoHeader-title"))
        title = title_elem.get_text(strip=True) if title_elem else ""
        
        # Company
        company_elem = soup.find("div", {"data-testid": "job-search-company-name"})
        if not company_elem:
            company_elem = soup.find("a", class_=re.compile("company"))
        company = company_elem.get_text(strip=True) if company_elem else "Unknown"
        
        # Location
        location_elem = soup.find("div", {"data-testid": "job-search-location"})
        location = location_elem.get_text(strip=True) if location_elem else "Remote"
        
        # Description
        desc_elem = soup.find("div", {"id": "jobDescriptionText"})
        description = desc_elem.get_text(separator="\n", strip=True) if desc_elem else ""
        
        is_remote = "remote" in location.lower()
        
        return JobListing(
            job_id=job_id,
            title=title,
            company=company,
            location=location,
            description=description,
            url=job_url,
            source="indeed",
            remote=is_remote,
            application_url=job_url
        )
