"""
Online form automation module for filling job application forms
Uses Selenium for browser automation
"""
import time
import re
from pathlib import Path
from typing import Dict, Optional, List, Tuple
from dataclasses import dataclass
from urllib.parse import urlparse

try:
    from selenium import webdriver
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.webdriver.common.keys import Keys
    from selenium.webdriver.chrome.options import Options
    from selenium.webdriver.chrome.service import Service
    from selenium.common.exceptions import (
        TimeoutException, 
        NoSuchElementException,
        ElementNotInteractableException
    )
    SELENIUM_AVAILABLE = True
except ImportError:
    SELENIUM_AVAILABLE = False
    # Define dummy classes for type hints
    class By:
        ID = "id"
        CSS_SELECTOR = "css selector"
        XPATH = "xpath"
        TAG_NAME = "tag name"
        CLASS_NAME = "class name"
        LINK_TEXT = "link text"
        PARTIAL_LINK_TEXT = "partial link text"
        NAME = "name"

from config.user_profile import USER_PROFILE
from config.settings import BROWSER_CONFIG
from core.logger import logger, log_application_event


@dataclass
class FormField:
    """Represents a form field"""
    name: str
    field_type: str  # text, email, file, textarea, select, checkbox, radio, submit
    label: str = ""
    required: bool = False
    placeholder: str = ""
    options: List[str] = None
    selector: str = ""
    element = None


class BrowserAutomation:
    """Browser automation using Selenium"""
    
    def __init__(self):
        if not SELENIUM_AVAILABLE:
            raise ImportError("Selenium is not installed. Install with: pip install selenium")
        
        self.driver = None
        self.wait = None
        self.headless = BROWSER_CONFIG["headless"]
        self.timeout = BROWSER_CONFIG["implicit_wait"]
    
    def start(self):
        """Start the browser"""
        options = Options()
        
        if self.headless:
            options.add_argument("--headless")
        
        options.add_argument(f"--window-size={BROWSER_CONFIG['window_size'][0]},{BROWSER_CONFIG['window_size'][1]}")
        options.add_argument(f"--user-agent={BROWSER_CONFIG['user_agent']}")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-gpu")
        options.add_argument("--disable-extensions")
        
        # Additional options for stability
        options.add_experimental_option("excludeSwitches", ["enable-logging"])
        options.add_experimental_option("useAutomationExtension", False)
        
        try:
            self.driver = webdriver.Chrome(options=options)
            self.driver.implicitly_wait(self.timeout)
            self.wait = WebDriverWait(self.driver, self.timeout)
            logger.info("Browser started successfully")
        except Exception as e:
            logger.error(f"Failed to start browser: {e}")
            raise
    
    def stop(self):
        """Stop the browser"""
        if self.driver:
            self.driver.quit()
            self.driver = None
            logger.info("Browser stopped")
    
    def navigate(self, url: str):
        """Navigate to a URL"""
        self.driver.get(url)
        logger.debug(f"Navigated to: {url}")
    
    def find_element(self, by: By, value: str, timeout: int = None):
        """Find an element with wait"""
        wait_time = timeout or self.timeout
        try:
            return WebDriverWait(self.driver, wait_time).until(
                EC.presence_of_element_located((by, value))
            )
        except TimeoutException:
            return None
    
    def find_elements(self, by: By, value: str):
        """Find multiple elements"""
        return self.driver.find_elements(by, value)
    
    def click_element(self, element):
        """Click an element"""
        try:
            # Scroll to element
            self.driver.execute_script("arguments[0].scrollIntoView(true);", element)
            time.sleep(0.5)
            element.click()
            return True
        except Exception as e:
            logger.warning(f"Failed to click element: {e}")
            return False
    
    def fill_field(self, element, value: str):
        """Fill a text field"""
        try:
            element.clear()
            element.send_keys(value)
            return True
        except Exception as e:
            logger.warning(f"Failed to fill field: {e}")
            return False
    
    def select_option(self, element, option_text: str):
        """Select an option from a dropdown"""
        try:
            from selenium.webdriver.support.ui import Select
            select = Select(element)
            select.select_by_visible_text(option_text)
            return True
        except Exception as e:
            logger.warning(f"Failed to select option: {e}")
            return False
    
    def upload_file(self, element, file_path: str):
        """Upload a file"""
        try:
            if Path(file_path).exists():
                element.send_keys(str(Path(file_path).resolve()))
                return True
            else:
                logger.warning(f"File not found: {file_path}")
                return False
        except Exception as e:
            logger.warning(f"Failed to upload file: {e}")
            return False
    
    def get_page_source(self) -> str:
        """Get current page source"""
        return self.driver.page_source
    
    def take_screenshot(self, filepath: str):
        """Take a screenshot"""
        self.driver.save_screenshot(filepath)


