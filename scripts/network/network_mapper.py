#!/usr/bin/env python3
"""
Network Mapper and Topology Discovery
Usage: python3 network_mapper.py <network_range>
Example: python3 network_mapper.py 192.168.1.0/24
"""

import subprocess
import sys
import ipaddress
import concurrent.futures
import socket
from datetime import datetime

class NetworkMapper:
    def __init__(self, network_range):
        self.network = ipaddress.IPv4Network(network_range, strict=False)
        self.live_hosts = []
        self.network_topology = {}
    
    def ping_host(self, ip):
        try:
            result = subprocess.run(
                ['ping', '-c', '1', '-W', '1', str(ip)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )
            if result.returncode == 0:
                return str(ip)
        except:
            pass
        return None
    
    def get_hostname(self, ip):
        try:
            hostname = socket.gethostbyaddr(ip)[0]
            return hostname
        except:
            return "Unknown"
    
    def scan_network(self):
        print(f"[*] Scanning network: {self.network}")
        print(f"[*] Total hosts to scan: {self.network.num_addresses}")
        print("-" * 60)
        
        # Ping sweep
        with concurrent.futures.ThreadPoolExecutor(max_workers=100) as executor:
            futures = [executor.submit(self.ping_host, ip) 
                      for ip in self.network.hosts()]
            
            for future in concurrent.futures.as_completed(futures):
                result = future.result()
                if result:
                    self.live_hosts.append(result)
                    print(f"[+] Live host found: {result}")
        
        print("-" * 60)
        print(f"[*] Found {len(self.live_hosts)} live hosts")
        
        # Get additional information for live hosts
        print("\n[*] Gathering additional host information...")
        for host in self.live_hosts:
            hostname = self.get_hostname(host)
            open_ports = self.quick_port_scan(host)
            
            self.network_topology[host] = {
                'hostname': hostname,
                'open_ports': open_ports
            }
        
        return self.network_topology
    
    def quick_port_scan(self, host, ports=[22, 23, 25, 53, 80, 135, 139, 443, 445, 993, 995]):
        open_ports = []
        for port in ports:
            try:
                sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                sock.settimeout(0.5)
                result = sock.connect_ex((host, port))
                if result == 0:
                    open_ports.append(port)
                sock.close()
            except:
                pass
        return open_ports
    
    def generate_report(self):
        print("\n" + "="*60)
        print("NETWORK TOPOLOGY REPORT")
        print("="*60)
        print(f"Network Range: {self.network}")
        print(f"Scan Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"Total Live Hosts: {len(self.live_hosts)}")
        print("-"*60)
        
        for host, info in self.network_topology.items():
            print(f"\nHost: {host}")
            print(f"Hostname: {info['hostname']}")
            if info['open_ports']:
                print(f"Open Ports: {', '.join(map(str, info['open_ports']))}")
            else:
                print("Open Ports: None")
        
        print("\n" + "="*60)
        
        # Save to file
        filename = f"network_map_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        with open(filename, 'w') as f:
            f.write(f"Network Topology Report\n")
            f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"Network: {self.network}\n")
            f.write(f"Live Hosts: {len(self.live_hosts)}\n\n")
            
            for host, info in self.network_topology.items():
                f.write(f"Host: {host}\n")
                f.write(f"Hostname: {info['hostname']}\n")
                f.write(f"Open Ports: {info['open_ports']}\n\n")
        
        print(f"[*] Report saved to: {filename}")

def main():
    if len(sys.argv) != 2:
        print("Usage: python3 network_mapper.py <network_range>")
        print("Example: python3 network_mapper.py 192.168.1.0/24")
        sys.exit(1)
    
    try:
        network_range = sys.argv[1]
        mapper = NetworkMapper(network_range)
        
        start_time = datetime.now()
        topology = mapper.scan_network()
        mapper.generate_report()
        
        end_time = datetime.now()
        print(f"[*] Total scan time: {end_time - start_time}")
        
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
