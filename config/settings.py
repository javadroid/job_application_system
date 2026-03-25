"""
System Settings and Configuration
"""
import os
from pathlib import Path

# Base paths
BASE_DIR = Path("/mnt/okcomputer/output/job_application_system")
DATA_DIR = BASE_DIR / "data"
LOGS_DIR = BASE_DIR / "logs"
ASSETS_DIR = BASE_DIR / "assets"

# Create directories if they don't exist
for dir_path in [DATA_DIR, LOGS_DIR, ASSETS_DIR]:
    dir_path.mkdir(parents=True, exist_ok=True)

# Database configuration
DATABASE_CONFIG = {
    "path": DATA_DIR / "applications.db",
    "backup_interval_hours": 24,
}

# Scheduler configuration
SCHEDULER_CONFIG = {
    "check_interval_hours": 1,
    "max_applications_per_run": 10,
    "max_applications_per_day": 50,
    "run_times": [  # Run at these hours (24-hour format)
        "09:00", "10:00", "11:00", "12:00", 
        "13:00", "14:00", "15:00", "16:00", "17:00"
    ],
    "timezone": "Africa/Lagos"
}

# Job search configuration
JOB_SEARCH_CONFIG = {
    "request_timeout": 30,
    "request_delay": 2,  # Seconds between requests
    "retry_attempts": 3,
    "retry_delay": 5,
    "max_jobs_per_source": 20,
    "job_age_limit_days": 7,  # Only apply to jobs posted within last 7 days
    "duplicate_check_days": 30,  # Don't reapply to same job within 30 days
}

# Email configuration
EMAIL_CONFIG = {
    "smtp_server": os.getenv("SMTP_SERVER", "smtp.gmail.com"),
    "smtp_port": int(os.getenv("SMTP_PORT", "587")),
    "use_tls": True,
    "sender_email": os.getenv("SENDER_EMAIL", "ochigboemmanuel32@gmail.com"),
    "sender_password": os.getenv("EMAIL_PASSWORD", ""),  # App password for Gmail
    "max_emails_per_hour": 10,
}

# Browser automation configuration
BROWSER_CONFIG = {
    "headless": True,
    "window_size": (1920, 1080),
    "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "implicit_wait": 10,
    "page_load_timeout": 30,
}

# Logging configuration
LOGGING_CONFIG = {
    "level": "INFO",
    "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    "file_rotation": "daily",
    "max_log_files": 30,
    "console_output": True,
}

# Dashboard configuration
DASHBOARD_CONFIG = {
    "host": "0.0.0.0",
    "port": 5000,
    "debug": False,
    "secret_key": os.getenv("DASHBOARD_SECRET_KEY", "your-secret-key-change-in-production"),
}

# Application templates
APPLICATION_TEMPLATES = {
    "cover_letter": {
        "default": "templates/cover_letter_default.txt",
        "fintech": "templates/cover_letter_fintech.txt",
        "blockchain": "templates/cover_letter_blockchain.txt",
        "startup": "templates/cover_letter_startup.txt",
    },
    "follow_up": {
        "default": "templates/follow_up_default.txt",
    }
}

# API Keys (load from environment variables)
API_KEYS = {
    "linkedin": os.getenv("LINKEDIN_API_KEY", ""),
    "indeed": os.getenv("INDEED_API_KEY", ""),
    "openai": os.getenv("OPENAI_API_KEY", ""),
}

# Notification settings
NOTIFICATION_CONFIG = {
    "email_notifications": True,
    "notification_email": "ochigboemmanuel32@gmail.com",
    "notify_on": {
        "application_sent": True,
        "application_failed": True,
        "daily_summary": True,
        "weekly_report": True,
    }
}
