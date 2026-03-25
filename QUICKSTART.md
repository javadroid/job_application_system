# 🚀 Quick Start Guide

## Automated Job Application System for Emmanuel Ochigbo

### ⚡ Get Started in 3 Minutes

#### Step 1: Setup (One-time)
```bash
cd /mnt/okcomputer/output/job_application_system
python3 setup.py
```

#### Step 2: Configure Email (Required for Applications)
Edit the `.env` file:
```bash
# For Gmail, generate an App Password at:
# https://support.google.com/accounts/answer/185833
EMAIL_PASSWORD=your_app_password_here
```

#### Step 3: Run Your First Search
```bash
python3 main.py --run-once
```

### 📋 Common Commands

```bash
# Run job search once
python3 main.py --run-once

# Start automated scheduler (runs every hour)
python3 main.py --start-scheduler

# View statistics
python3 main.py --stats

# View recent applications
python3 main.py --recent 20

# Start web dashboard
python3 dashboard/app.py
# Then open http://localhost:5000

# Use the interactive menu
./run.sh
```

### 🖥️ Dashboard

The web dashboard provides:
- Real-time application statistics
- Recent applications with status
- Manual search controls
- Scheduler controls
- Visual breakdowns

### 📊 What the System Does

1. **Searches** multiple job boards every hour:
   - LinkedIn
   - Indeed
   - RemoteOK
   - WeWorkRemotely

2. **Filters** jobs based on your profile:
   - Backend Developer roles
   - Remote positions
   - Matches your skills (Node.js, Nest.js, etc.)

3. **Applies** automatically:
   - Sends personalized emails with resume
   - Can fill online forms (manual review recommended)

4. **Tracks** everything:
   - Prevents duplicate applications
   - Logs all activities
   - Provides statistics

### 🔒 Safety Features

- ✅ Won't apply to same job twice (30-day window)
- ✅ Daily application limits (default: 50/day)
- ✅ Email rate limiting (10/hour)
- ✅ Request delays to avoid being blocked
- ✅ All actions logged for transparency

### 📝 Your Profile

Your profile is pre-configured in `config/user_profile.py`:
- **Name**: Emmanuel Ochigbo
- **Role**: Backend Developer (3+ years)
- **Skills**: Node.js, Nest.js, MongoDB, PostgreSQL, etc.
- **Target**: Remote positions (Nigerian + International)

### 🆘 Troubleshooting

**Email not sending?**
- Check `.env` file has correct password
- Use Gmail App Password (not regular password)

**No jobs found?**
- Check internet connection
- Some sites may block bots (increase `request_delay`)

**Want to stop?**
- Press `Ctrl+C` to stop scheduler
- Close terminal to stop dashboard

### 📈 Monitoring

View logs:
```bash
# Main log
tail -f logs/job_application_system.log

# Error log
tail -f logs/job_application_system_errors.log
```

### 🎯 Next Steps

1. Run `python3 main.py --run-once` to test
2. Configure email in `.env`
3. Start scheduler with `python3 main.py --start-scheduler`
4. Open dashboard at http://localhost:5000
5. Check logs daily for first week

---

**Happy job hunting! 🎉**