class FormAnalyzer:
    """Analyzes job application forms"""
    
    COMMON_FIELD_PATTERNS = {
        "name": [r"full\s*name", r"your\s*name", r"applicant\s*name"],
        "first_name": [r"first\s*name", r"firstname"],
        "last_name": [r"last\s*name", r"lastname", r"surname"],
        "email": [r"e[-\s]?mail", r"email\s*address"],
        "phone": [r"phone", r"telephone", r"mobile", r"contact\s*number"],
        "linkedin": [r"linkedin", r"linked\s*in"],
        "portfolio": [r"portfolio", r"website", r"github", r"personal\s*site"],
        "resume": [r"resume", r"cv", r"curriculum", r"upload"],
        "cover_letter": [r"cover\s*letter", r"message", r"why\s*you", r"additional\s*info"],
        "salary": [r"salary", r"compensation", r"expected\s*pay"],
        "experience": [r"experience", r"years"],
        "location": [r"location", r"city", r"country", r"address"],
    }
    
    def __init__(self, browser: BrowserAutomation):
        self.browser = browser
    
    def analyze_form(self) -> List[FormField]:
        """Analyze the current page and identify form fields"""
        fields = []
        
        # Find all input elements
        input_selectors = [
            "input[type='text']",
            "input[type='email']",
            "input[type='tel']",
            "input[type='url']",
            "input[type='file']",
            "input[type='number']",
            "textarea",
            "select",
        ]
        
        for selector in input_selectors:
            elements = self.browser.find_elements(By.CSS_SELECTOR, selector)
            
            for element in elements:
                field = self._parse_field(element)
                if field:
                    fields.append(field)
        
        return fields
    
    def _parse_field(self, element) -> Optional[FormField]:
        """Parse a single form field"""
        try:
            # Get field attributes
            name = element.get_attribute("name") or ""
            field_id = element.get_attribute("id") or ""
            placeholder = element.get_attribute("placeholder") or ""
            field_type = element.get_attribute("type") or "text"
            required = element.get_attribute("required") is not None
            
            # Get label
            label = self._find_label(field_id, name, placeholder)
            
            # Determine field type
            tag_name = element.tag_name.lower()
            if tag_name == "textarea":
                field_type = "textarea"
            elif tag_name == "select":
                field_type = "select"
            elif field_type == "file":
                field_type = "file"
            elif field_type == "email":
                field_type = "email"
            elif field_type == "tel":
                field_type = "tel"
            elif field_type == "url":
                field_type = "url"
            elif field_type == "checkbox":
                field_type = "checkbox"
            elif field_type == "radio":
                field_type = "radio"
            
            # Get options for select
            options = []
            if field_type == "select":
                option_elements = element.find_elements(By.TAG_NAME, "option")
                options = [opt.text for opt in option_elements if opt.text]
            
            return FormField(
                name=name or field_id,
                field_type=field_type,
                label=label,
                required=required,
                placeholder=placeholder,
                options=options,
                selector=f"#{field_id}" if field_id else f"[name='{name}']",
                element=element
            )
            
        except Exception as e:
            logger.warning(f"Error parsing field: {e}")
            return None
    
    def _find_label(self, field_id: str, name: str, placeholder: str) -> str:
        """Find the label for a field"""
        label_text = ""
        
        # Try to find by 'for' attribute
        if field_id:
            try:
                label_elem = self.browser.find_element(
                    By.CSS_SELECTOR, f"label[for='{field_id}']"
                )
                if label_elem:
                    label_text = label_elem.text
            except:
                pass
        
        # Try to find by parent label
        if not label_text:
            try:
                label_elem = self.browser.find_element(
                    By.XPATH, f"//label[.//*[@id='{field_id}']]"
                )
                if label_elem:
                    label_text = label_elem.text
            except:
                pass
        
        # Use placeholder as fallback
        if not label_text and placeholder:
            label_text = placeholder
        
        # Use name as last resort
        if not label_text and name:
            label_text = name.replace("_", " ").title()
        
        return label_text
    
    def identify_field_type(self, label: str, name: str) -> str:
        """Identify the type of field based on label and name"""
        text = f"{label} {name}".lower()
        
        for field_type, patterns in self.COMMON_FIELD_PATTERNS.items():
            for pattern in patterns:
                if re.search(pattern, text):
                    return field_type
        
        return "text"


