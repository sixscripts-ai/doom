#!/usr/bin/env python3
"""
REAPER Security Tools Integration
Real security tools integration with result parsing and analysis
"""

import subprocess
import json
import re
import xml.etree.ElementTree as ET
from typing import Dict, List, Any, Optional
import ipaddress
import socket
import time
from pathlib import Path

class SecurityToolsManager:
    def __init__(self):
        self.tools_available = self._check_available_tools()
        self.results_dir = Path('/workspace/project/results/security_scans')
        self.results_dir.mkdir(parents=True, exist_ok=True)
    
    def _check_available_tools(self) -> Dict[str, bool]:
        """Check which security tools are available"""
        tools = {
            'nmap': self._check_tool('nmap'),
            'nc': self._check_tool('nc'),
            'dig': self._check_tool('dig'),
            'whois': self._check_tool('whois'),
            'curl': self._check_tool('curl'),
            'wget': self._check_tool('wget'),
            'ping': self._check_tool('ping'),
            'netstat': self._check_tool('netstat'),
            'ss': self._check_tool('ss')
        }
        return tools
    
    def _check_tool(self, tool_name: str) -> bool:
        """Check if a tool is available"""
        try:
            subprocess.run([tool_name, '--version'], 
                         capture_output=True, timeout=5)
            return True
        except (subprocess.TimeoutExpired, FileNotFoundError):
            try:
                subprocess.run(['which', tool_name], 
                             capture_output=True, timeout=5)
                return True
            except:
                return False
    
    def nmap_scan(self, target: str, scan_type: str = 'basic', 
                  ports: str = None, options: List[str] = None) -> Dict[str, Any]:
        """Perform nmap scan with various options"""
        if not self.tools_available.get('nmap'):
            return {'error': 'nmap not available'}
        
        # Validate target
        if not self._validate_target(target):
            return {'error': 'Invalid target specified'}
        
        # Build nmap command
        cmd = ['nmap']
        
        # Scan type options
        scan_types = {
            'basic': ['-sS', '-O', '-sV'],
            'quick': ['-T4', '-F'],
            'stealth': ['-sS', '-T2'],
            'udp': ['-sU'],
            'tcp_connect': ['-sT'],
            'syn_scan': ['-sS'],
            'version': ['-sV'],
            'os_detection': ['-O'],
            'aggressive': ['-A', '-T4'],
            'comprehensive': ['-sS', '-sU', '-O', '-sV', '-sC', '--script=vuln']
        }
        
        if scan_type in scan_types:
            cmd.extend(scan_types[scan_type])
        
        # Add port specification
        if ports:
            cmd.extend(['-p', ports])
        
        # Add custom options
        if options:
            cmd.extend(options)
        
        # Output format
        cmd.extend(['-oX', '-'])  # XML output to stdout
        cmd.append(target)
        
        try:
            result = subprocess.run(
                cmd, 
                capture_output=True, 
                text=True, 
                timeout=300  # 5 minute timeout
            )
            
            if result.returncode == 0:
                parsed_result = self._parse_nmap_xml(result.stdout)
                
                # Save result
                scan_id = f"nmap_{int(time.time())}"
                result_file = self.results_dir / f"{scan_id}.json"
                with open(result_file, 'w') as f:
                    json.dump(parsed_result, f, indent=2)
                
                return {
                    'success': True,
                    'scan_id': scan_id,
                    'target': target,
                    'scan_type': scan_type,
                    'results': parsed_result,
                    'raw_output': result.stdout
                }
            else:
                return {
                    'success': False,
                    'error': result.stderr,
                    'return_code': result.returncode
                }
                
        except subprocess.TimeoutExpired:
            return {'error': 'Scan timed out after 5 minutes'}
        except Exception as e:
            return {'error': f'Scan failed: {str(e)}'}
    
    def _parse_nmap_xml(self, xml_output: str) -> Dict[str, Any]:
        """Parse nmap XML output"""
        try:
            root = ET.fromstring(xml_output)
            results = {
                'scan_info': {},
                'hosts': []
            }
            
            # Parse scan info
            scaninfo = root.find('scaninfo')
            if scaninfo is not None:
                results['scan_info'] = {
                    'type': scaninfo.get('type'),
                    'protocol': scaninfo.get('protocol'),
                    'numservices': scaninfo.get('numservices'),
                    'services': scaninfo.get('services')
                }
            
            # Parse hosts
            for host in root.findall('host'):
                host_info = {
                    'state': host.find('status').get('state'),
                    'addresses': [],
                    'hostnames': [],
                    'ports': [],
                    'os': {}
                }
                
                # Addresses
                for address in host.findall('address'):
                    host_info['addresses'].append({
                        'addr': address.get('addr'),
                        'addrtype': address.get('addrtype')
                    })
                
                # Hostnames
                hostnames = host.find('hostnames')
                if hostnames is not None:
                    for hostname in hostnames.findall('hostname'):
                        host_info['hostnames'].append({
                            'name': hostname.get('name'),
                            'type': hostname.get('type')
                        })
                
                # Ports
                ports = host.find('ports')
                if ports is not None:
                    for port in ports.findall('port'):
                        port_info = {
                            'portid': port.get('portid'),
                            'protocol': port.get('protocol'),
                            'state': port.find('state').get('state'),
                            'service': {}
                        }
                        
                        service = port.find('service')
                        if service is not None:
                            port_info['service'] = {
                                'name': service.get('name'),
                                'product': service.get('product'),
                                'version': service.get('version'),
                                'extrainfo': service.get('extrainfo')
                            }
                        
                        host_info['ports'].append(port_info)
                
                # OS detection
                os_elem = host.find('os')
                if os_elem is not None:
                    osmatch = os_elem.find('osmatch')
                    if osmatch is not None:
                        host_info['os'] = {
                            'name': osmatch.get('name'),
                            'accuracy': osmatch.get('accuracy')
                        }
                
                results['hosts'].append(host_info)
            
            return results
            
        except ET.ParseError:
            return {'error': 'Failed to parse nmap XML output'}
    
    def port_scan(self, target: str, ports: str = "1-1000") -> Dict[str, Any]:
        """Simple port scan using netcat"""
        if not self.tools_available.get('nc'):
            return {'error': 'netcat not available'}
        
        if not self._validate_target(target):
            return {'error': 'Invalid target specified'}
        
        open_ports = []
        port_range = self._parse_port_range(ports)
        
        for port in port_range[:100]:  # Limit to 100 ports for performance
            try:
                result = subprocess.run(
                    ['nc', '-z', '-v', '-w', '1', target, str(port)],
                    capture_output=True,
                    text=True,
                    timeout=2
                )
                
                if result.returncode == 0:
                    open_ports.append(port)
                    
            except subprocess.TimeoutExpired:
                continue
            except Exception:
                continue
        
        return {
            'success': True,
            'target': target,
            'scanned_ports': len(port_range[:100]),
            'open_ports': open_ports,
            'scan_time': time.time()
        }
    
    def dns_lookup(self, domain: str, record_type: str = 'A') -> Dict[str, Any]:
        """Perform DNS lookup using dig"""
        if not self.tools_available.get('dig'):
            return {'error': 'dig not available'}
        
        try:
            result = subprocess.run(
                ['dig', '+short', record_type, domain],
                capture_output=True,
                text=True,
                timeout=10
            )
            
            if result.returncode == 0:
                records = [line.strip() for line in result.stdout.split('\n') if line.strip()]
                return {
                    'success': True,
                    'domain': domain,
                    'record_type': record_type,
                    'records': records
                }
            else:
                return {
                    'success': False,
                    'error': result.stderr
                }
                
        except subprocess.TimeoutExpired:
            return {'error': 'DNS lookup timed out'}
        except Exception as e:
            return {'error': f'DNS lookup failed: {str(e)}'}
    
    def whois_lookup(self, domain: str) -> Dict[str, Any]:
        """Perform WHOIS lookup"""
        if not self.tools_available.get('whois'):
            return {'error': 'whois not available'}
        
        try:
            result = subprocess.run(
                ['whois', domain],
                capture_output=True,
                text=True,
                timeout=15
            )
            
            if result.returncode == 0:
                whois_data = self._parse_whois(result.stdout)
                return {
                    'success': True,
                    'domain': domain,
                    'whois_data': whois_data,
                    'raw_output': result.stdout
                }
            else:
                return {
                    'success': False,
                    'error': result.stderr
                }
                
        except subprocess.TimeoutExpired:
            return {'error': 'WHOIS lookup timed out'}
        except Exception as e:
            return {'error': f'WHOIS lookup failed: {str(e)}'}
    
    def web_headers(self, url: str) -> Dict[str, Any]:
        """Get HTTP headers using curl"""
        if not self.tools_available.get('curl'):
            return {'error': 'curl not available'}
        
        try:
            result = subprocess.run(
                ['curl', '-I', '-s', '--max-time', '10', url],
                capture_output=True,
                text=True,
                timeout=15
            )
            
            if result.returncode == 0:
                headers = self._parse_http_headers(result.stdout)
                return {
                    'success': True,
                    'url': url,
                    'headers': headers,
                    'raw_output': result.stdout
                }
            else:
                return {
                    'success': False,
                    'error': result.stderr
                }
                
        except subprocess.TimeoutExpired:
            return {'error': 'HTTP request timed out'}
        except Exception as e:
            return {'error': f'HTTP request failed: {str(e)}'}
    
    def ping_host(self, target: str, count: int = 4) -> Dict[str, Any]:
        """Ping a host"""
        if not self.tools_available.get('ping'):
            return {'error': 'ping not available'}
        
        if not self._validate_target(target):
            return {'error': 'Invalid target specified'}
        
        try:
            result = subprocess.run(
                ['ping', '-c', str(count), target],
                capture_output=True,
                text=True,
                timeout=30
            )
            
            ping_stats = self._parse_ping_output(result.stdout)
            
            return {
                'success': result.returncode == 0,
                'target': target,
                'packets_sent': count,
                'statistics': ping_stats,
                'raw_output': result.stdout
            }
            
        except subprocess.TimeoutExpired:
            return {'error': 'Ping timed out'}
        except Exception as e:
            return {'error': f'Ping failed: {str(e)}'}
    
    def _validate_target(self, target: str) -> bool:
        """Validate target IP or hostname"""
        try:
            # Try to parse as IP address
            ipaddress.ip_address(target)
            return True
        except ValueError:
            # Try as hostname
            try:
                socket.gethostbyname(target)
                return True
            except socket.gaierror:
                return False
    
    def _parse_port_range(self, ports: str) -> List[int]:
        """Parse port range string"""
        port_list = []
        
        for part in ports.split(','):
            if '-' in part:
                start, end = map(int, part.split('-'))
                port_list.extend(range(start, end + 1))
            else:
                port_list.append(int(part))
        
        return sorted(set(port_list))
    
    def _parse_whois(self, whois_output: str) -> Dict[str, str]:
        """Parse WHOIS output"""
        data = {}
        
        patterns = {
            'registrar': r'Registrar:\s*(.+)',
            'creation_date': r'Creation Date:\s*(.+)',
            'expiration_date': r'Registry Expiry Date:\s*(.+)',
            'name_servers': r'Name Server:\s*(.+)'
        }
        
        for key, pattern in patterns.items():
            matches = re.findall(pattern, whois_output, re.IGNORECASE)
            if matches:
                data[key] = matches[0].strip() if len(matches) == 1 else matches
        
        return data
    
    def _parse_http_headers(self, headers_output: str) -> Dict[str, str]:
        """Parse HTTP headers"""
        headers = {}
        lines = headers_output.strip().split('\n')
        
        for line in lines[1:]:  # Skip status line
            if ':' in line:
                key, value = line.split(':', 1)
                headers[key.strip()] = value.strip()
        
        return headers
    
    def _parse_ping_output(self, ping_output: str) -> Dict[str, Any]:
        """Parse ping output for statistics"""
        stats = {}
        
        # Extract packet loss
        loss_match = re.search(r'(\d+)% packet loss', ping_output)
        if loss_match:
            stats['packet_loss'] = int(loss_match.group(1))
        
        # Extract timing statistics
        time_match = re.search(r'min/avg/max/mdev = ([\d.]+)/([\d.]+)/([\d.]+)/([\d.]+)', ping_output)
        if time_match:
            stats['timing'] = {
                'min': float(time_match.group(1)),
                'avg': float(time_match.group(2)),
                'max': float(time_match.group(3)),
                'mdev': float(time_match.group(4))
            }
        
        return stats
    
    def get_available_tools(self) -> Dict[str, bool]:
        """Get list of available security tools"""
        return self.tools_available.copy()
    
    def get_scan_results(self, scan_id: str) -> Optional[Dict[str, Any]]:
        """Get saved scan results by ID"""
        result_file = self.results_dir / f"{scan_id}.json"
        
        if result_file.exists():
            try:
                with open(result_file, 'r') as f:
                    return json.load(f)
            except:
                return None
        
        return None

# Global security tools manager instance
security_tools = SecurityToolsManager()

if __name__ == "__main__":
    # Test the security tools
    print("Available security tools:")
    for tool, available in security_tools.get_available_tools().items():
        status = "✓" if available else "✗"
        print(f"  {status} {tool}")
    
    # Test ping
    print("\nTesting ping to localhost:")
    result = security_tools.ping_host('localhost', 2)
    print(json.dumps(result, indent=2))