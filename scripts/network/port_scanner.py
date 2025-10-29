#!/usr/bin/env python3
"""
Advanced Port Scanner with Service Detection
Usage: python3 port_scanner.py <target_ip>
"""

import socket
import sys
import threading
import concurrent.futures
from datetime import datetime

class PortScanner:
    def __init__(self, target):
        self.target = target
        self.open_ports = []
        self.common_services = {
            21: 'FTP',
            22: 'SSH',
            23: 'Telnet',
            25: 'SMTP',
            53: 'DNS',
            80: 'HTTP',
            110: 'POP3',
            135: 'MSRPC',
            139: 'NetBIOS',
            143: 'IMAP',
            443: 'HTTPS',
            445: 'SMB',
            993: 'IMAPS',
            995: 'POP3S',
            1433: 'MSSQL',
            3306: 'MySQL',
            3389: 'RDP',
            5432: 'PostgreSQL',
            5900: 'VNC',
            6379: 'Redis',
            8080: 'HTTP-Alt'
        }
    
    def scan_port(self, port):
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(1)
            result = sock.connect_ex((self.target, port))
            
            if result == 0:
                service = self.common_services.get(port, 'Unknown')
                banner = self.grab_banner(port)
                self.open_ports.append({
                    'port': port,
                    'service': service,
                    'banner': banner
                })
            sock.close()
            return port, result == 0
        except Exception as e:
            return port, False
    
    def grab_banner(self, port):
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(2)
            sock.connect((self.target, port))
            
            if port in [80, 443, 8080]:
                sock.send(b"GET / HTTP/1.0\r\n\r\n")
            
            banner = sock.recv(1024).decode('utf-8', errors='ignore').strip()
            sock.close()
            return banner[:100] + "..." if len(banner) > 100 else banner
        except:
            return "Banner not available"
    
    def scan_range(self, start_port=1, end_port=1024):
        print(f"[*] Starting port scan on {self.target}")
        print(f"[*] Scanning ports {start_port}-{end_port}")
        print("-" * 60)
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=100) as executor:
            futures = [executor.submit(self.scan_port, port) 
                      for port in range(start_port, end_port + 1)]
            
            for future in concurrent.futures.as_completed(futures):
                port, is_open = future.result()
                if is_open:
                    port_info = next((p for p in self.open_ports if p['port'] == port), None)
                    if port_info:
                        print(f"[+] Port {port:5d}/tcp open  {port_info['service']}")
                        if port_info['banner']:
                            print(f"    Banner: {port_info['banner']}")
        
        print("-" * 60)
        print(f"[*] Scan completed. {len(self.open_ports)} ports open")
        return self.open_ports

def main():
    if len(sys.argv) != 2:
        print("Usage: python3 port_scanner.py <target_ip>")
        sys.exit(1)
    
    target = sys.argv[1]
    scanner = PortScanner(target)
    
    start_time = datetime.now()
    results = scanner.scan_range(1, 1000)
    end_time = datetime.now()
    
    print(f"[*] Scan duration: {end_time - start_time}")
    
    if results:
        print("\n[+] Summary of open ports:")
        for port_info in results:
            print(f"    {port_info['port']}/tcp - {port_info['service']}")

if __name__ == "__main__":
    main()