class FormFiller:
    """Fills job application forms automatically"""
    
    def __init__(self):
        self.browser = BrowserAutomation()
        self.analyzer = None
        self.user_data = self._prepare_user_data()
    
    def _prepare_user_data(self) -> Dict:
        """Prepare user data for form filling"""
        personal = USER_PROFILE["personal_info"]
        
        return {
            "name": personal["full_name"],
            "full_name": personal["full_name"],
            "first_name": personal["full_name"].split()[0],
            "last_name": " ".join(personal["full_name"].split()[1:]),
            "email": personal["email"],
            "phone": personal["phone"],
            "linkedin": personal["linkedin"],
            "portfolio": personal["linkedin"],  # Use LinkedIn as portfolio
            "github": "",  # Add if available
            "website": personal["linkedin"],
            "location": personal["location"],
            "city": personal["location"],
            "country": "Nigeria",
            "resume_path": USER_PROFILE["resume_path"],
            "cover_letter": "",
            "experience": "3+ years",
            "years_of_experience": "3",
        }
    
    def apply_to_job(self, application_url: str, job_title: str = "", company: str = "") -> Dict:
        """
        Apply to a job by filling out the application form
        
        Returns:
            Dict with 'success', 'message', and 'fields_filled' keys
        """
        if not SELENIUM_AVAILABLE:
            return {
                "success": False,
                "message": "Selenium not installed. Cannot fill forms.",
                "fields_filled": 0
            }
        
        try:
            self.browser.start()
            self.analyzer = FormAnalyzer(self.browser)
            
            # Navigate to application page
            logger.info(f"Navigating to application form: {application_url}")
            self.browser.navigate(application_url)
            
            # Wait for page to load
            time.sleep(3)
            
            # Analyze form
            fields = self.analyzer.analyze_form()
            logger.info(f"Found {len(fields)} form fields")
            
            if not fields:
                return {
                    "success": False,
                    "message": "No form fields found on the page",
                    "fields_filled": 0
                }
            
            # Fill each field
            filled_count = 0
            for field in fields:
                if self._fill_field(field):
                    filled_count += 1
            
            # Don't actually submit for safety
            # submit_buttons = self.browser.find_elements(By.CSS_SELECTOR, "input[type='submit'], button[type='submit']")
            
            return {
                "success": True,
                "message": f"Form filled successfully ({filled_count}/{len(fields)} fields)",
                "fields_filled": filled_count,
                "total_fields": len(fields)
            }
            
        except Exception as e:
            logger.error(f"Error filling form: {e}")
            return {
                "success": False,
                "message": f"Error: {str(e)}",
                "fields_filled": 0
            }
        finally:
            self.browser.stop()
    
    def _fill_field(self, field: FormField) -> bool:
        """Fill a single form field"""
        try:
            field_type = self.analyzer.identify_field_type(field.label, field.name)
            
            # Skip submit buttons
            if field.field_type == "submit":
                return False
            
            # Get value for this field type
            value = self._get_field_value(field_type, field)
            
            if not value:
                logger.debug(f"No value for field: {field.label}")
                return False
            
            # Fill based on field type
            if field.field_type in ["text", "email", "tel", "url", "textarea"]:
                return self.browser.fill_field(field.element, value)
            
            elif field.field_type == "select":
                return self.browser.select_option(field.element, value)
            
            elif field.field_type == "file":
                if field_type == "resume":
                    return self.browser.upload_file(field.element, value)
            
            elif field.field_type == "checkbox":
                # Check if it's a terms/agreement checkbox
                if "agree" in field.label.lower() or "terms" in field.label.lower():
                    # Don't auto-check terms
                    return False
                return self.browser.click_element(field.element)
            
            return False
            
        except Exception as e:
            logger.warning(f"Error filling field {field.name}: {e}")
            return False
    
    def _get_field_value(self, field_type: str, field: FormField) -> str:
        """Get the appropriate value for a field type"""
        value = self.user_data.get(field_type, "")
        
        # Special handling for cover letter
        if field_type == "cover_letter":
            value = self._generate_cover_letter()
        
        return value
    
    def _generate_cover_letter(self) -> str:
        """Generate a cover letter for the form"""
        return f"""Dear Hiring Manager,

I am a Software Engineer with over 3 years of experience in backend development using Node.js, Nest.js, and various database technologies. I have successfully delivered scalable fintech and marketplace platforms.

My key skills include:
- Backend: Node.js, Nest.js, Express.js, MongoDB, PostgreSQL, gRPC, WebSocket
- DevOps: Git, Docker, CI/CD, Cloud Platforms
- Blockchain: Solidity, Web3.js

I am excited about this opportunity and look forward to discussing how I can contribute to your team.

Best regards,
{self.user_data['full_name']}
"""


# Global instance
form_filler = FormFiller()
