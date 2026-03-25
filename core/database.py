"""
Database module for tracking job applications and preventing duplicates.
Uses SQLite for simplicity and portability.
"""
import sqlite3
import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass, asdict
from contextlib import contextmanager
import threading

from config.settings import DATABASE_CONFIG


@dataclass
class JobApplication:
    """Data class representing a job application"""
    id: Optional[int] = None
    job_id: str = ""  # Unique identifier from job source
    job_title: str = ""
    company_name: str = ""
    company_email: Optional[str] = None
    job_url: str = ""
    job_source: str = ""  # linkedin, indeed, etc.
    job_location: str = ""
    job_type: str = ""  # full-time, contract, etc.
    salary_range: Optional[str] = None
    job_description: str = ""
    application_method: str = ""  # email, form, api
    application_url: Optional[str] = None
    status: str = "pending"  # pending, applied, failed, rejected, interview, hired
    applied_at: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    cover_letter_used: Optional[str] = None
    resume_used: Optional[str] = None
    notes: Optional[str] = None
    error_message: Optional[str] = None
    follow_up_sent: bool = False
    follow_up_date: Optional[str] = None
    response_received: bool = False
    response_date: Optional[str] = None
    response_type: Optional[str] = None  # interview_request, rejection, etc.
    
    def to_dict(self) -> Dict:
        return asdict(self)
    
    @classmethod
    def from_row(cls, row: sqlite3.Row) -> 'JobApplication':
        return cls(**{key: row[key] for key in row.keys()})


