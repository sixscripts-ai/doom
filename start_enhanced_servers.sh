#!/bin/bash

# REAPER Enhanced Server Startup Script
# Starts all enhanced services with proper error handling and monitoring

set -e  # Exit on any error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# Configuration
PROJECT_DIR="/workspace/project"
LOG_DIR="$PROJECT_DIR/logs"
PID_DIR="$PROJECT_DIR/pids"

# Create necessary directories
mkdir -p "$LOG_DIR" "$PID_DIR"

# Function to print colored output
print_status() {
    echo -e "${BLUE}[$(date '+%Y-%m-%d %H:%M:%S')]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[$(date '+%Y-%m-%d %H:%M:%S')] ✓${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[$(date '+%Y-%m-%d %H:%M:%S')] ⚠${NC} $1"
}

print_error() {
    echo -e "${RED}[$(date '+%Y-%m-%d %H:%M:%S')] ✗${NC} $1"
}

# Function to check if port is available
check_port() {
    local port=$1
    if netstat -tuln | grep -q ":$port "; then
        return 1  # Port is in use
    else
        return 0  # Port is available
    fi
}

# Function to wait for service to start
wait_for_service() {
    local port=$1
    local service_name=$2
    local max_attempts=30
    local attempt=1
    
    print_status "Waiting for $service_name to start on port $port..."
    
    while [ $attempt -le $max_attempts ]; do
        if netstat -tuln | grep -q ":$port "; then
            print_success "$service_name is running on port $port"
            return 0
        fi
        
        sleep 1
        attempt=$((attempt + 1))
    done
    
    print_error "$service_name failed to start on port $port after $max_attempts seconds"
    return 1
}

# Function to start a service
start_service() {
    local service_name=$1
    local script_path=$2
    local port=$3
    local log_file="$LOG_DIR/${service_name}.log"
    local pid_file="$PID_DIR/${service_name}.pid"
    
    print_status "Starting $service_name..."
    
    # Check if port is available
    if ! check_port $port; then
        print_warning "Port $port is already in use. Attempting to stop existing service..."
        pkill -f "$script_path" 2>/dev/null || true
        sleep 2
        
        if ! check_port $port; then
            print_error "Failed to free port $port for $service_name"
            return 1
        fi
    fi
    
    # Start the service
    cd "$PROJECT_DIR"
    nohup python3 "$script_path" > "$log_file" 2>&1 &
    local pid=$!
    echo $pid > "$pid_file"
    
    # Wait for service to start
    if wait_for_service $port "$service_name"; then
        print_success "$service_name started successfully (PID: $pid)"
        return 0
    else
        print_error "$service_name failed to start"
        return 1
    fi
}

# Function to install Python dependencies
install_dependencies() {
    print_status "Installing Python dependencies..."
    
    # Check if requirements.txt exists, if not create it
    if [ ! -f "$PROJECT_DIR/requirements.txt" ]; then
        cat > "$PROJECT_DIR/requirements.txt" << EOF
flask>=2.3.0
flask-cors>=4.0.0
websockets>=11.0.0
PyJWT>=2.8.0
werkzeug>=2.3.0
sqlite3
asyncio
pathlib
typing
EOF
    fi
    
    pip3 install -r "$PROJECT_DIR/requirements.txt" --quiet
    print_success "Dependencies installed"
}

# Function to initialize databases
initialize_databases() {
    print_status "Initializing databases..."
    
    cd "$PROJECT_DIR"
    python3 -c "
from api_server import init_database
from error_handler import error_manager
init_database()
print('Databases initialized successfully')
"
    
    print_success "Databases initialized"
}

# Function to test security tools
test_security_tools() {
    print_status "Testing security tools availability..."
    
    cd "$PROJECT_DIR"
    python3 -c "
from security_tools import security_tools
tools = security_tools.get_available_tools()
available = sum(tools.values())
total = len(tools)
print(f'Security tools available: {available}/{total}')
for tool, status in tools.items():
    status_icon = '✓' if status else '✗'
    print(f'  {status_icon} {tool}')
"
    
    print_success "Security tools tested"
}

