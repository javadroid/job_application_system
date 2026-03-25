# 🤖 Automated Job Application System

An intelligent, automated job search and application system designed for **Emmanuel Ochigbo** - Backend Developer. This system continuously searches for remote job openings across local (Nigerian) and international markets, automatically applies to relevant positions, and tracks all applications to prevent duplicates.

## ✨ Features

### 🔍 Job Search
- **Multi-Source Search**: Searches LinkedIn, Indeed, RemoteOK, WeWorkRemotely, and more
- **Smart Filtering**: Automatically filters jobs based on your skills and preferences
- **Remote-First**: Prioritizes fully remote positions
- **Relevance Scoring**: Matches jobs to your profile using keyword analysis

### 📧 Application Automation
- **Email Applications**: Automatically sends personalized cover letters with resume
- **Form Filling**: Can fill online application forms (with safety controls)
- **Template System**: Multiple cover letter templates for different industries
- **Rate Limiting**: Respects email sending limits to avoid spam flags

### 🗄️ Application Tracking
- **SQLite Database**: Tracks all applications with full history
- **Duplicate Prevention**: Prevents re-applying to the same job within 30 days
- **Status Tracking**: Tracks pending, applied, failed, interview, and hired statuses
- **Statistics Dashboard**: View application metrics and response rates

### ⏰ Scheduling
- **Hourly Runs**: Automatically searches and applies every hour
- **Daily Reports**: Sends summary reports of daily activities
- **Configurable Schedule**: Customize run times and frequency

### 🖥️ Web Dashboard
- **Real-time Monitoring**: View system status and recent applications
- **Manual Controls**: Trigger searches manually or control the scheduler
- **Statistics**: Visual breakdown of applications by status and source
- **Auto-refresh**: Dashboard updates automatically every 60 seconds

## 🚀 Quick Start

### 1. Installation

```bash
# Navigate to the project directory
cd /mnt/okcomputer/output/job_application_system

# Run the setup script
python setup.py
```

### 2. Configuration

Edit the `.env` file with your email credentials:

```bash
# For Gmail, use an App Password
# Generate one at: https://support.google.com/accounts/answer/185833
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SENDER_EMAIL=ochigboemmanuel32@gmail.com
EMAIL_PASSWORD=your_app_password_here
```

Update your profile in `config/user_profile.py` if needed.

### 3. Run the System

```bash
# Run a single job search
python main.py --run-once

# Start the automated scheduler (runs every hour)
python main.py --start-scheduler

# Start the web dashboard
python dashboard/app.py
```

## 📖 Usage Guide

### Command Line Options

```bash
# Run job search once
python main.py --run-once

# Start the hourly scheduler
python main.py --start-scheduler

# View statistics
python main.py --stats

# View recent applications
python main.py --recent 10

# Show help
python main.py --help
```

### Web Dashboard

Start the dashboard:
```bash
python dashboard/app.py
```

Then open http://localhost:5000 in your browser.

**Dashboard Features:**
- View total applications, today's count, and response rate
- See recent applications with status badges
- Run job searches manually
- Start/stop the scheduler
- View breakdown by status and source

## 🏗️ Project Structure

```
job_application_system/
├── main.py                  # Main entry point
├── setup.py                 # Setup script
├── requirements.txt         # Python dependencies
├── README.md               # This file
│
├── config/                 # Configuration
│   ├── user_profile.py     # Your profile & preferences
│   ├── settings.py         # System settings
│   └── __init__.py
│
├── core/                   # Core modules
│   ├── database.py         # SQLite database for tracking
│   ├── scheduler.py        # APScheduler integration
│   ├── logger.py           # Logging system
│   └── __init__.py
│
├── job_search/             # Job search implementations
│   ├── base.py             # Base class for searchers
│   ├── linkedin.py         # LinkedIn job search
│   ├── indeed.py           # Indeed job search
│   ├── remoteok.py         # RemoteOK job search
│   ├── weworkremotely.py   # WeWorkRemotely job search
│   └── __init__.py
│
├── application/            # Application modules
│   ├── email_sender.py     # Email application sender
│   ├── form_filler.py      # Form automation (Selenium)
│   └── __init__.py
│
├── utils/                  # Utility functions
│   ├── helpers.py
│   └── __init__.py
│
├── dashboard/              # Web dashboard
│   ├── app.py              # Flask application
│   └── templates/
│       └── dashboard.html
│
├── data/                   # SQLite database
│   └── applications.db
│
└── logs/                   # Application logs
    ├── job_application_system.log
    └── job_application_system_errors.log
```

## ⚙️ Configuration

### User Profile (`config/user_profile.py`)

Update your profile information:

```python
USER_PROFILE = {
    "personal_info": {
        "full_name": "Emmanuel Ochigbo",
        "email": "ochigboemmanuel32@gmail.com",
        "phone": "+2348104944428",
        "linkedin": "https://linkedin.com/in/eochigbo",
        # ...
    },
    "skills": {
        "backend": ["Node.js", "Nest.js", "Express.js", "MongoDB", "PostgreSQL"],
        # ...
    },
    "job_preferences": {
        "roles": ["Backend Developer", "Software Engineer", "Full Stack Developer"],
        # ...
    }
}
```

### Job Boards (`config/user_profile.py`)

Enable/disable job sources:

```python
JOB_BOARDS = {
    "linkedin": {"enabled": True},
    "indeed": {"enabled": True},
    "remoteok": {"enabled": True},
    "weworkremotely": {"enabled": True},
}
```

### System Settings (`config/settings.py`)

Adjust system behavior:

```python
SCHEDULER_CONFIG = {
    "check_interval_hours": 1,      # How often to search
    "max_applications_per_day": 50,  # Daily limit
}

JOB_SEARCH_CONFIG = {
    "request_delay": 2,              # Seconds between requests
    "max_jobs_per_source": 20,       # Max jobs per source
    "duplicate_check_days": 30,      # Don't reapply within 30 days
}

EMAIL_CONFIG = {
    "max_emails_per_hour": 10,       # Email rate limit
}
```

## 📊 Database Schema

### Applications Table
- `id` - Primary key
- `job_id` - Unique identifier from job source
- `job_title`, `company_name` - Job details
- `job_url`, `job_source` - Source information
- `application_method` - email/form/api
- `status` - pending/applied/failed/interview/hired
- `applied_at`, `created_at` - Timestamps
- `response_received`, `response_date` - Response tracking

### Search History Table
- Tracks each search session
- Records jobs found, new jobs, applications sent

### Email Log Table
- Tracks all emails sent
- Records success/failure status

## 🔒 Safety Features

1. **Duplicate Prevention**: Won't apply to the same job within 30 days
2. **Rate Limiting**: Respects request delays and email limits
3. **Daily Limits**: Configurable maximum applications per day
4. **No Auto-Submit**: Form filling stops before submission for review
5. **Logging**: All actions are logged for transparency

## 🛠️ Troubleshooting

### Email Not Sending
- Check `.env` file has correct credentials
- For Gmail, use an App Password (not your regular password)
- Enable "Less secure app access" or use App Passwords
- Check `logs/` directory for error messages

### No Jobs Found
- Check internet connection
- Some sites may block automated requests
- Try increasing `request_delay` in settings
- Check logs for specific errors

### Database Errors
- Delete `data/applications.db` to reset (you'll lose history)
- Check file permissions

### Scheduler Not Running
- Check if another instance is running
- View logs for errors
- Try restarting the system

## 📈 Monitoring

### View Logs
```bash
# View main log
tail -f logs/job_application_system.log

# View error log
tail -f logs/job_application_system_errors.log
```

### Check Database
```python
from core.database import db

# Get statistics
print(db.get_statistics())

# Get recent applications
apps = db.get_all_applications(limit=10)
for app in apps:
    print(f"{app.job_title} at {app.company_name} - {app.status}")
```

## 🔄 Maintenance

### Daily
- System automatically cleans old logs
- Daily counter resets at midnight
- Daily reports sent at 6 PM

### Weekly
- Review application statistics
- Update profile if needed
- Check response rates

### Monthly
- Review and update search keywords
- Clean up old applications if needed
- Update resume if necessary

## 📝 Cover Letter Templates

Templates are stored in `assets/templates/`:

- `default.txt` - General template
- `fintech.txt` - For fintech positions
- `blockchain.txt` - For Web3/blockchain roles
- `followup.txt` - For follow-up emails

Variables available in templates:
- `$full_name` - Your name
- `$email` - Your email
- `$phone` - Your phone
- `$linkedin` - LinkedIn URL
- `$job_title` - Job title
- `$company_name` - Company name
- `$company_reason` - Why you're interested

## 🎯 Future Enhancements

- [ ] AI-powered cover letter generation
- [ ] More job sources (AngelList, CryptoJobs, etc.)
- [ ] Interview scheduling integration
- [ ] Email response parsing
- [ ] Advanced filtering with ML
- [ ] Mobile app for monitoring

## 📧 Support

For issues or questions:
1. Check the logs in `logs/` directory
2. Review the configuration files
3. Ensure all dependencies are installed

## 📄 License

This project is for personal use by Emmanuel Ochigbo.

---

**Built with ❤️ for automated job hunting**
