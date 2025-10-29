#!/usr/bin/env python3
"""
REAPER Error Handling System
Comprehensive error handling, logging, and monitoring
"""

import logging
import traceback
import json
import time
import os
from typing import Dict, Any, Optional, List
from pathlib import Path
from functools import wraps
import sqlite3
from datetime import datetime, timedelta

class ErrorHandler:
    def __init__(self):
        self.setup_logging()
        self.error_db_path = '/workspace/project/errors.db'
        self.setup_error_database()
        self.error_counts = {}
        self.rate_limits = {}
    
    def setup_logging(self):
        """Setup comprehensive logging"""
        log_dir = Path('/workspace/project/logs')
        log_dir.mkdir(exist_ok=True)
        
        # Main application logger
        self.logger = logging.getLogger('reaper')
        self.logger.setLevel(logging.DEBUG)
        
        # File handler for all logs
        file_handler = logging.FileHandler(log_dir / 'reaper.log')
        file_handler.setLevel(logging.DEBUG)
        
        # Error file handler
        error_handler = logging.FileHandler(log_dir / 'errors.log')
        error_handler.setLevel(logging.ERROR)
        
        # Console handler
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        
        # Formatter
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s'
        )
        
        file_handler.setFormatter(formatter)
        error_handler.setFormatter(formatter)
        console_handler.setFormatter(formatter)
        
        self.logger.addHandler(file_handler)
        self.logger.addHandler(error_handler)
        self.logger.addHandler(console_handler)
        
        # Security logger
        self.security_logger = logging.getLogger('reaper.security')
        security_handler = logging.FileHandler(log_dir / 'security.log')
        security_handler.setFormatter(formatter)
        self.security_logger.addHandler(security_handler)
        self.security_logger.setLevel(logging.WARNING)
    
    def setup_error_database(self):
        """Setup error tracking database"""
        conn = sqlite3.connect(self.error_db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS errors (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                error_type TEXT NOT NULL,
                error_message TEXT NOT NULL,
                stack_trace TEXT,
                user_id INTEGER,
                request_path TEXT,
                user_agent TEXT,
                ip_address TEXT,
                severity TEXT DEFAULT 'ERROR',
                resolved BOOLEAN DEFAULT FALSE,
                metadata TEXT
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS error_stats (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date DATE NOT NULL,
                error_type TEXT NOT NULL,
                count INTEGER DEFAULT 1,
                UNIQUE(date, error_type)
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def log_error(self, error: Exception, context: Dict[str, Any] = None, 
                  severity: str = 'ERROR', user_id: int = None) -> str:
        """Log error with full context"""
        error_id = f"ERR_{int(time.time())}_{id(error)}"
        
        error_data = {
            'error_id': error_id,
            'error_type': type(error).__name__,
            'error_message': str(error),
            'stack_trace': traceback.format_exc(),
            'timestamp': time.time(),
            'severity': severity,
            'context': context or {}
        }
        
        # Log to file
        self.logger.error(f"Error {error_id}: {error_data['error_message']}", 
                         extra={'error_data': error_data})
        
        # Store in database
        try:
            conn = sqlite3.connect(self.error_db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO errors (error_type, error_message, stack_trace, user_id, 
                                  request_path, user_agent, ip_address, severity, metadata)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                error_data['error_type'],
                error_data['error_message'],
                error_data['stack_trace'],
                user_id,
                context.get('request_path') if context else None,
                context.get('user_agent') if context else None,
                context.get('ip_address') if context else None,
                severity,
                json.dumps(context) if context else None
            ))
            
            # Update error statistics
            today = datetime.now().date()
            cursor.execute('''
                INSERT OR REPLACE INTO error_stats (date, error_type, count)
                VALUES (?, ?, COALESCE((SELECT count FROM error_stats WHERE date = ? AND error_type = ?), 0) + 1)
            ''', (today, error_data['error_type'], today, error_data['error_type']))
            
            conn.commit()
            conn.close()
            
        except Exception as db_error:
            self.logger.critical(f"Failed to store error in database: {db_error}")
        
        return error_id
    
    def log_security_event(self, event_type: str, message: str, 
                          context: Dict[str, Any] = None, severity: str = 'WARNING'):
        """Log security-related events"""
        security_data = {
            'event_type': event_type,
            'message': message,
            'timestamp': time.time(),
            'severity': severity,
            'context': context or {}
        }
        
        self.security_logger.log(
            getattr(logging, severity),
            f"Security Event [{event_type}]: {message}",
            extra={'security_data': security_data}
        )
        
        # Store critical security events in error database
        if severity in ['ERROR', 'CRITICAL']:
            try:
                conn = sqlite3.connect(self.error_db_path)
                cursor = conn.cursor()
                
                cursor.execute('''
                    INSERT INTO errors (error_type, error_message, user_id, 
                                      request_path, ip_address, severity, metadata)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', (
                    f"SECURITY_{event_type}",
                    message,
                    context.get('user_id') if context else None,
                    context.get('request_path') if context else None,
                    context.get('ip_address') if context else None,
                    severity,
                    json.dumps(context) if context else None
                ))
                
                conn.commit()
                conn.close()
                
            except Exception as db_error:
                self.logger.critical(f"Failed to store security event: {db_error}")
    
    def handle_rate_limit(self, identifier: str, limit: int = 100, 
                         window: int = 3600) -> bool:
        """Check and enforce rate limits"""
        current_time = time.time()
        
        if identifier not in self.rate_limits:
            self.rate_limits[identifier] = []
        
        # Clean old entries
        self.rate_limits[identifier] = [
            timestamp for timestamp in self.rate_limits[identifier]
            if current_time - timestamp < window
        ]
        
        # Check limit
        if len(self.rate_limits[identifier]) >= limit:
            self.log_security_event(
                'RATE_LIMIT_EXCEEDED',
                f"Rate limit exceeded for {identifier}",
                {'identifier': identifier, 'limit': limit, 'window': window},
                'WARNING'
            )
            return False
        
        # Add current request
        self.rate_limits[identifier].append(current_time)
        return True
    
    def get_error_stats(self, days: int = 7) -> Dict[str, Any]:
        """Get error statistics"""
        try:
            conn = sqlite3.connect(self.error_db_path)
            cursor = conn.cursor()
            
            # Get error counts by type
            cursor.execute('''
                SELECT error_type, COUNT(*) as count
                FROM errors 
                WHERE timestamp > datetime('now', '-{} days')
                GROUP BY error_type
                ORDER BY count DESC
            '''.format(days))
            
            error_types = [{'type': row[0], 'count': row[1]} for row in cursor.fetchall()]
            
            # Get daily error counts
            cursor.execute('''
                SELECT DATE(timestamp) as date, COUNT(*) as count
                FROM errors 
                WHERE timestamp > datetime('now', '-{} days')
                GROUP BY DATE(timestamp)
                ORDER BY date
            '''.format(days))
            
            daily_counts = [{'date': row[0], 'count': row[1]} for row in cursor.fetchall()]
            
            # Get severity distribution
            cursor.execute('''
                SELECT severity, COUNT(*) as count
                FROM errors 
                WHERE timestamp > datetime('now', '-{} days')
                GROUP BY severity
            '''.format(days))
            
            severity_dist = [{'severity': row[0], 'count': row[1]} for row in cursor.fetchall()]
            
            conn.close()
            
            return {
                'period_days': days,
                'error_types': error_types,
                'daily_counts': daily_counts,
                'severity_distribution': severity_dist,
                'total_errors': sum(item['count'] for item in error_types)
            }
            
        except Exception as e:
            self.logger.error(f"Failed to get error stats: {e}")
            return {'error': 'Failed to retrieve error statistics'}
    
    def get_recent_errors(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Get recent errors"""
        try:
            conn = sqlite3.connect(self.error_db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT * FROM errors 
                ORDER BY timestamp DESC 
                LIMIT ?
            ''', (limit,))
            
            errors = [dict(row) for row in cursor.fetchall()]
            conn.close()
            
            return errors
            
        except Exception as e:
            self.logger.error(f"Failed to get recent errors: {e}")
            return []
    
    def mark_error_resolved(self, error_id: int) -> bool:
        """Mark an error as resolved"""
        try:
            conn = sqlite3.connect(self.error_db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                UPDATE errors SET resolved = TRUE 
                WHERE id = ?
            ''', (error_id,))
            
            conn.commit()
            conn.close()
            
            return cursor.rowcount > 0
            
        except Exception as e:
            self.logger.error(f"Failed to mark error as resolved: {e}")
            return False
    
    def cleanup_old_errors(self, days: int = 30):
        """Clean up old error records"""
        try:
            conn = sqlite3.connect(self.error_db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                DELETE FROM errors 
                WHERE timestamp < datetime('now', '-{} days')
                AND resolved = TRUE
            '''.format(days))
            
            deleted_count = cursor.rowcount
            
            cursor.execute('''
                DELETE FROM error_stats 
                WHERE date < date('now', '-{} days')
            '''.format(days))
            
            conn.commit()
            conn.close()
            
            self.logger.info(f"Cleaned up {deleted_count} old error records")
            
        except Exception as e:
            self.logger.error(f"Failed to cleanup old errors: {e}")

def error_handler(severity: str = 'ERROR', reraise: bool = False):
    """Decorator for automatic error handling"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                error_id = error_manager.log_error(
                    e, 
                    context={
                        'function': func.__name__,
                        'args': str(args)[:200],  # Limit size
                        'kwargs': str(kwargs)[:200]
                    },
                    severity=severity
                )
                
                if reraise:
                    raise
                
                return {'error': str(e), 'error_id': error_id}
        
        return wrapper
    return decorator

def validate_input(validation_rules: Dict[str, Any]):
    """Decorator for input validation"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            # Validate arguments based on rules
            for param, rules in validation_rules.items():
                if param in kwargs:
                    value = kwargs[param]
                    
                    # Type validation
                    if 'type' in rules and not isinstance(value, rules['type']):
                        raise ValueError(f"Parameter {param} must be of type {rules['type'].__name__}")
                    
                    # Length validation
                    if 'max_length' in rules and len(str(value)) > rules['max_length']:
                        raise ValueError(f"Parameter {param} exceeds maximum length of {rules['max_length']}")
                    
                    # Pattern validation
                    if 'pattern' in rules:
                        import re
                        if not re.match(rules['pattern'], str(value)):
                            raise ValueError(f"Parameter {param} does not match required pattern")
                    
                    # Custom validation
                    if 'validator' in rules and not rules['validator'](value):
                        raise ValueError(f"Parameter {param} failed custom validation")
            
            return func(*args, **kwargs)
        
        return wrapper
    return decorator

# Global error manager instance
error_manager = ErrorHandler()

if __name__ == "__main__":
    # Test error handling
    try:
        raise ValueError("Test error for demonstration")
    except Exception as e:
        error_id = error_manager.log_error(e, {'test': True})
        print(f"Logged error with ID: {error_id}")
    
    # Test security logging
    error_manager.log_security_event(
        'TEST_EVENT',
        'This is a test security event',
        {'source': 'test_script'}
    )
    
    # Get error stats
    stats = error_manager.get_error_stats(1)
    print("Error statistics:", json.dumps(stats, indent=2))