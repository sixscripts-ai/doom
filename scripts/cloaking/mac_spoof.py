#!/usr/bin/env python3
"""
MAC Address Spoofing Tool
Usage: sudo python3 mac_spoof.py <interface> [new_mac]
"""

import subprocess
import sys
import random
import time
import os

class MACSpoofer:
    def __init__(self, interface):
        self.interface = interface
        self.original_mac = None
        self.current_mac = None
    
    def get_current_mac(self):
        try:
            result = subprocess.run(['ip', 'link', 'show', self.interface], 
                                  capture_output=True, text=True)
            
            if result.returncode != 0:
                return None
            
            # Parse MAC address from output
            output = result.stdout
            for line in output.split('\n'):
                if 'link/ether' in line:
                    mac = line.split('link/ether')[1].split()[0]
                    return mac
            return None
        except Exception as e:
            print(f"Error getting MAC: {e}")
            return None
    
    def generate_random_mac(self):
        """Generate a random MAC address"""
        # First byte should be even to ensure it's a unicast address
        first_byte = random.randint(0x00, 0xFE) & 0xFE
        
        mac = [first_byte]
        for _ in range(5):
            mac.append(random.randint(0x00, 0xFF))
        
        return ':'.join([f'{byte:02x}' for byte in mac])
    
    def generate_vendor_mac(self, vendor_type):
        """Generate MAC address for specific vendor"""
        vendor_prefixes = {
            'cisco': ['00:00:0c', '00:01:42', '00:01:43', '00:01:63'],
            'dell': ['00:14:22', '00:1B:21', '00:25:64'],
            'hp': ['00:12:79', '00:14:38', '00:17:A4'],
            'intel': ['00:1B:21', '00:25:64', '00:26:62'],
            'apple': ['00:1B:63', '00:23:DF', '00:25:4B'],
            'microsoft': ['00:15:5D', '00:17:FA', '00:50:F2']
        }
        
        if vendor_type.lower() in vendor_prefixes:
            prefix = random.choice(vendor_prefixes[vendor_type.lower()])
            remaining_bytes = [random.randint(0x00, 0xFF) for _ in range(3)]
            
            mac_bytes = prefix.split(':') + [f'{byte:02x}' for byte in remaining_bytes]
            return ':'.join(mac_bytes)
        else:
            return self.generate_random_mac()
    
    def change_mac(self, new_mac):
        print(f"[*] Changing MAC address for {self.interface}")
        print(f"[*] New MAC address: {new_mac}")
        
        try:
            # Bring interface down
            subprocess.run(['ip', 'link', 'set', self.interface, 'down'], 
                         check=True, capture_output=True)
            
            # Change MAC address
            subprocess.run(['ip', 'link', 'set', self.interface, 'address', new_mac], 
                         check=True, capture_output=True)
            
            # Bring interface back up
            subprocess.run(['ip', 'link', 'set', self.interface, 'up'], 
                         check=True, capture_output=True)
            
            # Verify the change
            time.sleep(1)
            current_mac = self.get_current_mac()
            
            if current_mac and current_mac.upper() == new_mac.upper():
                print(f"[+] MAC address successfully changed to: {current_mac}")
                self.current_mac = current_mac
                return True
            else:
                print(f"[-] Failed to change MAC address")
                print(f"    Expected: {new_mac}")
                print(f"    Current: {current_mac}")
                return False
                
        except subprocess.CalledProcessError as e:
            print(f"[-] Error changing MAC address: {e}")
            return False
    
    def restore_original_mac(self):
        if self.original_mac:
            print(f"[*] Restoring original MAC address: {self.original_mac}")
            return self.change_mac(self.original_mac)
        return False
    
    def display_mac_info(self):
        print("\n" + "="*50)
        print("MAC ADDRESS INFORMATION")
        print("="*50)
        print(f"Interface: {self.interface}")
        print(f"Original MAC: {self.original_mac or 'Unknown'}")
        print(f"Current MAC: {self.current_mac or 'Unknown'}")
        print("="*50)

def main():
    if len(sys.argv) < 2 or len(sys.argv) > 4:
        print("Usage: sudo python3 mac_spoof.py <interface> [new_mac] [vendor]")
        print("Example: sudo python3 mac_spoof.py eth0")
        print("Example: sudo python3 mac_spoof.py eth0 00:11:22:33:44:55")
        print("Example: sudo python3 mac_spoof.py eth0 random")
        print("Example: sudo python3 mac_spoof.py eth0 apple")
        print("\nSupported vendors: cisco, dell, hp, intel, apple, microsoft")
        sys.exit(1)
    
    interface = sys.argv[1]
    
    # Check if running as root
    if os.geteuid() != 0:
        print("[-] This script must be run as root (use sudo)")
        sys.exit(1)
    
    # Check if interface exists
    try:
        subprocess.run(['ip', 'link', 'show', interface], 
                     check=True, capture_output=True)
    except subprocess.CalledProcessError:
        print(f"[-] Interface {interface} not found")
        sys.exit(1)
    
    spoofer = MACSpoofer(interface)
    spoofer.original_mac = spoofer.get_current_mac()
    spoofer.current_mac = spoofer.original_mac
    
    # Determine new MAC address
    new_mac = None
    if len(sys.argv) == 2:
        # No MAC specified, generate random
        new_mac = spoofer.generate_random_mac()
    elif len(sys.argv) >= 3:
        mac_arg = sys.argv[2].lower()
        
        if mac_arg == 'random':
            new_mac = spoofer.generate_random_mac()
        elif mac_arg in ['cisco', 'dell', 'hp', 'intel', 'apple', 'microsoft']:
            new_mac = spoofer.generate_vendor_mac(mac_arg)
        else:
            # Assume it's a MAC address
            if len(mac_arg.split(':')) == 6:
                new_mac = mac_arg
            else:
                print("[-] Invalid MAC address format")
                sys.exit(1)
    
    if not new_mac:
        print("[-] Could not determine new MAC address")
        sys.exit(1)
    
    # Display current information
    spoofer.display_mac_info()
    
    # Change MAC address
    if spoofer.change_mac(new_mac):
        print("\n[+] MAC spoofing successful!")
        
        # Display updated information
        spoofer.display_mac_info()
        
        print(f"\n[!] MAC address has been changed from {spoofer.original_mac} to {new_mac}")
        print("[!] Some network services may need to be restarted")
        print("[!] To restore original MAC, run: sudo python3 mac_spoof.py eth0")
        
        # Option to restore on exit
        try:
            input("\nPress Enter to exit (MAC will remain changed)...")
        except KeyboardInterrupt:
            print("\n[*] Restoring original MAC address...")
            spoofer.restore_original_mac()
    else:
        print("[-] MAC spoofing failed!")
        sys.exit(1)

if __name__ == "__main__":
    main()
