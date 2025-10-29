#!/usr/bin/env python3
"""
REAPER Platform Test Suite
Test all major components and functionality
"""

import requests
import json
import time
import subprocess
import sys
from pathlib import Path

def test_http_server():
    """Test HTTP server"""
    try:
        response = requests.get('http://localhost:12000/', timeout=5)
        if response.status_code == 200:
            print("✓ HTTP Server: Running and accessible")
            return True
        else:
            print(f"✗ HTTP Server: Returned status {response.status_code}")
            return False
    except Exception as e:
        print(f"✗ HTTP Server: {e}")
        return False

def test_web_interface():
    """Test web interface"""
    try:
        response = requests.get('http://localhost:12000/web-interface/', timeout=5)
        if response.status_code == 200 and 'REAPER' in response.text:
            print("✓ Web Interface: Accessible and contains REAPER content")
            return True
        else:
            print(f"✗ Web Interface: Status {response.status_code}")
            return False
    except Exception as e:
        print(f"✗ Web Interface: {e}")
        return False

def test_scripts_library():
    """Test scripts library"""
    try:
        response = requests.get('http://localhost:12000/scripts/', timeout=5)
        if response.status_code == 200:
            print("✓ Scripts Library: Accessible")
            return True
        else:
            print(f"✗ Scripts Library: Status {response.status_code}")
            return False
    except Exception as e:
        print(f"✗ Scripts Library: {e}")
        return False

def test_api_server():
    """Test API server"""
    try:
        response = requests.get('http://localhost:5001/api/status', timeout=5)
        if response.status_code == 200:
            data = response.json()
            print(f"✓ API Server: Running (Status: {data.get('status', 'unknown')})")
            return True
        else:
            print(f"✗ API Server: Status {response.status_code}")
            return False
    except Exception as e:
        print(f"✗ API Server: {e}")
        return False

def test_script_execution():
    """Test script execution functionality"""
    try:
        from script_executor import executor
        
        # Test Python script execution
        result = executor.execute_script(
            "print('Hello from REAPER!')",
            'python',
            'test_script',
            timeout=5
        )
        
        if result['success'] and 'Hello from REAPER!' in result['stdout']:
            print("✓ Script Execution: Python scripts working")
            return True
        else:
            print(f"✗ Script Execution: {result.get('error', 'Unknown error')}")
            return False
    except Exception as e:
        print(f"✗ Script Execution: {e}")
        return False

def test_security_tools():
    """Test security tools integration"""
    try:
        from security_tools import security_tools
        
        tools = security_tools.get_available_tools()
        available_count = sum(tools.values())
        total_count = len(tools)
        
        if available_count >= 7:  # Most tools should be available
            print(f"✓ Security Tools: {available_count}/{total_count} tools available")
            return True
        else:
            print(f"✗ Security Tools: Only {available_count}/{total_count} tools available")
            return False
    except Exception as e:
        print(f"✗ Security Tools: {e}")
        return False

def test_database():
    """Test database functionality"""
    try:
        from api_server import init_database
        import sqlite3
        
        # Initialize database
        init_database()
        
        # Test connection
        conn = sqlite3.connect('/workspace/project/reaper.db')
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = cursor.fetchall()
        conn.close()
        
        if len(tables) >= 4:  # Should have users, sessions, executions, files tables
            print(f"✓ Database: Initialized with {len(tables)} tables")
            return True
        else:
            print(f"✗ Database: Only {len(tables)} tables found")
            return False
    except Exception as e:
        print(f"✗ Database: {e}")
        return False

def test_error_handling():
    """Test error handling system"""
    try:
        from error_handler import error_manager
        
        # Test error logging
        try:
            raise ValueError("Test error for validation")
        except Exception as e:
            error_id = error_manager.log_error(e, {'test': True})
            
        if error_id:
            print("✓ Error Handling: Error logging working")
            return True
        else:
            print("✗ Error Handling: Failed to log error")
            return False
    except Exception as e:
        print(f"✗ Error Handling: {e}")
        return False

def test_input_validation():
    """Test input validation"""
    try:
        from input_validator import validator
        
        # Test email validation
        result = validator.validate_email('test@example.com')
        
        if result['valid']:
            print("✓ Input Validation: Email validation working")
            return True
        else:
            print("✗ Input Validation: Email validation failed")
            return False
    except Exception as e:
        print(f"✗ Input Validation: {e}")
        return False

def test_performance_optimization():
    """Test performance optimization"""
    try:
        from performance_optimizer import cache_manager
        
        # Test caching
        cache_manager.set('test_key', 'test_value', ttl=60)
        cached_value = cache_manager.get('test_key')
        
        if cached_value == 'test_value':
            print("✓ Performance Optimization: Caching working")
            return True
        else:
            print("✗ Performance Optimization: Caching failed")
            return False
    except Exception as e:
        print(f"✗ Performance Optimization: {e}")
        return False

def main():
    """Run all tests"""
    print("=" * 60)
    print("REAPER PLATFORM TEST SUITE")
    print("=" * 60)
    print()
    
    tests = [
        ("HTTP Server", test_http_server),
        ("Web Interface", test_web_interface),
        ("Scripts Library", test_scripts_library),
        ("API Server", test_api_server),
        ("Script Execution", test_script_execution),
        ("Security Tools", test_security_tools),
        ("Database", test_database),
        ("Error Handling", test_error_handling),
        ("Input Validation", test_input_validation),
        ("Performance Optimization", test_performance_optimization)
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        print(f"Testing {test_name}...")
        if test_func():
            passed += 1
        print()
    
    print("=" * 60)
    print(f"TEST RESULTS: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 ALL TESTS PASSED! REAPER Platform is fully functional.")
        return 0
    elif passed >= total * 0.8:
        print("⚠️  Most tests passed. Platform is mostly functional.")
        return 0
    else:
        print("❌ Multiple tests failed. Platform needs attention.")
        return 1

if __name__ == "__main__":
    sys.exit(main())