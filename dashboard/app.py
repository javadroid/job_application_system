"""
Web Dashboard for the Job Application System
Flask-based monitoring interface
"""
import json
from datetime import datetime, timedelta
from pathlib import Path

try:
    from flask import Flask, render_template, jsonify, request
    FLASK_AVAILABLE = True
except ImportError:
    FLASK_AVAILABLE = False

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from core.database import db
from core.scheduler import scheduler
from core.logger import logger
from config.settings import DASHBOARD_CONFIG


# Create Flask app
app = Flask(__name__) if FLASK_AVAILABLE else None

if app:
    app.secret_key = DASHBOARD_CONFIG["secret_key"]


def get_dashboard_data():
    """Get data for the dashboard"""
    # Statistics
    stats = db.get_statistics()
    
    # Recent applications
    recent_apps = db.get_all_applications(limit=10)
    recent_applications = []
    for app in recent_apps:
        app_dict = app.to_dict()
        app_dict['applied_at'] = app.applied_at or app.created_at
        recent_applications.append(app_dict)
    
    # Applications by day (last 7 days)
    daily_stats = get_daily_stats()
    
    # Scheduler status
    scheduler_status = {
        "running": scheduler.is_running if scheduler else False,
        "jobs": scheduler.get_job_status() if scheduler else []
    }
    
    return {
        "stats": stats,
        "recent_applications": recent_applications,
        "daily_stats": daily_stats,
        "scheduler": scheduler_status
    }


def get_daily_stats():
    """Get application counts by day for the last 7 days"""
    daily = []
    for i in range(6, -1, -1):
        date = datetime.now() - timedelta(days=i)
        date_str = date.strftime("%Y-%m-%d")
        
        # This would need a proper query in the database
        # For now, return placeholder data
        daily.append({
            "date": date_str,
            "count": 0  # Would be fetched from database
        })
    
    return daily


if app:
    @app.route("/")
    def index():
        """Main dashboard page"""
        data = get_dashboard_data()
        return render_template("dashboard.html", data=data)
    
    @app.route("/api/stats")
    def api_stats():
        """API endpoint for statistics"""
        return jsonify(db.get_statistics())
    
    @app.route("/api/applications")
    def api_applications():
        """API endpoint for applications"""
        status = request.args.get("status")
        days = request.args.get("days", type=int)
        limit = request.args.get("limit", 50, type=int)
        
        applications = db.get_all_applications(
            status=status,
            days=days,
            limit=limit
        )
        
        return jsonify([app.to_dict() for app in applications])
    
    @app.route("/api/applications/<int:app_id>")
    def api_application_detail(app_id):
        """API endpoint for single application"""
        application = db.get_application(app_id)
        if application:
            return jsonify(application.to_dict())
        return jsonify({"error": "Application not found"}), 404
    
    @app.route("/api/scheduler/status")
    def api_scheduler_status():
        """API endpoint for scheduler status"""
        return jsonify({
            "running": scheduler.is_running,
            "jobs": scheduler.get_job_status()
        })
    
    @app.route("/api/scheduler/start", methods=["POST"])
    def api_scheduler_start():
        """Start the scheduler"""
        try:
            scheduler.start()
            return jsonify({"success": True, "message": "Scheduler started"})
        except Exception as e:
            return jsonify({"success": False, "message": str(e)}), 500
    
    @app.route("/api/scheduler/stop", methods=["POST"])
    def api_scheduler_stop():
        """Stop the scheduler"""
        try:
            scheduler.stop()
            return jsonify({"success": True, "message": "Scheduler stopped"})
        except Exception as e:
            return jsonify({"success": False, "message": str(e)}), 500
    
    @app.route("/api/search/run", methods=["POST"])
    def api_run_search():
        """Manually trigger a job search"""
        try:
            from main import JobApplicationSystem
            system = JobApplicationSystem()
            results = system.run_job_search()
            return jsonify({"success": True, "results": results})
        except Exception as e:
            return jsonify({"success": False, "message": str(e)}), 500