class ApplicationDatabase:
    """SQLite database manager for job applications"""
    
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        
        self.db_path = DATABASE_CONFIG["path"]
        self._initialized = True
        self._local = threading.local()
        self._init_database()
    
    @contextmanager
    def _get_connection(self):
        """Get a database connection (thread-safe)"""
        if not hasattr(self._local, 'connection') or self._local.connection is None:
            self._local.connection = sqlite3.connect(str(self.db_path))
            self._local.connection.row_factory = sqlite3.Row
        
        try:
            yield self._local.connection
        except Exception as e:
            self._local.connection.rollback()
            raise e
    
    def _init_database(self):
        """Initialize database tables"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            # Main applications table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS applications (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    job_id TEXT UNIQUE NOT NULL,
                    job_title TEXT NOT NULL,
                    company_name TEXT NOT NULL,
                    company_email TEXT,
                    job_url TEXT NOT NULL,
                    job_source TEXT NOT NULL,
                    job_location TEXT,
                    job_type TEXT,
                    salary_range TEXT,
                    job_description TEXT,
                    application_method TEXT NOT NULL,
                    application_url TEXT,
                    status TEXT DEFAULT 'pending',
                    applied_at TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    cover_letter_used TEXT,
                    resume_used TEXT,
                    notes TEXT,
                    error_message TEXT,
                    follow_up_sent INTEGER DEFAULT 0,
                    follow_up_date TEXT,
                    response_received INTEGER DEFAULT 0,
                    response_date TEXT,
                    response_type TEXT
                )
            """)
            
            # Index for faster duplicate checking
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_job_id ON applications(job_id)
            """)
            
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_company_job ON applications(company_name, job_title)
            """)
            
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_status ON applications(status)
            """)
            
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_applied_at ON applications(applied_at)
            """)
            
            # Job search history table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS search_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    search_date TEXT DEFAULT CURRENT_TIMESTAMP,
                    job_source TEXT NOT NULL,
                    keywords TEXT,
                    location TEXT,
                    jobs_found INTEGER DEFAULT 0,
                    new_jobs INTEGER DEFAULT 0,
                    applied_jobs INTEGER DEFAULT 0
                )
            """)
            
            # Email log table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS email_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    sent_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    recipient TEXT NOT NULL,
                    subject TEXT NOT NULL,
                    application_id INTEGER,
                    status TEXT,
                    error_message TEXT,
                    FOREIGN KEY (application_id) REFERENCES applications(id)
                )
            """)
            
            # System log table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS system_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT DEFAULT CURRENT_TIMESTAMP,
                    level TEXT NOT NULL,
                    module TEXT,
                    message TEXT NOT NULL,
                    details TEXT
                )
            """)
            
            conn.commit()
    
    # Application CRUD operations
    
    def add_application(self, application: JobApplication) -> int:
        """Add a new job application to the database"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            now = datetime.now().isoformat()
            application.created_at = now
            application.updated_at = now
            
            cursor.execute("""
                INSERT INTO applications (
                    job_id, job_title, company_name, company_email, job_url,
                    job_source, job_location, job_type, salary_range, job_description,
                    application_method, application_url, status, applied_at,
                    cover_letter_used, resume_used, notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                application.job_id, application.job_title, application.company_name,
                application.company_email, application.job_url, application.job_source,
                application.job_location, application.job_type, application.salary_range,
                application.job_description, application.application_method,
                application.application_url, application.status, application.applied_at,
                application.cover_letter_used, application.resume_used, application.notes
            ))
            
            conn.commit()
            return cursor.lastrowid
    
    def update_application(self, application_id: int, **kwargs) -> bool:
        """Update an existing application"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            kwargs['updated_at'] = datetime.now().isoformat()
            
            set_clause = ", ".join([f"{k} = ?" for k in kwargs.keys()])
            values = list(kwargs.values()) + [application_id]
            
            cursor.execute(f"""
                UPDATE applications SET {set_clause} WHERE id = ?
            """, values)
            
            conn.commit()
            return cursor.rowcount > 0
    
    def get_application(self, application_id: int) -> Optional[JobApplication]:
        """Get a single application by ID"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM applications WHERE id = ?", (application_id,))
            row = cursor.fetchone()
            return JobApplication.from_row(row) if row else None
    
    def get_application_by_job_id(self, job_id: str) -> Optional[JobApplication]:
        """Get application by job ID (from job source)"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM applications WHERE job_id = ?", (job_id,))
            row = cursor.fetchone()
            return JobApplication.from_row(row) if row else None
    
    def get_all_applications(
        self, 
        status: Optional[str] = None,
        job_source: Optional[str] = None,
        days: Optional[int] = None,
        limit: Optional[int] = None
    ) -> List[JobApplication]:
        """Get applications with optional filters"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            query = "SELECT * FROM applications WHERE 1=1"
            params = []
            
            if status:
                query += " AND status = ?"
                params.append(status)
            
            if job_source:
                query += " AND job_source = ?"
                params.append(job_source)
            
            if days:
                date_limit = (datetime.now() - timedelta(days=days)).isoformat()
                query += " AND created_at >= ?"
                params.append(date_limit)
            
            query += " ORDER BY created_at DESC"
            
            if limit:
                query += f" LIMIT {limit}"
            
            cursor.execute(query, params)
            rows = cursor.fetchall()
            return [JobApplication.from_row(row) for row in rows]
    
    def is_duplicate(self, job_id: str, company_name: str, job_title: str, days: int = 30) -> bool:
        """Check if this job has already been applied to within the specified days"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            date_limit = (datetime.now() - timedelta(days=days)).isoformat()
            
            # Check by job_id
            cursor.execute("""
                SELECT 1 FROM applications 
                WHERE job_id = ? AND created_at >= ?
            """, (job_id, date_limit))
            
            if cursor.fetchone():
                return True
            
            # Check by company + job title combination
            cursor.execute("""
                SELECT 1 FROM applications 
                WHERE company_name = ? AND job_title = ? AND created_at >= ?
            """, (company_name, job_title, date_limit))
            
            return cursor.fetchone() is not None
    
    def get_statistics(self) -> Dict:
        """Get application statistics"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            stats = {}
            
            # Total applications
            cursor.execute("SELECT COUNT(*) FROM applications")
            stats['total_applications'] = cursor.fetchone()[0]
            
            # By status
            cursor.execute("""
                SELECT status, COUNT(*) as count 
                FROM applications 
                GROUP BY status
            """)
            stats['by_status'] = {row[0]: row[1] for row in cursor.fetchall()}
            
            # By source
            cursor.execute("""
                SELECT job_source, COUNT(*) as count 
                FROM applications 
                GROUP BY job_source
            """)
            stats['by_source'] = {row[0]: row[1] for row in cursor.fetchall()}
            
            # Today's applications
            today = datetime.now().strftime("%Y-%m-%d")
            cursor.execute("""
                SELECT COUNT(*) FROM applications 
                WHERE DATE(created_at) = ?
            """, (today,))
            stats['today_applications'] = cursor.fetchone()[0]
            
            # This week's applications
            week_ago = (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d")
            cursor.execute("""
                SELECT COUNT(*) FROM applications 
                WHERE DATE(created_at) >= ?
            """, (week_ago,))
            stats['week_applications'] = cursor.fetchone()[0]
            
            # Response rate
            cursor.execute("""
                SELECT 
                    COUNT(*) as total,
                    SUM(CASE WHEN response_received = 1 THEN 1 ELSE 0 END) as responses
                FROM applications
            """)
            row = cursor.fetchone()
            if row and row[0] > 0:
                stats['response_rate'] = round((row[1] / row[0]) * 100, 2)
            else:
                stats['response_rate'] = 0
            
            return stats
    
    # Search history operations
    
    def log_search(
        self, 
        job_source: str, 
        keywords: str, 
        location: str,
        jobs_found: int = 0,
        new_jobs: int = 0,
        applied_jobs: int = 0
    ) -> int:
        """Log a job search session"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO search_history 
                (job_source, keywords, location, jobs_found, new_jobs, applied_jobs)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (job_source, keywords, location, jobs_found, new_jobs, applied_jobs))
            conn.commit()
            return cursor.lastrowid
    
    # Email log operations
    
    def log_email(
        self, 
        recipient: str, 
        subject: str, 
        application_id: Optional[int] = None,
        status: str = "sent",
        error_message: Optional[str] = None
    ) -> int:
        """Log an email sent"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO email_log 
                (recipient, subject, application_id, status, error_message)
                VALUES (?, ?, ?, ?, ?)
            """, (recipient, subject, application_id, status, error_message))
            conn.commit()
            return cursor.lastrowid
    
    # System log operations
    
    def log_system(
        self, 
        level: str, 
        message: str, 
        module: Optional[str] = None,
        details: Optional[str] = None
    ) -> int:
        """Log a system event"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO system_log (level, module, message, details)
                VALUES (?, ?, ?, ?)
            """, (level, module, message, details))
            conn.commit()
            return cursor.lastrowid
    
    def cleanup_old_records(self, days: int = 90):
        """Remove old system logs to keep database size manageable"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cutoff_date = (datetime.now() - timedelta(days=days)).isoformat()
            
            cursor.execute("""
                DELETE FROM system_log WHERE timestamp < ?
            """, (cutoff_date,))
            
            cursor.execute("""
                DELETE FROM search_history WHERE search_date < ?
            """, (cutoff_date,))
            
            conn.commit()
            return cursor.rowcount


# Singleton instance
db = ApplicationDatabase()
