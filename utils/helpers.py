"""
Helper utility functions
"""
import re
import hashlib
from urllib.parse import urlparse
from datetime import datetime
from typing import Optional


def sanitize_filename(filename: str) -> str:
    """Sanitize a string to be used as a filename"""
    # Remove invalid characters
    sanitized = re.sub(r'[<>:"/\\|?*]', '', filename)
    # Replace spaces with underscores
    sanitized = sanitized.replace(' ', '_')
    # Limit length
    return sanitized[:100]


def truncate_text(text: str, max_length: int = 100, suffix: str = "...") -> str:
    """Truncate text to a maximum length"""
    if len(text) <= max_length:
        return text
    return text[:max_length - len(suffix)] + suffix


def format_date(date_str: str, input_format: str = None, output_format: str = "%Y-%m-%d") -> Optional[str]:
    """Format a date string"""
    if not date_str:
        return None
    
    if input_format:
        try:
            dt = datetime.strptime(date_str, input_format)
            return dt.strftime(output_format)
        except ValueError:
            return None
    
    # Try common formats
    formats = [
        "%Y-%m-%d",
        "%d-%m-%Y",
        "%m/%d/%Y",
        "%B %d, %Y",
        "%b %d, %Y",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%dT%H:%M:%S.%fZ",
    ]
    
    for fmt in formats:
        try:
            dt = datetime.strptime(date_str, fmt)
            return dt.strftime(output_format)
        except ValueError:
            continue
    
    return None


def generate_job_id(source: str, company: str, title: str, url: str = "") -> str:
    """Generate a unique job ID"""
    # Create a hash from company + title + url
    content = f"{company.lower()}|{title.lower()}|{url.lower()}"
    hash_value = hashlib.md5(content.encode()).hexdigest()[:12]
    return f"{source}_{hash_value}"


def is_valid_url(url: str) -> bool:
    """Check if a string is a valid URL"""
    try:
        result = urlparse(url)
        return all([result.scheme, result.netloc])
    except:
        return False


def extract_domain(url: str) -> str:
    """Extract domain from URL"""
    try:
        parsed = urlparse(url)
        return parsed.netloc.replace("www.", "")
    except:
        return ""


def clean_text(text: str) -> str:
    """Clean and normalize text"""
    if not text:
        return ""
    
    # Remove extra whitespace
    text = " ".join(text.split())
    
    # Remove special characters but keep basic punctuation
    text = re.sub(r'[^\w\s.,;:!?()-]', '', text)
    
    return text.strip()


def calculate_similarity(str1: str, str2: str) -> float:
    """Calculate similarity between two strings (0-1)"""
    from difflib import SequenceMatcher
    return SequenceMatcher(None, str1.lower(), str2.lower()).ratio()


def parse_salary_range(salary_text: str) -> Optional[dict]:
    """Parse salary text into min/max values"""
    if not salary_text:
        return None
    
    # Remove common symbols and words
    cleaned = re.sub(r'[,$\s]', '', salary_text.lower())
    cleaned = re.sub(r'(per|a|year|annum|yr)', '', cleaned)
    
    # Look for ranges
    range_match = re.search(r'(\d+)k?\s*[-–to]+\s*(\d+)k?', cleaned)
    if range_match:
        min_val = int(range_match.group(1))
        max_val = int(range_match.group(2))
        
        # Handle 'k' suffix
        if 'k' in cleaned:
            min_val *= 1000
            max_val *= 1000
        
        return {"min": min_val, "max": max_val, "currency": "USD"}
    
    # Look for single value
    single_match = re.search(r'(\d+)k?', cleaned)
    if single_match:
        val = int(single_match.group(1))
        if 'k' in cleaned:
            val *= 1000
        return {"min": val, "max": val, "currency": "USD"}
    
    return None


def estimate_reading_time(text: str) -> int:
    """Estimate reading time in minutes"""
    words = len(text.split())
    # Average reading speed: 200 words per minute
    return max(1, round(words / 200))


def chunk_list(lst: list, chunk_size: int) -> list:
    """Split a list into chunks"""
    return [lst[i:i + chunk_size] for i in range(0, len(lst), chunk_size)]


def retry_with_backoff(func, max_retries: int = 3, base_delay: float = 1.0):
    """Retry a function with exponential backoff"""
    import time
    
    for attempt in range(max_retries):
        try:
            return func()
        except Exception as e:
            if attempt == max_retries - 1:
                raise
            delay = base_delay * (2 ** attempt)
            time.sleep(delay)
    
    return None
