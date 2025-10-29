#!/usr/bin/env python3
"""
REAPER Script Execution Engine
Secure script execution with sandboxing and result capture
"""

import subprocess
import json
import os
import tempfile
import time
import signal
import threading
from pathlib import Path
from typing import Dict, Any, Optional, List
import hashlib
import uuid

class ScriptExecutor:
    def __init__(self):
        self.max_execution_time = 300  # 5 minutes
        self.allowed_commands = {
            'python3', 'python', 'bash', 'sh', 'nmap', 'curl', 'wget', 
            'ping', 'dig', 'whois', 'netstat', 'ss', 'ps', 'ls', 'cat',
            'grep', 'awk', 'sed', 'find', 'head', 'tail'
        }
        self.blocked_patterns = [
            'rm -rf', 'sudo', 'su -', 'chmod +x', 'mkfs', 'dd if=',
            'format', 'fdisk', 'parted', 'mount', 'umount', 'systemctl',
            'service', 'init', 'reboot', 'shutdown', 'halt'
        ]
        self.results_dir = Path('/workspace/project/results')
        self.results_dir.mkdir(exist_ok=True)
    
    def validate_script(self, script_content: str, script_type: str) -> Dict[str, Any]:
        """Validate script for security issues"""
        validation_result = {
            'valid': True,
            'warnings': [],
            'errors': []
        }
        
        # Check for blocked patterns
        for pattern in self.blocked_patterns:
            if pattern in script_content.lower():
                validation_result['errors'].append(f"Blocked pattern detected: {pattern}")
                validation_result['valid'] = False
        
        # Check script type
        if script_type not in ['python', 'bash', 'shell']:
            validation_result['errors'].append(f"Unsupported script type: {script_type}")
            validation_result['valid'] = False
        
        # Check for potentially dangerous operations
        dangerous_imports = ['os.system', 'subprocess.call', 'eval(', 'exec(']
        for danger in dangerous_imports:
            if danger in script_content:
                validation_result['warnings'].append(f"Potentially dangerous operation: {danger}")
        
        return validation_result
    
    def execute_script(self, script_content: str, script_type: str, 
                      script_name: str = None, parameters: Dict[str, str] = None, 
                      timeout: int = None) -> Dict[str, Any]:
        """Execute script in sandboxed environment"""
        
        execution_id = str(uuid.uuid4())[:8]
        start_time = time.time()
        
        # Validate script first
        validation = self.validate_script(script_content, script_type)
        if not validation['valid']:
            return {
                'execution_id': execution_id,
                'success': False,
                'error': 'Script validation failed',
                'validation_errors': validation['errors'],
                'execution_time': 0
            }
        
        # Create temporary script file
        with tempfile.NamedTemporaryFile(mode='w', suffix=f'.{script_type}', delete=False) as temp_file:
            temp_file.write(script_content)
            temp_script_path = temp_file.name
        
        try:
            # Prepare execution command
            if script_type == 'python':
                cmd = ['python3', temp_script_path]
            elif script_type in ['bash', 'shell']:
                cmd = ['bash', temp_script_path]
            else:
                raise ValueError(f"Unsupported script type: {script_type}")
            
            # Add parameters if provided
            if parameters:
                for key, value in parameters.items():
                    cmd.extend([f"--{key}", str(value)])
            
            # Execute with timeout and capture output
            exec_timeout = timeout or self.max_execution_time
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=exec_timeout,
                cwd='/workspace/project',
                env=self._get_safe_environment()
            )
            
            execution_time = time.time() - start_time
            
            # Save results
            result_data = {
                'execution_id': execution_id,
                'script_name': script_name,
                'script_type': script_type,
                'success': result.returncode == 0,
                'return_code': result.returncode,
                'stdout': result.stdout,
                'stderr': result.stderr,
                'execution_time': execution_time,
                'timestamp': time.time(),
                'validation_warnings': validation.get('warnings', []),
                'parameters': parameters or {}
            }
            
            # Save to results directory
            result_file = self.results_dir / f"{execution_id}_{script_name}.json"
            with open(result_file, 'w') as f:
                json.dump(result_data, f, indent=2)
            
            return result_data
            
        except subprocess.TimeoutExpired:
            return {
                'execution_id': execution_id,
                'success': False,
                'error': f'Script execution timed out after {self.max_execution_time} seconds',
                'execution_time': self.max_execution_time
            }
        except Exception as e:
            return {
                'execution_id': execution_id,
                'success': False,
                'error': str(e),
                'execution_time': time.time() - start_time
            }
        finally:
            # Clean up temporary file
            try:
                os.unlink(temp_script_path)
            except:
                pass
    
    def _get_safe_environment(self) -> Dict[str, str]:
        """Get sanitized environment variables"""
        safe_env = {
            'PATH': '/usr/local/bin:/usr/bin:/bin',
            'HOME': '/tmp',
            'USER': 'reaper',
            'SHELL': '/bin/bash',
            'TERM': 'xterm-256color',
            'LANG': 'en_US.UTF-8'
        }
        return safe_env
    
    def get_execution_history(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Get recent execution history"""
        history = []
        
        for result_file in sorted(self.results_dir.glob("*.json"), 
                                key=lambda x: x.stat().st_mtime, reverse=True)[:limit]:
            try:
                with open(result_file, 'r') as f:
                    data = json.load(f)
                    # Remove large output for history view
                    summary = {
                        'execution_id': data.get('execution_id'),
                        'script_name': data.get('script_name'),
                        'script_type': data.get('script_type'),
                        'success': data.get('success'),
                        'execution_time': data.get('execution_time'),
                        'timestamp': data.get('timestamp'),
                        'return_code': data.get('return_code'),
                        'output_length': len(data.get('stdout', '') + data.get('stderr', ''))
                    }
                    history.append(summary)
            except:
                continue
        
        return history
    
    def get_execution_result(self, execution_id: str) -> Optional[Dict[str, Any]]:
        """Get detailed execution result by ID"""
        for result_file in self.results_dir.glob(f"{execution_id}_*.json"):
            try:
                with open(result_file, 'r') as f:
                    return json.load(f)
            except:
                continue
        return None
    
    def cleanup_old_results(self, days: int = 7):
        """Clean up results older than specified days"""
        cutoff_time = time.time() - (days * 24 * 60 * 60)
        
        for result_file in self.results_dir.glob("*.json"):
            try:
                if result_file.stat().st_mtime < cutoff_time:
                    result_file.unlink()
            except:
                continue

# Global executor instance
executor = ScriptExecutor()

if __name__ == "__main__":
    # Test the executor
    test_script = """#!/usr/bin/env python3
import sys
print("Hello from REAPER script executor!")
print(f"Python version: {sys.version}")
print("Script executed successfully!")
"""
    
    result = executor.execute_script(test_script, 'python', 'test_script')
    print(json.dumps(result, indent=2))