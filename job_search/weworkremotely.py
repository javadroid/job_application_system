"""
WeWorkRemotely job search implementation
"""
import xml.etree.ElementTree as ET
from typing import List, Optional
from datetime import datetime

from job_search.base import BaseJobSearcher, JobListing
from core.logger import logger


class WeWorkRemotelySearcher(BaseJobSearcher):
    """Job searcher for WeWorkRemotely (weworkremotely.com)"""
    
    def __init__(self):
        super().__init__("weworkremotely")
        self.rss_url = "https://weworkremotely.com/remote-jobs.rss"
        self.categories = ["programming", "devops", "backend-programming"]
    
    def search_jobs(self, keywords: List[str] = None, location: str = "remote") -> List[JobListing]:
        """Search for remote jobs on WeWorkRemotely via RSS feed"""
        jobs = []
        
        try:
            response = self._make_request(self.rss_url)
            if not response:
                return jobs
            
            # Parse RSS feed
            root = ET.fromstring(response.content)
            
            # RSS 2.0 format
            channel = root.find("channel")
            if channel is None:
                logger.error("Invalid RSS feed format")
                return jobs
            
            items = channel.findall("item")
            
            for item in items:
                try:
                    job = self._parse_rss_item(item)
                    if job:
                        jobs.append(job)
                        
                        if len(jobs) >= self.max_jobs:
                            break
                            
                except Exception as e:
                    logger.warning(f"Error parsing WeWorkRemotely job: {e}")
                    continue
            
            logger.info(f"WeWorkRemotely: Found {len(jobs)} jobs")
            
        except Exception as e:
            logger.error(f"Error searching WeWorkRemotely: {e}")
        
        return self.filter_relevant_jobs(jobs)
    
    def _parse_rss_item(self, item: ET.Element) -> Optional[JobListing]:
        """Parse an RSS item into a JobListing"""
        title_elem = item.find("title")
        if title_elem is None or not title_elem.text:
            return None
        
        # Parse title (format: "Company: Job Title")
        title_text = title_elem.text.strip()
        company, title = self._parse_title(title_text)
        
        link_elem = item.find("link")
        url = link_elem.text if link_elem is not None else ""
        
        description_elem = item.find("description")
        description = description_elem.text if description_elem is not None else ""
        
        pub_date_elem = item.find("pubDate")
        posted_date = None
        if pub_date_elem is not None and pub_date_elem.text:
            posted_date = self._parse_rss_date(pub_date_elem.text)
        
        # Generate unique job ID
        job_id = f"weworkremotely_{url.split('/')[-1] if url else ''}"
        
        # Extract category from URL or description
        category = self._extract_category(url, description)
        
        # Try to find application email in description
        application_email = self._extract_email_from_text(description)
        
        return JobListing(
            job_id=job_id,
            title=title,
            company=company,
            location="Remote",
            description=self._clean_html(description),
            url=url,
            source="weworkremotely",
            posted_date=posted_date,
            job_type="Full-time",
            remote=True,
            application_url=url if not application_email else None,
            application_email=application_email,
            raw_data={"category": category}
        )
    
    def _parse_title(self, title_text: str) -> tuple:
        """Parse title into company and job title"""
        if ": " in title_text:
            parts = title_text.split(": ", 1)
            return parts[0].strip(), parts[1].strip()
        return "Unknown", title_text
    
    def _parse_rss_date(self, date_str: str) -> Optional[str]:
        """Parse RSS date format"""
        try:
            # Common RSS date format: Mon, 01 Jan 2024 12:00:00 +0000
            from email.utils import parsedate_to_datetime
            dt = parsedate_to_datetime(date_str)
            return dt.isoformat()
        except Exception:
            return None
    
    def _extract_category(self, url: str, description: str) -> str:
        """Extract job category from URL or description"""
        if "/remote-jobs/" in url:
            parts = url.split("/remote-jobs/")
            if len(parts) > 1:
                category = parts[1].split("/")[0]
                return category
        return "programming"
    
    def _clean_html(self, html_text: str) -> str:
        """Remove HTML tags from text"""
        from html import unescape
        import re
        
        if not html_text:
            return ""
        
        # Remove HTML tags
        clean = re.sub(r'<[^>]+>', ' ', html_text)
        # Unescape HTML entities
        clean = unescape(clean)
        # Clean up whitespace
        clean = " ".join(clean.split())
        
        return clean
    
    def get_job_details(self, job_url: str) -> Optional[JobListing]:
        """Get detailed job information by scraping the job page"""
        try:
            response = self._make_request(job_url)
            if not response:
                return None
            
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(response.content, "html.parser")
            
            # Extract job details from the page
            # WeWorkRemotely structure may vary
            title_elem = soup.find("h1")
            title = title_elem.text.strip() if title_elem else ""
            
            company_elem = soup.find("h2") or soup.find("a", class_="company")
            company = company_elem.text.strip() if company_elem else ""
            
            description_elem = soup.find("div", class_="listing-container") or soup.find("div", class_="job-description")
            description = description_elem.get_text(separator="\n", strip=True) if description_elem else ""
            
            # Look for apply button/link
            apply_elem = soup.find("a", class_="apply") or soup.find("a", text=lambda t: t and "apply" in t.lower())
            application_url = apply_elem.get("href") if apply_elem else job_url
            
            # Generate job ID
            job_id = f"weworkremotely_{job_url.split('/')[-1]}"
            
            return JobListing(
                job_id=job_id,
                title=title,
                company=company,
                location="Remote",
                description=description,
                url=job_url,
                source="weworkremotely",
                remote=True,
                application_url=application_url
            )
            
        except Exception as e:
            logger.error(f"Error getting job details from WeWorkRemotely: {e}")
            return None
