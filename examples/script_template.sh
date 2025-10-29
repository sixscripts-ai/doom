#!/bin/bash
# Script Name: script_template.sh
# Description: Template for creating new bash scripts
# Author: OKReaper Repository
# Version: 1.0
# Date: 2025-10-02
# Dependencies: bash 4.0+
# Usage: ./script_template.sh [options] [arguments]

# Set strict error handling
set -euo pipefail

# Global variables
SCRIPT_NAME=$(basename "$0")
SCRIPT_DIR=$(dirname "$0")
VERSION="1.0"
VERBOSE=false
DRY_RUN=false

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Logging functions
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1" >&2
}

log_verbose() {
    if [[ "$VERBOSE" == true ]]; then
        echo -e "${BLUE}[VERBOSE]${NC} $1"
    fi
}

# Help function
show_help() {
    cat << EOF
$SCRIPT_NAME - Template for bash scripts

USAGE:
    $SCRIPT_NAME [OPTIONS] [ARGUMENTS]

OPTIONS:
    -h, --help      Show this help message
    -v, --verbose   Enable verbose output
    -n, --dry-run   Show what would be done without executing
    --version       Show version information

EXAMPLES:
    $SCRIPT_NAME --help
    $SCRIPT_NAME --verbose argument1 argument2
    $SCRIPT_NAME --dry-run

EOF
}

# Version function
show_version() {
    echo "$SCRIPT_NAME version $VERSION"
}

# Cleanup function (called on script exit)
cleanup() {
    local exit_code=$?
    log_verbose "Cleaning up..."
    # Add cleanup code here
    exit $exit_code
}

# Set trap for cleanup
trap cleanup EXIT

# Validation function
validate_requirements() {
    log_verbose "Validating requirements..."
    
    # Check if required commands exist
    local required_commands=("grep" "awk" "sed")
    for cmd in "${required_commands[@]}"; do
        if ! command -v "$cmd" >/dev/null 2>&1; then
            log_error "Required command '$cmd' not found"
            exit 1
        fi
    done
    
    # Add other validation checks here
    log_verbose "Requirements validation passed"
}

# Main function
main() {
    log_info "Starting $SCRIPT_NAME"
    
    # Validate requirements
    validate_requirements
    
    # Process arguments (remaining after option parsing)
    if [[ $# -eq 0 ]]; then
        log_warning "No arguments provided"
        show_help
        exit 1
    fi
    
    # Main script logic goes here
    for arg in "$@"; do
        log_info "Processing argument: $arg"
        
        if [[ "$DRY_RUN" == true ]]; then
            log_info "DRY RUN: Would process $arg"
        else
            # Actual processing code here
            log_success "Processed $arg"
        fi
    done
    
    log_success "$SCRIPT_NAME completed successfully"
}

# Parse command line options
while [[ $# -gt 0 ]]; do
    case $1 in
        -h|--help)
            show_help
            exit 0
            ;;
        --version)
            show_version
            exit 0
            ;;
        -v|--verbose)
            VERBOSE=true
            shift
            ;;
        -n|--dry-run)
            DRY_RUN=true
            shift
            ;;
        --)
            shift
            break
            ;;
        -*)
            log_error "Unknown option: $1"
            show_help
            exit 1
            ;;
        *)
            break
            ;;
    esac
done

# Call main function with remaining arguments
main "$@"