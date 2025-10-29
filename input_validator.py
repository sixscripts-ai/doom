#!/usr/bin/env python3
"""
REAPER Input Validation and Sanitization
Comprehensive input validation, sanitization, and security checks
"""

import re
import html
import urllib.parse
import ipaddress
import json
from typing import Any, Dict, List, Optional, Union, Callable
import hashlib
import base64
from pathlib import Path

class InputValidator:
    def __init__(self):
        self.setup_patterns()
        self.setup_blacklists()
    
    def setup_patterns(self):
        """Setup validation patterns"""
        self.patterns = {
            'email': re.compile(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'),
            'username': re.compile(r'^[a-zA-Z0-9_-]{3,20}$'),
            'password': re.compile(r'^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)[a-zA-Z\d@$!%*?&]{8,}$'),
            'ip_address': re.compile(r'^(?:(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.){3}(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)$'),
            'domain': re.compile(r'^(?:[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?\.)*[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?$'),
            'port': re.compile(r'^([1-9][0-9]{0,3}|[1-5][0-9]{4}|6[0-4][0-9]{3}|65[0-4][0-9]{2}|655[0-2][0-9]|6553[0-5])$'),
            'filename': re.compile(r'^[a-zA-Z0-9._-]+$'),
            'script_name': re.compile(r'^[a-zA-Z0-9_-]+\.(py|sh|js|pl)$'),
            'hex_string': re.compile(r'^[a-fA-F0-9]+$'),
            'base64': re.compile(r'^[A-Za-z0-9+/]*={0,2}$'),
            'url': re.compile(r'^https?://(?:[-\w.])+(?:[:\d]+)?(?:/(?:[\w/_.])*(?:\?(?:[\w&=%.])*)?(?:#(?:\w*))?)?$')
        }
    
    def setup_blacklists(self):
        """Setup security blacklists"""
        self.sql_injection_patterns = [
            r'(\b(SELECT|INSERT|UPDATE|DELETE|DROP|CREATE|ALTER|EXEC|UNION)\b)',
            r'(--|#|/\*|\*/)',
            r'(\bOR\b.*=.*\bOR\b)',
            r'(\bAND\b.*=.*\bAND\b)',
            r'(\'.*\'|".*")',
            r'(\bxp_cmdshell\b|\bsp_executesql\b)'
        ]
        
        self.xss_patterns = [
            r'<script[^>]*>.*?</script>',
            r'javascript:',
            r'on\w+\s*=',
            r'<iframe[^>]*>.*?</iframe>',
            r'<object[^>]*>.*?</object>',
            r'<embed[^>]*>.*?</embed>',
            r'<link[^>]*>',
            r'<meta[^>]*>'
        ]
        
        self.command_injection_patterns = [
            r'[;&|`$(){}[\]<>]',
            r'\b(rm|del|format|fdisk|mkfs)\b',
            r'\b(sudo|su|chmod|chown)\b',
            r'\b(wget|curl|nc|netcat)\b.*[;&|]',
            r'\b(python|perl|ruby|php|bash|sh)\b.*-c',
            r'(\\|/)(bin|usr|etc|var|tmp)/'
        ]
        
        self.path_traversal_patterns = [
            r'\.\./|\.\.\\'
            r'%2e%2e%2f|%2e%2e%5c',
            r'\.\.%2f|\.\.%5c',
            r'%252e%252e%252f|%252e%252e%255c'
        ]
        
        self.dangerous_extensions = {
            '.exe', '.bat', '.cmd', '.com', '.pif', '.scr', '.vbs', '.js',
            '.jar', '.app', '.deb', '.pkg', '.dmg', '.iso', '.msi'
        }
        
        self.sensitive_files = {
            '/etc/passwd', '/etc/shadow', '/etc/hosts', '/proc/version',
            'web.config', '.htaccess', '.env', 'config.php', 'wp-config.php'
        }
    
    def validate_email(self, email: str) -> Dict[str, Any]:
        """Validate email address"""
        if not email or len(email) > 254:
            return {'valid': False, 'error': 'Invalid email length'}
        
        if not self.patterns['email'].match(email):
            return {'valid': False, 'error': 'Invalid email format'}
        
        return {'valid': True, 'sanitized': email.lower().strip()}
    
    def validate_username(self, username: str) -> Dict[str, Any]:
        """Validate username"""
        if not username:
            return {'valid': False, 'error': 'Username required'}
        
        if not self.patterns['username'].match(username):
            return {'valid': False, 'error': 'Username must be 3-20 characters, alphanumeric, underscore, or dash only'}
        
        # Check for reserved usernames
        reserved = {'admin', 'root', 'administrator', 'system', 'test', 'guest'}
        if username.lower() in reserved:
            return {'valid': False, 'error': 'Username is reserved'}
        
        return {'valid': True, 'sanitized': username.lower().strip()}
    
    def validate_password(self, password: str) -> Dict[str, Any]:
        """Validate password strength"""
        if not password:
            return {'valid': False, 'error': 'Password required'}
        
        if len(password) < 8:
            return {'valid': False, 'error': 'Password must be at least 8 characters'}
        
        if len(password) > 128:
            return {'valid': False, 'error': 'Password too long'}
        
        # Check complexity
        has_lower = any(c.islower() for c in password)
        has_upper = any(c.isupper() for c in password)
        has_digit = any(c.isdigit() for c in password)
        has_special = any(c in '@$!%*?&' for c in password)
        
        if not (has_lower and has_upper and has_digit):
            return {'valid': False, 'error': 'Password must contain uppercase, lowercase, and digit'}
        
        # Check for common passwords
        common_passwords = {
            'password', '123456', 'password123', 'admin', 'qwerty',
            'letmein', 'welcome', 'monkey', '1234567890'
        }
        if password.lower() in common_passwords:
            return {'valid': False, 'error': 'Password is too common'}
        
        return {'valid': True, 'strength': 'strong' if has_special else 'medium'}
    
    def validate_ip_address(self, ip: str) -> Dict[str, Any]:
        """Validate IP address"""
        if not ip:
            return {'valid': False, 'error': 'IP address required'}
        
        try:
            ip_obj = ipaddress.ip_address(ip)
            
            # Check for private/reserved addresses
            if ip_obj.is_private:
                return {'valid': True, 'sanitized': str(ip_obj), 'type': 'private'}
            elif ip_obj.is_loopback:
                return {'valid': True, 'sanitized': str(ip_obj), 'type': 'loopback'}
            elif ip_obj.is_multicast:
                return {'valid': False, 'error': 'Multicast addresses not allowed'}
            else:
                return {'valid': True, 'sanitized': str(ip_obj), 'type': 'public'}
                
        except ValueError:
            return {'valid': False, 'error': 'Invalid IP address format'}
    
    def validate_domain(self, domain: str) -> Dict[str, Any]:
        """Validate domain name"""
        if not domain:
            return {'valid': False, 'error': 'Domain required'}
        
        domain = domain.lower().strip()
        
        if len(domain) > 253:
            return {'valid': False, 'error': 'Domain name too long'}
        
        if not self.patterns['domain'].match(domain):
            return {'valid': False, 'error': 'Invalid domain format'}
        
        # Check for suspicious domains
        suspicious_tlds = {'.tk', '.ml', '.ga', '.cf'}
        if any(domain.endswith(tld) for tld in suspicious_tlds):
            return {'valid': True, 'sanitized': domain, 'warning': 'Suspicious TLD'}
        
        return {'valid': True, 'sanitized': domain}
    
    def validate_port(self, port: Union[str, int]) -> Dict[str, Any]:
        """Validate port number"""
        try:
            port_num = int(port)
            
            if port_num < 1 or port_num > 65535:
                return {'valid': False, 'error': 'Port must be between 1 and 65535'}
            
            # Check for well-known ports
            well_known = {21, 22, 23, 25, 53, 80, 110, 143, 443, 993, 995}
            if port_num in well_known:
                return {'valid': True, 'sanitized': port_num, 'type': 'well-known'}
            elif port_num < 1024:
                return {'valid': True, 'sanitized': port_num, 'type': 'system'}
            else:
                return {'valid': True, 'sanitized': port_num, 'type': 'user'}
                
        except ValueError:
            return {'valid': False, 'error': 'Invalid port number'}
    
    def validate_filename(self, filename: str) -> Dict[str, Any]:
        """Validate filename"""
        if not filename:
            return {'valid': False, 'error': 'Filename required'}
        
        # Check length
        if len(filename) > 255:
            return {'valid': False, 'error': 'Filename too long'}
        
        # Check for path traversal
        if any(pattern in filename for pattern in ['../', '..\\', '%2e%2e']):
            return {'valid': False, 'error': 'Path traversal detected'}
        
        # Check for dangerous extensions
        file_ext = Path(filename).suffix.lower()
        if file_ext in self.dangerous_extensions:
            return {'valid': False, 'error': f'Dangerous file extension: {file_ext}'}
        
        # Check for sensitive files
        if filename.lower() in self.sensitive_files:
            return {'valid': False, 'error': 'Access to sensitive file denied'}
        
        # Sanitize filename
        sanitized = re.sub(r'[^\w\-_\.]', '_', filename)
        
        return {'valid': True, 'sanitized': sanitized}
    
    def validate_script_content(self, content: str, script_type: str = 'python') -> Dict[str, Any]:
        """Validate script content for security issues"""
        if not content:
            return {'valid': False, 'error': 'Script content required'}
        
        if len(content) > 1024 * 1024:  # 1MB limit
            return {'valid': False, 'error': 'Script content too large'}
        
        warnings = []
        errors = []
        
        # Check for command injection patterns
        for pattern in self.command_injection_patterns:
            if re.search(pattern, content, re.IGNORECASE):
                errors.append(f'Potential command injection detected: {pattern}')
        
        # Check for dangerous imports/functions
        dangerous_patterns = {
            'python': [
                r'import\s+os\s*;.*system',
                r'subprocess\.(call|run|Popen)',
                r'eval\s*\(',
                r'exec\s*\(',
                r'__import__\s*\(',
                r'open\s*\([^)]*["\'][rwa]'
            ],
            'bash': [
                r'\brm\s+-rf\b',
                r'\bsudo\b',
                r'\bsu\s+-\b',
                r'>\s*/dev/null\s*2>&1',
                r'\bcurl\b.*\|\s*bash',
                r'\bwget\b.*\|\s*sh'
            ]
        }
        
        if script_type in dangerous_patterns:
            for pattern in dangerous_patterns[script_type]:
                if re.search(pattern, content, re.IGNORECASE):
                    warnings.append(f'Potentially dangerous operation: {pattern}')
        
        # Check for hardcoded credentials
        cred_patterns = [
            r'password\s*=\s*["\'][^"\']+["\']',
            r'api_key\s*=\s*["\'][^"\']+["\']',
            r'secret\s*=\s*["\'][^"\']+["\']',
            r'token\s*=\s*["\'][^"\']+["\']'
        ]
        
        for pattern in cred_patterns:
            if re.search(pattern, content, re.IGNORECASE):
                warnings.append('Potential hardcoded credentials detected')
                break
        
        if errors:
            return {'valid': False, 'errors': errors, 'warnings': warnings}
        
        return {'valid': True, 'warnings': warnings}
    
    def sanitize_html(self, html_content: str) -> str:
        """Sanitize HTML content"""
        if not html_content:
            return ''
        
        # Remove script tags and their content
        html_content = re.sub(r'<script[^>]*>.*?</script>', '', html_content, flags=re.IGNORECASE | re.DOTALL)
        
        # Remove dangerous attributes
        html_content = re.sub(r'\son\w+\s*=\s*["\'][^"\']*["\']', '', html_content, flags=re.IGNORECASE)
        
        # Remove javascript: URLs
        html_content = re.sub(r'javascript:[^"\']*', '', html_content, flags=re.IGNORECASE)
        
        # Escape remaining HTML
        return html.escape(html_content)
    
    def sanitize_sql(self, sql_input: str) -> str:
        """Sanitize SQL input"""
        if not sql_input:
            return ''
        
        # Remove SQL comments
        sql_input = re.sub(r'--.*$', '', sql_input, flags=re.MULTILINE)
        sql_input = re.sub(r'/\*.*?\*/', '', sql_input, flags=re.DOTALL)
        
        # Escape single quotes
        sql_input = sql_input.replace("'", "''")
        
        return sql_input
    
    def check_sql_injection(self, input_string: str) -> Dict[str, Any]:
        """Check for SQL injection patterns"""
        if not input_string:
            return {'safe': True}
        
        detected_patterns = []
        
        for pattern in self.sql_injection_patterns:
            if re.search(pattern, input_string, re.IGNORECASE):
                detected_patterns.append(pattern)
        
        if detected_patterns:
            return {
                'safe': False,
                'threat': 'SQL Injection',
                'patterns': detected_patterns
            }
        
        return {'safe': True}
    
    def check_xss(self, input_string: str) -> Dict[str, Any]:
        """Check for XSS patterns"""
        if not input_string:
            return {'safe': True}
        
        detected_patterns = []
        
        for pattern in self.xss_patterns:
            if re.search(pattern, input_string, re.IGNORECASE):
                detected_patterns.append(pattern)
        
        if detected_patterns:
            return {
                'safe': False,
                'threat': 'Cross-Site Scripting (XSS)',
                'patterns': detected_patterns
            }
        
        return {'safe': True}
    
    def validate_json(self, json_string: str, max_size: int = 1024*1024) -> Dict[str, Any]:
        """Validate JSON input"""
        if not json_string:
            return {'valid': False, 'error': 'JSON required'}
        
        if len(json_string) > max_size:
            return {'valid': False, 'error': 'JSON too large'}
        
        try:
            parsed = json.loads(json_string)
            return {'valid': True, 'parsed': parsed}
        except json.JSONDecodeError as e:
            return {'valid': False, 'error': f'Invalid JSON: {str(e)}'}
    
    def validate_url(self, url: str) -> Dict[str, Any]:
        """Validate URL"""
        if not url:
            return {'valid': False, 'error': 'URL required'}
        
        if len(url) > 2048:
            return {'valid': False, 'error': 'URL too long'}
        
        if not self.patterns['url'].match(url):
            return {'valid': False, 'error': 'Invalid URL format'}
        
        # Parse URL components
        try:
            parsed = urllib.parse.urlparse(url)
            
            # Check for suspicious schemes
            if parsed.scheme not in ['http', 'https']:
                return {'valid': False, 'error': 'Only HTTP/HTTPS URLs allowed'}
            
            # Check for localhost/private IPs in production
            if parsed.hostname in ['localhost', '127.0.0.1', '0.0.0.0']:
                return {'valid': True, 'sanitized': url, 'warning': 'Local URL detected'}
            
            return {'valid': True, 'sanitized': url, 'parsed': parsed}
            
        except Exception as e:
            return {'valid': False, 'error': f'URL parsing failed: {str(e)}'}
    
    def comprehensive_validate(self, data: Dict[str, Any], 
                             validation_schema: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
        """Comprehensive validation using schema"""
        results = {'valid': True, 'errors': {}, 'warnings': {}, 'sanitized': {}}
        
        for field, rules in validation_schema.items():
            if field not in data:
                if rules.get('required', False):
                    results['errors'][field] = 'Field is required'
                    results['valid'] = False
                continue
            
            value = data[field]
            field_type = rules.get('type', 'string')
            
            # Type-specific validation
            if field_type == 'email':
                result = self.validate_email(value)
            elif field_type == 'username':
                result = self.validate_username(value)
            elif field_type == 'password':
                result = self.validate_password(value)
            elif field_type == 'ip':
                result = self.validate_ip_address(value)
            elif field_type == 'domain':
                result = self.validate_domain(value)
            elif field_type == 'port':
                result = self.validate_port(value)
            elif field_type == 'filename':
                result = self.validate_filename(value)
            elif field_type == 'url':
                result = self.validate_url(value)
            else:
                result = {'valid': True, 'sanitized': value}
            
            if not result['valid']:
                results['errors'][field] = result['error']
                results['valid'] = False
            else:
                results['sanitized'][field] = result.get('sanitized', value)
                if 'warning' in result:
                    results['warnings'][field] = result['warning']
        
        return results

# Global validator instance
validator = InputValidator()

if __name__ == "__main__":
    # Test validation
    test_data = {
        'email': 'test@example.com',
        'username': 'testuser',
        'password': 'TestPass123!',
        'ip': '192.168.1.1',
        'domain': 'example.com',
        'port': '8080'
    }
    
    schema = {
        'email': {'type': 'email', 'required': True},
        'username': {'type': 'username', 'required': True},
        'password': {'type': 'password', 'required': True},
        'ip': {'type': 'ip', 'required': False},
        'domain': {'type': 'domain', 'required': False},
        'port': {'type': 'port', 'required': False}
    }
    
    result = validator.comprehensive_validate(test_data, schema)
    print(json.dumps(result, indent=2))