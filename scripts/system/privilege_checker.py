#!/usr/bin/env python3
"""
Linux Privilege Escalation Checker
Usage: python3 privilege_checker.py
"""

import os
import sys
import subprocess
import stat
import pwd
import grp
from datetime import datetime

class PrivilegeChecker:
    def __init__(self):
        self.findings = []
        self.current_user = os.getenv('USER')
        self.current_uid = os.getuid()
        self.current_gid = os.getgid()
    
    def add_finding(self, category, severity, description, command=None):
        self.findings.append({
            'category': category,
            'severity': severity,
            'description': description,
            'command': command
        })
    
    def check_suid_binaries(self):
        print("[*] Checking for SUID binaries...")
        
        suid_binaries = []
        common_suid_dirs = ['/bin', '/sbin', '/usr/bin', '/usr/sbin', '/usr/local/bin']
        
        for directory in common_suid_dirs:
            if os.path.exists(directory):
                try:
                    for root, dirs, files in os.walk(directory):
                        for file in files:
                            filepath = os.path.join(root, file)
                            try:
                                file_stat = os.stat(filepath)
                                if file_stat.st_mode & stat.S_ISUID:
                                    suid_binaries.append(filepath)
                            except:
                                continue
                except:
                    continue
        
        # Check for known exploitable SUID binaries
        exploitable_suids = [
            'nmap', 'vim', 'nano', 'cp', 'mv', 'find', 'awk', 'sed', 'less', 'more'
        ]
        
        for binary in suid_binaries:
            binary_name = os.path.basename(binary)
            if binary_name in exploitable_suids:
                self.add_finding(
                    'SUID Binary',
                    'HIGH',
                    f'Potentially exploitable SUID binary: {binary}',
                    f'{binary} --help'
                )
                print(f"[!] HIGH: Exploitable SUID binary found: {binary}")
            else:
                print(f"[+] SUID binary: {binary}")
    
    def check_writable_directories(self):
        print("\n[*] Checking for writable directories in PATH...")
        
        path_dirs = os.environ.get('PATH', '').split(':')
        
        for directory in path_dirs:
            if directory and os.path.exists(directory):
                try:
                    if os.access(directory, os.W_OK):
                        self.add_finding(
                            'Writable PATH Directory',
                            'MEDIUM',
                            f'Writable directory in PATH: {directory}',
                            f'ls -la {directory}'
                        )
                        print(f"[!] MEDIUM: Writable directory in PATH: {directory}")
                except:
                    continue
    
    def check_cron_jobs(self):
        print("\n[*] Checking for writable cron jobs...")
        
        cron_files = [
            '/etc/crontab',
            '/etc/cron.d',
            '/var/spool/cron/crontabs',
            '/var/spool/cron'
        ]
        
        for cron_path in cron_files:
            if os.path.exists(cron_path):
                try:
                    if os.path.isfile(cron_path):
                        if os.access(cron_path, os.W_OK):
                            self.add_finding(
                                'Writable Cron Job',
                                'HIGH',
                                f'Writable cron configuration: {cron_path}',
                                f'cat {cron_path}'
                            )
                            print(f"[!] HIGH: Writable cron file: {cron_path}")
                    else:
                        # It's a directory
                        for root, dirs, files in os.walk(cron_path):
                            for file in files:
                                filepath = os.path.join(root, file)
                                try:
                                    if os.access(filepath, os.W_OK):
                                        self.add_finding(
                                            'Writable Cron Job',
                                            'HIGH',
                                            f'Writable cron job file: {filepath}',
                                            f'cat {filepath}'
                                        )
                                        print(f"[!] HIGH: Writable cron job: {filepath}")
                                except:
                                    continue
                except:
                    continue
    
    def check_sudo_configuration(self):
        print("\n[*] Checking sudo configuration...")
        
        sudoers_file = '/etc/sudoers'
        if os.path.exists(sudoers_file):
            try:
                if os.access(sudoers_file, os.R_OK):
                    with open(sudoers_file, 'r') as f:
                        content = f.read()
                        if 'NOPASSWD' in content:
                            self.add_finding(
                                'Sudo Configuration',
                                'MEDIUM',
                                'NOPASSWD directive found in sudoers',
                                'sudo -l'
                            )
                            print("[!] MEDIUM: NOPASSWD directive found in sudoers")
            except:
                pass
        
        # Check if current user can sudo without password
        try:
            result = subprocess.run(['sudo', '-n', 'true'], 
                                  capture_output=True, timeout=5)
            if result.returncode == 0:
                self.add_finding(
                    'Sudo Privilege',
                    'HIGH',
                    'Current user can sudo without password',
                    'sudo -l'
                )
                print("[!] HIGH: Current user can sudo without password")
        except:
            pass
    
    def check_kernel_exploits(self):
        print("\n[*] Checking kernel version for known exploits...")
        
        try:
            result = subprocess.run(['uname', '-r'], 
                                  capture_output=True, text=True)
            kernel_version = result.stdout.strip()
            
            # Known vulnerable kernel versions (simplified check)
            vulnerable_kernels = [
                '2.6.', '3.0.', '3.1.', '3.2.', '3.3.', '3.4.',
                '4.0.', '4.1.', '4.2.', '4.3.', '4.4.'
            ]
            
            for vuln in vulnerable_kernels:
                if vuln in kernel_version:
                    self.add_finding(
                        'Kernel Version',
                        'HIGH',
                        f'Potentially vulnerable kernel version: {kernel_version}',
                        'uname -a'
                    )
                    print(f"[!] HIGH: Potentially vulnerable kernel: {kernel_version}")
                    break
        except:
            pass
    
    def check_writable_system_files(self):
        print("\n[*] Checking for writable system files...")
        
        system_files = [
            '/etc/passwd',
            '/etc/shadow',
            '/etc/group',
            '/etc/sudoers',
            '/root/.bashrc',
            '/root/.profile'
        ]
        
        for file_path in system_files:
            if os.path.exists(file_path):
                try:
                    if os.access(file_path, os.W_OK):
                        self.add_finding(
                            'Writable System File',
                            'CRITICAL',
                            f'Writable system file: {file_path}',
                            f'ls -la {file_path}'
                        )
                        print(f"[!] CRITICAL: Writable system file: {file_path}")
                except:
                    continue
    
    def check_processes_running_as_root(self):
        print("\n[*] Checking for processes running as root...")
        
        try:
            result = subprocess.run(['ps', 'aux'], 
                                  capture_output=True, text=True)
            
            lines = result.stdout.split('\n')
            for line in lines:
                if line.startswith('root') and len(line.split()) > 10:
                    process_name = line.split()[10] if len(line.split()) > 10 else 'Unknown'
                    if process_name not in ['ps', 'aux']:
                        print(f"[+] Root process: {process_name}")
        except:
            pass
    
    def check_world_writable_files(self):
        print("\n[*] Checking for world-writable files...")
        
        try:
            # Find world-writable files in common directories
            common_dirs = ['/tmp', '/var/tmp', '/dev/shm']
            
            for directory in common_dirs:
                if os.path.exists(directory):
                    for root, dirs, files in os.walk(directory):
                        for file in files:
                            filepath = os.path.join(root, file)
                            try:
                                file_stat = os.stat(filepath)
                                if file_stat.st_mode & stat.S_IWOTH:
                                    self.add_finding(
                                        'World Writable File',
                                        'MEDIUM',
                                        f'World-writable file: {filepath}',
                                        f'ls -la {filepath}'
                                    )
                                    print(f"[!] MEDIUM: World-writable file: {filepath}")
                            except:
                                continue
        except:
            pass
    
    def generate_report(self):
        print("\n" + "="*60)
        print("PRIVILEGE ESCALATION CHECK REPORT")
        print("="*60)
        print(f"Scan Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"Current User: {self.current_user} (UID: {self.current_uid})")
        print(f"Total Findings: {len(self.findings)}")
        print("-"*60)
        
        # Group findings by severity
        critical = [f for f in self.findings if f['severity'] == 'CRITICAL']
        high = [f for f in self.findings if f['severity'] == 'HIGH']
        medium = [f for f in self.findings if f['severity'] == 'MEDIUM']
        low = [f for f in self.findings if f['severity'] == 'LOW']
        
        if critical:
            print(f"\nCRITICAL FINDINGS ({len(critical)}):")
            for finding in critical:
                print(f"  - {finding['description']}")
                if finding['command']:
                    print(f"    Command: {finding['command']}")
        
        if high:
            print(f"\nHIGH FINDINGS ({len(high)}):")
            for finding in high:
                print(f"  - {finding['description']}")
                if finding['command']:
                    print(f"    Command: {finding['command']}")
        
        if medium:
            print(f"\nMEDIUM FINDINGS ({len(medium)}):")
            for finding in medium:
                print(f"  - {finding['description']}")
                if finding['command']:
                    print(f"    Command: {finding['command']}")
        
        if not self.findings:
            print("No privilege escalation vectors found.")
        
        print("\n" + "="*60)
        print("\n[!] This is an automated scan. Manual verification is recommended!")

def main():
    if os.geteuid() != 0:
        print("[!] Warning: Running without root privileges. Some checks may be limited.")
        print("    For best results, run as root or with sudo.")
        print()
    
    checker = PrivilegeChecker()
    
    try:
        print("[*] Starting privilege escalation check...")
        checker.check_suid_binaries()
        checker.check_writable_directories()
        checker.check_cron_jobs()
        checker.check_sudo_configuration()
        checker.check_kernel_exploits()
        checker.check_writable_system_files()
        checker.check_processes_running_as_root()
        checker.check_world_writable_files()
        checker.generate_report()
        
    except KeyboardInterrupt:
        print("\n[*] Check interrupted by user")
        sys.exit(0)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
