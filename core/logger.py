"""
Logging system for the Job Application System
"""
import logging
import sys
from pathlib import Path
from datetime import datetime
from logging.handlers import RotatingFileHandler, TimedRotatingFileHandler

from config.settings import LOGS_DIR, LOGGING_CONFIG


class ColoredFormatter(logging.Formatter):
    """Custom formatter with colors for console output"""
    
    COLORS = {
        'DEBUG': '\033[36m',     # Cyan
        'INFO': '\033[32m',      # Green
        'WARNING': '\033[33m',   # Yellow
        'ERROR': '\033[31m',     # Red
        'CRITICAL': '\033[35m',  # Magenta
        'RESET': '\033[0m'
    }
    
    def format(self, record):
        log_color = self.COLORS.get(record.levelname, self.COLORS['RESET'])
        reset_color = self.COLORS['RESET']
        
        # Add color to levelname
        record.levelname = f"{log_color}{record.levelname}{reset_color}"
        
        return super().format(record)


def setup_logger(name: str = "job_application_system") -> logging.Logger:
    """Setup and configure the logger"""
    
    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, LOGGING_CONFIG["level"].upper()))
    
    # Clear existing handlers
    logger.handlers = []
    
    # Create formatters
    file_formatter = logging.Formatter(LOGGING_CONFIG["format"])
    console_formatter = ColoredFormatter(LOGGING_CONFIG["format"])
    
    # File handler - daily rotation
    log_file = LOGS_DIR / f"{name}.log"
    file_handler = TimedRotatingFileHandler(
        log_file,
        when="midnight",
        interval=1,
        backupCount=LOGGING_CONFIG.get("max_log_files", 30)
    )
    file_handler.setFormatter(file_formatter)
    file_handler.setLevel(logging.DEBUG)
    logger.addHandler(file_handler)
    
    # Error file handler - separate file for errors
    error_log_file = LOGS_DIR / f"{name}_errors.log"
    error_handler = RotatingFileHandler(
        error_log_file,
        maxBytes=10*1024*1024,  # 10MB
        backupCount=5
    )
    error_handler.setFormatter(file_formatter)
    error_handler.setLevel(logging.ERROR)
    logger.addHandler(error_handler)
    
    # Console handler
    if LOGGING_CONFIG.get("console_output", True):
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setFormatter(console_formatter)
        console_handler.setLevel(logging.INFO)
        logger.addHandler(console_handler)
    
    return logger


# Application logger instance
logger = setup_logger()


def log_application_event(
    level: str, 
    message: str, 
    module: str = None, 
    details: dict = None
):
    """Log an application event to both file and database"""
    from core.database import db
    
    # Log to file
    log_func = getattr(logger, level.lower(), logger.info)
    log_func(f"[{module}] {message}" if module else message)
    
    # Log to database
    try:
        details_str = str(details) if details else None
        db.log_system(level.upper(), message, module, details_str)
    except Exception as e:
        logger.error(f"Failed to log to database: {e}")


class ApplicationLogger:
    """Context manager for logging application operations"""
    
    def __init__(self, operation: str, job_id: str = None):
        self.operation = operation
        self.job_id = job_id
        self.start_time = None
    
    def __enter__(self):
        self.start_time = datetime.now()
        logger.info(f"Starting: {self.operation}")
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        duration = (datetime.now() - self.start_time).total_seconds()
        
        if exc_type is None:
            logger.info(f"Completed: {self.operation} (took {duration:.2f}s)")
        else:
            logger.error(
                f"Failed: {self.operation} (took {duration:.2f}s) - {exc_val}",
                exc_info=True
            )
        
        return False  # Don't suppress exceptions