def create_html_template():
    """Create the HTML template for the dashboard"""
    template_dir = Path(__file__).parent / "templates"
    template_dir.mkdir(exist_ok=True)
    
    template_content = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Job Application System Dashboard</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, sans-serif;
            background: #f5f7fa;
            color: #333;
            line-height: 1.6;
        }
        
        .header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 2rem;
            text-align: center;
        }
        
        .header h1 {
            font-size: 2rem;
            margin-bottom: 0.5rem;
        }
        
        .container {
            max-width: 1400px;
            margin: 0 auto;
            padding: 2rem;
        }
        
        .stats-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 1.5rem;
            margin-bottom: 2rem;
        }
        
        .stat-card {
            background: white;
            border-radius: 12px;
            padding: 1.5rem;
            box-shadow: 0 2px 8px rgba(0,0,0,0.1);
            transition: transform 0.2s;
        }
        
        .stat-card:hover {
            transform: translateY(-4px);
            box-shadow: 0 4px 16px rgba(0,0,0,0.15);
        }
        
        .stat-card h3 {
            color: #666;
            font-size: 0.9rem;
            text-transform: uppercase;
            letter-spacing: 1px;
            margin-bottom: 0.5rem;
        }
        
        .stat-value {
            font-size: 2.5rem;
            font-weight: bold;
            color: #667eea;
        }
        
        .card {
            background: white;
            border-radius: 12px;
            padding: 1.5rem;
            box-shadow: 0 2px 8px rgba(0,0,0,0.1);
            margin-bottom: 1.5rem;
        }
        
        .card h2 {
            color: #333;
            margin-bottom: 1rem;
            padding-bottom: 0.5rem;
            border-bottom: 2px solid #f0f0f0;
        }
        
        .application-list {
            list-style: none;
        }
        
        .application-item {
            padding: 1rem;
            border-bottom: 1px solid #f0f0f0;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        
        .application-item:last-child {
            border-bottom: none;
        }
        
        .application-info h4 {
            color: #333;
            margin-bottom: 0.25rem;
        }
        
        .application-info p {
            color: #666;
            font-size: 0.9rem;
        }
        
        .status-badge {
            padding: 0.25rem 0.75rem;
            border-radius: 20px;
            font-size: 0.8rem;
            font-weight: 600;
            text-transform: uppercase;
        }
        
        .status-applied {
            background: #d4edda;
            color: #155724;
        }
        
        .status-pending {
            background: #fff3cd;
            color: #856404;
        }
        
        .status-failed {
            background: #f8d7da;
            color: #721c24;
        }
        
        .status-rejected {
            background: #f5c6cb;
            color: #721c24;
        }
        
        .status-interview {
            background: #cce5ff;
            color: #004085;
        }
        
        .controls {
            display: flex;
            gap: 1rem;
            margin-bottom: 2rem;
        }
        
        .btn {
            padding: 0.75rem 1.5rem;
            border: none;
            border-radius: 8px;
            cursor: pointer;
            font-size: 1rem;
            font-weight: 600;
            transition: all 0.2s;
        }
        
        .btn-primary {
            background: #667eea;
            color: white;
        }
        
        .btn-primary:hover {
            background: #5568d3;
        }
        
        .btn-success {
            background: #28a745;
            color: white;
        }
        
        .btn-danger {
            background: #dc3545;
            color: white;
        }
        
        .btn:disabled {
            opacity: 0.6;
            cursor: not-allowed;
        }
        
        .scheduler-status {
            display: flex;
            align-items: center;
            gap: 0.5rem;
        }
        
        .status-indicator {
            width: 12px;
            height: 12px;
            border-radius: 50%;
        }
        
        .status-running {
            background: #28a745;
            animation: pulse 2s infinite;
        }
        
        .status-stopped {
            background: #dc3545;
        }
        
        @keyframes pulse {
            0%, 100% { opacity: 1; }
            50% { opacity: 0.5; }
        }
        
        .chart-container {
            height: 300px;
            margin-top: 1rem;
        }
        
        .empty-state {
            text-align: center;
            padding: 3rem;
            color: #666;
        }
        
        .empty-state svg {
            width: 64px;
            height: 64px;
            margin-bottom: 1rem;
            opacity: 0.5;
        }
    </style>
</head>
<body>
    <div class="header">
        <h1>🚀 Job Application System</h1>
        <p>Automated Job Search & Application Dashboard</p>
    </div>
    
    <div class="container">
        <!-- Controls -->
        <div class="card">
            <div class="controls">
                <button class="btn btn-primary" onclick="runSearch()">
                    🔍 Run Job Search Now
                </button>
                <button class="btn btn-success" onclick="toggleScheduler()" id="schedulerBtn">
                    {% if data.scheduler.running %}⏹ Stop{% else %}▶ Start{% endif %} Scheduler
                </button>
                <div class="scheduler-status">
                    <div class="status-indicator {% if data.scheduler.running %}status-running{% else %}status-stopped{% endif %}"></div>
                    <span>Scheduler {% if data.scheduler.running %}Running{% else %}Stopped{% endif %}</span>
                </div>
            </div>
        </div>
        
        <!-- Statistics -->
        <div class="stats-grid">
            <div class="stat-card">
                <h3>Total Applications</h3>
                <div class="stat-value">{{ data.stats.total_applications }}</div>
            </div>
            <div class="stat-card">
                <h3>Today's Applications</h3>
                <div class="stat-value">{{ data.stats.today_applications }}</div>
            </div>
            <div class="stat-card">
                <h3>This Week</h3>
                <div class="stat-value">{{ data.stats.week_applications }}</div>
            </div>
            <div class="stat-card">
                <h3>Response Rate</h3>
                <div class="stat-value">{{ data.stats.response_rate }}%</div>
            </div>
        </div>
        
        <!-- Recent Applications -->
        <div class="card">
            <h2>📋 Recent Applications</h2>
            {% if data.recent_applications %}
            <ul class="application-list">
                {% for app in data.recent_applications %}
                <li class="application-item">
                    <div class="application-info">
                        <h4>{{ app.job_title }}</h4>
                        <p>{{ app.company_name }} • {{ app.job_source }} • {{ app.applied_at[:10] if app.applied_at else 'Pending' }}</p>
                    </div>
                    <span class="status-badge status-{{ app.status }}">{{ app.status }}</span>
                </li>
                {% endfor %}
            </ul>
            {% else %}
            <div class="empty-state">
                <p>No applications yet. Run a job search to get started!</p>
            </div>
            {% endif %}
        </div>
        
        <!-- Status Breakdown -->
        <div class="card">
            <h2>📊 Status Breakdown</h2>
            {% if data.stats.by_status %}
            <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 1rem;">
                {% for status, count in data.stats.by_status.items() %}
                <div style="text-align: center; padding: 1rem; background: #f8f9fa; border-radius: 8px;">
                    <div style="font-size: 1.5rem; font-weight: bold; color: #667eea;">{{ count }}</div>
                    <div style="color: #666; text-transform: capitalize;">{{ status }}</div>
                </div>
                {% endfor %}
            </div>
            {% else %}
            <div class="empty-state">
                <p>No data available</p>
            </div>
            {% endif %}
        </div>
        
        <!-- By Source -->
        <div class="card">
            <h2>🌐 Applications by Source</h2>
            {% if data.stats.by_source %}
            <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 1rem;">
                {% for source, count in data.stats.by_source.items() %}
                <div style="text-align: center; padding: 1rem; background: #f8f9fa; border-radius: 8px;">
                    <div style="font-size: 1.5rem; font-weight: bold; color: #764ba2;">{{ count }}</div>
                    <div style="color: #666; text-transform: capitalize;">{{ source }}</div>
                </div>
                {% endfor %}
            </div>
            {% else %}
            <div class="empty-state">
                <p>No data available</p>
            </div>
            {% endif %}
        </div>
    </div>
    
    <script>
        async function runSearch() {
            const btn = document.querySelector('button[onclick="runSearch()"]');
            btn.disabled = true;
            btn.textContent = '🔍 Searching...';
            
            try {
                const response = await fetch('/api/search/run', { method: 'POST' });
                const data = await response.json();
                
                if (data.success) {
                    alert(`Search complete!\\nJobs found: ${data.results.jobs_found}\\nApplications sent: ${data.results.applications_sent}`);
                    location.reload();
                } else {
                    alert('Error: ' + data.message);
                }
            } catch (error) {
                alert('Error: ' + error.message);
            } finally {
                btn.disabled = false;
                btn.textContent = '🔍 Run Job Search Now';
            }
        }
        
        async function toggleScheduler() {
            const btn = document.getElementById('schedulerBtn');
            const isRunning = btn.textContent.includes('Stop');
            
            try {
                const endpoint = isRunning ? '/api/scheduler/stop' : '/api/scheduler/start';
                const response = await fetch(endpoint, { method: 'POST' });
                const data = await response.json();
                
                if (data.success) {
                    location.reload();
                } else {
                    alert('Error: ' + data.message);
                }
            } catch (error) {
                alert('Error: ' + error.message);
            }
        }
        
        // Auto-refresh every 60 seconds
        setInterval(() => {
            location.reload();
        }, 60000);
    </script>
</body>
</html>
"""
    
    template_path = template_dir / "dashboard.html"
    if not template_path.exists():
        template_path.write_text(template_content)
        logger.info("Created dashboard HTML template")


def run_dashboard():
    """Run the Flask dashboard"""
    if not FLASK_AVAILABLE:
        print("Flask is not installed. Install with: pip install flask")
        return
    
    create_html_template()
    
    print(f"Starting dashboard on http://{DASHBOARD_CONFIG['host']}:{DASHBOARD_CONFIG['port']}")
    app.run(
        host=DASHBOARD_CONFIG["host"],
        port=DASHBOARD_CONFIG["port"],
        debug=DASHBOARD_CONFIG["debug"]
    )


if __name__ == "__main__":
    run_dashboard()
