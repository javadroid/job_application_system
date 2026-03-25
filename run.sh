#!/bin/bash
# Runner script for the Automated Job Application System

cd "$(dirname "$0")"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

print_banner() {
    echo -e "${BLUE}"
    echo "╔════════════════════════════════════════════════════════════════╗"
    echo "║                                                                ║"
    echo "║         🤖 AUTOMATED JOB APPLICATION SYSTEM 🤖                ║"
    echo "║                                                                ║"
    echo "║  For: Emmanuel Ochigbo - Backend Developer                    ║"
    echo "║                                                                ║"
    echo "╚════════════════════════════════════════════════════════════════╝"
    echo -e "${NC}"
}

show_menu() {
    echo ""
    echo "Select an option:"
    echo ""
    echo "  1) 🔍 Run job search once"
    echo "  2) ⏰ Start hourly scheduler"
    echo "  3) 📊 View statistics"
    echo "  4) 📋 View recent applications"
    echo "  5) 🌐 Start web dashboard"
    echo "  6) 🔧 Setup/Configure"
    echo "  7) 📝 View logs"
    echo "  0) ❌ Exit"
    echo ""
}

run_search() {
    echo -e "${GREEN}Running job search...${NC}"
    python3 main.py --run-once
    echo ""
    read -p "Press Enter to continue..."
}

start_scheduler() {
    echo -e "${GREEN}Starting scheduler...${NC}"
    echo -e "${YELLOW}Press Ctrl+C to stop${NC}"
    echo ""
    python3 main.py --start-scheduler
}

view_stats() {
    echo -e "${GREEN}Viewing statistics...${NC}"
    python3 main.py --stats
    echo ""
    read -p "Press Enter to continue..."
}

view_recent() {
    echo -e "${GREEN}Viewing recent applications...${NC}"
    python3 main.py --recent 20
    echo ""
    read -p "Press Enter to continue..."
}

start_dashboard() {
    echo -e "${GREEN}Starting web dashboard...${NC}"
    echo -e "${YELLOW}Open http://localhost:5000 in your browser${NC}"
    echo -e "${YELLOW}Press Ctrl+C to stop${NC}"
    echo ""
    python3 dashboard/app.py
}

run_setup() {
    echo -e "${GREEN}Running setup...${NC}"
    python3 setup.py
    echo ""
    read -p "Press Enter to continue..."
}

view_logs() {
    echo ""
    echo "Select log to view:"
    echo "  1) Main log"
    echo "  2) Error log"
    echo "  3) Back"
    echo ""
    read -p "Enter choice: " log_choice
    
    case $log_choice in
        1)
            if [ -f "logs/job_application_system.log" ]; then
                tail -n 50 logs/job_application_system.log
            else
                echo -e "${RED}Log file not found${NC}"
            fi
            ;;
        2)
            if [ -f "logs/job_application_system_errors.log" ]; then
                tail -n 50 logs/job_application_system_errors.log
            else
                echo -e "${RED}Log file not found${NC}"
            fi
            ;;
        3)
            return
            ;;
        *)
            echo -e "${RED}Invalid choice${NC}"
            ;;
    esac
    
    echo ""
    read -p "Press Enter to continue..."
}

# Main loop
while true; do
    clear
    print_banner
    show_menu
    
    read -p "Enter your choice: " choice
    
    case $choice in
        1)
            run_search
            ;;
        2)
            start_scheduler
            ;;
        3)
            view_stats
            ;;
        4)
            view_recent
            ;;
        5)
            start_dashboard
            ;;
        6)
            run_setup
            ;;
        7)
            view_logs
            ;;
        0)
            echo -e "${GREEN}Goodbye! 👋${NC}"
            exit 0
            ;;
        *)
            echo -e "${RED}Invalid choice. Please try again.${NC}"
            sleep 2
            ;;
    esac
done
