#!/bin/bash
# Script Name: system_info.sh
# Description: Displays comprehensive system information
# Author: OKReaper Repository
# Version: 1.0
# Date: 2025-10-02
# Dependencies: None (uses standard Unix tools)
# Usage: ./system_info.sh

echo "=== System Information ==="
echo "Hostname: $(hostname)"
echo "Operating System: $(uname -s)"
echo "Kernel Version: $(uname -r)"
echo "Architecture: $(uname -m)"
echo "Uptime: $(uptime)"
echo "Current User: $(whoami)"
echo "Current Directory: $(pwd)"
echo "Date/Time: $(date)"

echo -e "\n=== Memory Information ==="
if command -v free >/dev/null 2>&1; then
    free -h
else
    echo "Memory information not available (free command not found)"
fi

echo -e "\n=== Disk Usage ==="
df -h

echo -e "\n=== Network Interfaces ==="
if command -v ip >/dev/null 2>&1; then
    ip addr show
elif command -v ifconfig >/dev/null 2>&1; then
    ifconfig
else
    echo "Network interface information not available"
fi