# Function to cleanup old processes
cleanup_old_processes() {
    print_status "Cleaning up old processes..."
    
    # Kill any existing REAPER processes
    pkill -f "api_server.py" 2>/dev/null || true
    pkill -f "terminal_server_v2.py" 2>/dev/null || true
    pkill -f "server.py" 2>/dev/null || true
    
    # Clean up old PID files
    rm -f "$PID_DIR"/*.pid
    
    sleep 2
    print_success "Cleanup completed"
}

# Function to show service status
show_status() {
    echo
    print_status "Service Status:"
    echo "=================================="
    
    services=(
        "HTTP Server:12000"
        "API Server:5000"
        "Terminal Server:8765"
    )
    
    for service_info in "${services[@]}"; do
        IFS=':' read -r service_name port <<< "$service_info"
        if netstat -tuln | grep -q ":$port "; then
            print_success "$service_name is running on port $port"
        else
            print_error "$service_name is not running on port $port"
        fi
    done
    
    echo
    print_status "Access URLs:"
    echo "=================================="
    echo -e "${CYAN}Main Interface:${NC} http://localhost:12000/web-interface/"
    echo -e "${CYAN}Terminal:${NC} http://localhost:12000/web-interface/terminal.html"
    echo -e "${CYAN}Scripts Library:${NC} http://localhost:12000/scripts/"
    echo -e "${CYAN}API Endpoint:${NC} http://localhost:5000/api/"
    echo -e "${CYAN}WebSocket Terminal:${NC} ws://localhost:8765"
    echo
    
    # Show external access URLs if available
    if [ -n "$EXTERNAL_HOST" ]; then
        echo -e "${CYAN}External Access:${NC}"
        echo -e "  Main: https://$EXTERNAL_HOST/web-interface/"
        echo -e "  Terminal: wss://$EXTERNAL_HOST:8765"
        echo
    fi
}

# Function to create systemd service files (optional)
create_systemd_services() {
    if [ "$EUID" -eq 0 ] && command -v systemctl >/dev/null 2>&1; then
        print_status "Creating systemd service files..."
        
        cat > /etc/systemd/system/reaper-platform.service << EOF
[Unit]
Description=REAPER Cybersecurity Platform
After=network.target

[Service]
Type=forking
User=root
WorkingDirectory=$PROJECT_DIR
ExecStart=$PROJECT_DIR/start_enhanced_servers.sh
ExecStop=/bin/bash -c 'pkill -f "api_server.py|terminal_server_v2.py|server.py"'
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF
        
        systemctl daemon-reload
        print_success "Systemd service created. Use 'systemctl enable reaper-platform' to enable auto-start"
    fi
}

# Main execution
main() {
    echo
    echo -e "${CYAN}╔══════════════════════════════════════════════════════════════╗${NC}"
    echo -e "${CYAN}║${NC}                    ${GREEN}REAPER PLATFORM v2.1${NC}                    ${CYAN}║${NC}"
    echo -e "${CYAN}║${NC}              Enhanced Cybersecurity Platform              ${CYAN}║${NC}"
    echo -e "${CYAN}║${NC}                    Starting Services...                   ${CYAN}║${NC}"
    echo -e "${CYAN}╚══════════════════════════════════════════════════════════════╝${NC}"
    echo
    
    # Check if running as root for better permissions
    if [ "$EUID" -ne 0 ]; then
        print_warning "Not running as root. Some features may be limited."
    fi
    
    # Cleanup old processes
    cleanup_old_processes
    
    # Install dependencies
    install_dependencies
    
    # Initialize databases
    initialize_databases
    
    # Test security tools
    test_security_tools
    
    # Start services
    print_status "Starting REAPER services..."
    
    # Start HTTP Server (serves static files)
    if start_service "HTTP Server" "server.py" 12000; then
        sleep 1
    else
        print_error "Failed to start HTTP Server"
        exit 1
    fi
    
    # Start API Server (REST API with authentication)
    if start_service "API Server" "api_server.py" 5000; then
        sleep 1
    else
        print_error "Failed to start API Server"
        exit 1
    fi
    
    # Start Terminal Server (WebSocket terminal)
    if start_service "Terminal Server" "terminal_server_v2.py" 8765; then
        sleep 1
    else
        print_warning "Terminal Server failed to start, but continuing..."
    fi
    
    # Create systemd services if running as root
    create_systemd_services
    
    # Show final status
    show_status
    
    print_success "REAPER Platform started successfully!"
    echo
    print_status "Logs are available in: $LOG_DIR"
    print_status "Process IDs are stored in: $PID_DIR"
    echo
    print_status "To stop all services, run: pkill -f 'api_server.py|terminal_server_v2.py|server.py'"
    echo
    
    # Keep script running to monitor services
    if [ "${1:-}" = "--monitor" ]; then
        print_status "Monitoring mode enabled. Press Ctrl+C to stop monitoring."
        
        while true; do
            sleep 30
            
            # Check if services are still running
            for service_port in "12000" "5000" "8765"; do
                if ! netstat -tuln | grep -q ":$service_port "; then
                    print_warning "Service on port $service_port appears to be down"
                fi
            done
        done
    fi
}

# Handle script termination
cleanup_on_exit() {
    print_status "Shutting down services..."
    pkill -f "api_server.py" 2>/dev/null || true
    pkill -f "terminal_server_v2.py" 2>/dev/null || true
    pkill -f "server.py" 2>/dev/null || true
    print_success "Services stopped"
    exit 0
}

trap cleanup_on_exit SIGINT SIGTERM

# Run main function
main "$@"