"""
Setup script for the Automated Job Application System
"""
import os
import sys
import subprocess
from pathlib import Path


def print_banner():
    """Print setup banner"""
    print("""
╔════════════════════════════════════════════════════════════════╗
║                                                                ║
║         🤖 AUTOMATED JOB APPLICATION SYSTEM 🤖                ║
║                                                                ║
║  For: Emmanuel Ochigbo - Backend Developer                    ║
║  Remote Job Search & Application Automation                   ║
║                                                                ║
╚════════════════════════════════════════════════════════════════╝
    """)


def check_python_version():
    """Check Python version"""
    if sys.version_info < (3, 8):
        print("❌ Python 3.8 or higher is required")
        sys.exit(1)
    print(f"✅ Python version: {sys.version_info.major}.{sys.version_info.minor}")


def install_dependencies():
    """Install required packages"""
    print("\n📦 Installing dependencies...")
    
    requirements_file = Path(__file__).parent / "requirements.txt"
    
    if not requirements_file.exists():
        print("❌ requirements.txt not found")
        return False
    
    try:
        subprocess.check_call([
            sys.executable, "-m", "pip", "install", "-r", str(requirements_file)
        ])
        print("✅ Dependencies installed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to install dependencies: {e}")
        return False


def create_directories():
    """Create necessary directories"""
    print("\n📁 Creating directories...")
    
    base_dir = Path(__file__).parent
    
    directories = [
        base_dir / "data",
        base_dir / "logs",
        base_dir / "assets" / "templates",
    ]
    
    for directory in directories:
        directory.mkdir(parents=True, exist_ok=True)
        print(f"  ✅ {directory}")
    
    print("✅ Directories created")


def setup_environment():
    """Setup environment variables"""
    print("\n🔧 Setting up environment...")
    
    env_file = Path(__file__).parent / ".env"
    
    if env_file.exists():
        print("  ℹ️  .env file already exists")
        return
    
    env_content = """# Job Application System Environment Variables

# Email Configuration (for sending applications)
# For Gmail, use an App Password: https://support.google.com/accounts/answer/185833
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SENDER_EMAIL=ochigboemmanuel32@gmail.com
EMAIL_PASSWORD=your_app_password_here

# Optional: API Keys for job boards
LINKEDIN_API_KEY=
INDEED_API_KEY=

# Dashboard Secret Key (change in production)
DASHBOARD_SECRET_KEY=change-this-in-production
"""
    
    env_file.write_text(env_content)
    print(f"  ✅ Created .env file at {env_file}")
    print("  ⚠️  Please edit .env file with your email credentials")


def create_resume_link():
    """Create a link to the resume"""
    print("\n📄 Checking resume...")
    
    resume_path = Path("/mnt/okcomputer/upload/Emmanuel Ochigbo_Back End Developer.pdf")
    
    if resume_path.exists():
        print(f"  ✅ Resume found: {resume_path}")
    else:
        print(f"  ⚠️  Resume not found at expected location")
        print(f"     Please place your resume at: {resume_path}")


def run_initialization():
    """Run database initialization"""
    print("\n🗄️  Initializing database...")
    
    try:
        from core.database import db
        print("  ✅ Database initialized")
        
        # Test database
        stats = db.get_statistics()
        print(f"  ✅ Database test passed")
        
    except Exception as e:
        print(f"  ❌ Database initialization failed: {e}")
        return False
    
    return True


def print_usage():
    """Print usage instructions"""
    print("""
╔════════════════════════════════════════════════════════════════╗
║                     🚀 SETUP COMPLETE! 🚀                      ║
╚════════════════════════════════════════════════════════════════╝

📖 Usage Instructions:

1. Configure Email (Required for sending applications):
   - Edit the .env file with your email credentials
   - For Gmail, generate an App Password at:
     https://support.google.com/accounts/answer/185833

2. Run a single job search:
   python main.py --run-once

3. Start the automated scheduler (runs every hour):
   python main.py --start-scheduler

4. View statistics:
   python main.py --stats

5. Start the web dashboard:
   python dashboard/app.py
   Then open http://localhost:5000 in your browser

6. View recent applications:
   python main.py --recent 10

📁 Project Structure:
   ├── main.py              # Main entry point
   ├── config/              # Configuration files
   ├── core/                # Core modules (database, scheduler, logger)
   ├── job_search/          # Job search implementations
   ├── application/         # Application modules (email, forms)
   ├── dashboard/           # Web dashboard
   ├── data/                # SQLite database
   └── logs/                # Application logs

⚙️  Configuration:
   - Edit config/user_profile.py to update your profile
   - Edit config/settings.py to adjust system settings

📧 Support:
   For issues or questions, check the logs/ directory
    """)


def main():
    """Main setup function"""
    print_banner()
    
    check_python_version()
    install_dependencies()
    create_directories()
    setup_environment()
    create_resume_link()
    run_initialization()
    
    print_usage()


if __name__ == "__main__":
    main()
