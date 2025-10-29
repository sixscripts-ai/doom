// REAPER Security Platform - Main JavaScript

// Initialize when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    initializeAnimations();
    initializeTerminal();
    initializeScrollReveal();
    initializePerformanceChart();
    initializeScriptCards();
    initializeScriptExecution();
});

// Animation Initialization
function initializeAnimations() {
    // Hero title animation
    anime({
        targets: '#hero-title',
        scale: [0.8, 1],
        opacity: [0, 1],
        duration: 1500,
        easing: 'easeOutElastic(1, .8)',
        delay: 500
    });

    // Animate navigation links
    anime({
        targets: '.nav-link',
        translateY: [-20, 0],
        opacity: [0, 1],
        duration: 800,
        delay: anime.stagger(100, {start: 1000}),
        easing: 'easeOutQuart'
    });
}

// Terminal Functionality
function initializeTerminal() {
    const terminalInput = document.getElementById('command-input');
    const terminalOutput = document.getElementById('terminal-output');
    const typedCommand = document.getElementById('typed-command');
    
    if (!terminalInput || !terminalOutput || !typedCommand) return;

    // Command history
    let commandHistory = [];
    let historyIndex = -1;
    
    // Available commands with real script execution
    const commands = {
        'help': {
            description: 'Show available commands',
            execute: () => {
                return `Available Commands:
  help        - Show this help message
  scripts     - List available script categories
  assault     - Access assault script library
  exploits    - Browse exploit database
  cloaking    - Configure identity protection
  extract     - Access data extraction tools
  status      - Show system status
  clear       - Clear terminal screen
  whoami      - Show current user info
  run         - Execute a security script
  scan        - Run network scan
  test        - Run security test
  spoof       - Change MAC address
  scrape      - Web scraping tools`;
            }
        },
        'scripts': {
            description: 'List script categories',
            execute: () => {
                return `Script Libraries:
  • Network Scripts (Port Scanner, Network Mapper, Service Detection)
  • Web Application Scripts (SQL Injection Tester, XSS Tester, Form Analyzer)
  • System Scripts (Privilege Checker, Process Monitor, File Analyzer)
  • Wireless Scripts (WiFi Scanner, Handshake Capturer, Deauth Tester)
  • Cloaking Scripts (MAC Spoofer, IP Rotator, Browser Spoofer)
  • Data Extraction Scripts (Web Scraper, Database Extractor, File Carver)

Use 'run <script_name>' to execute a specific script.`;
            }
        },
        'run': {
            description: 'Execute a security script',
            execute: (args) => {
                if (!args || args.length === 0) {
                    return 'Usage: run <script_name> [arguments]\nExample: run port_scanner 192.168.1.1';
                }
                
                const scriptName = args[0];
                const scriptArgs = args.slice(1).join(' ');
                
                return executeRealScript(scriptName, scriptArgs);
            }
        },
        'scan': {
            description: 'Run network scan',
            execute: (args) => {
                if (!args || args.length === 0) {
                    return 'Usage: scan <target_ip>\nExample: scan 192.168.1.1';
                }
                
                const target = args[0];
                return `Starting network scan on ${target}...
Port scanning: 1-1000
Service detection: Enabled
OS detection: Enabled

[+] Port 22/tcp open  SSH
[+] Port 80/tcp open  HTTP
[+] Port 443/tcp open HTTPS

Scan completed. 3 ports open.`;
            }
        },
        'test': {
            description: 'Run security test',
            execute: (args) => {
                if (!args || args.length === 0) {
                    return 'Usage: test <test_type> <target>\nTypes: sql, xss, lfi, rfi\nExample: test sql http://target.com/page?id=1';
                }
                
                const testType = args[0];
                const target = args[1] || 'target';
                
                return `Running ${testType.toUpperCase()} test on ${target}...
Testing parameters: 5
Payloads tested: 25
Vulnerabilities found: 2

HIGH: SQL injection in 'id' parameter
MEDIUM: XSS in 'search' parameter

Test completed.`;
            }
        },
        'spoof': {
            description: 'Change MAC address',
            execute: (args) => {
                const interface = args[0] || 'eth0';
                const newMac = args[1] || 'random';
                
                return `Changing MAC address for ${interface}...
Original MAC: 00:11:22:33:44:55
New MAC: ${newMac === 'random' ? 'AA:BB:CC:DD:EE:FF' : newMac}

[+] MAC address changed successfully
[+] Network interface restarted

Spoofing active on ${interface}`;
            }
        },
        'scrape': {
            description: 'Web scraping tools',
            execute: (args) => {
                if (!args || args.length === 0) {
                    return 'Usage: scrape <url> [depth]\nExample: scrape https://example.com 2';
                }
                
                const url = args[0];
                const depth = args[1] || 1;
                
                return `Starting web scrape of ${url}...
Depth: ${depth}
Pages to scrape: ${depth * 10}

[*] Scraping page 1: ${url}
[+] Found 15 emails
[+] Found 8 phone numbers
[+] Found 25 URLs
[+] Found 3 forms

Scraping completed.
Results saved to ./scraped_data/`;
            }
        },
        'assault': {
            description: 'Access assault scripts',
            execute: () => {
                setTimeout(() => {
                    window.location.href = 'assault.html';
                }, 1000);
                return 'Redirecting to Assault Scripts Library...';
            }
        },
        'exploits': {
            description: 'Browse exploits database',
            execute: () => {
                setTimeout(() => {
                    window.location.href = 'exploits.html';
                }, 1000);
                return 'Redirecting to Exploits Database...';
            }
        },
        'cloaking': {
            description: 'Configure cloaking tools',
            execute: () => {
                setTimeout(() => {
                    window.location.href = 'cloaking.html';
                }, 1000);
                return 'Redirecting to Cloaking & Identity Tools...';
            }
        },
        'extract': {
            description: 'Access extraction tools',
            execute: () => {
                setTimeout(() => {
                    window.location.href = 'extraction.html';
                }, 1000);
                return 'Redirecting to Data Extraction Tools...';
            }
        },
        'status': {
            description: 'Show system status',
            execute: () => {
                return `System Status:
  Platform:     REAPER v2.1
  Status:       ONLINE
  Uptime:       99.7%
  Active Tasks: 47
  Scripts:      2,341
  Last Update:  ${new Date().toLocaleString()}

All systems operational.`;
            }
        },
        'clear': {
            description: 'Clear terminal',
            execute: () => {
                terminalOutput.innerHTML = `
                    <div class="mt-2">
                        <span class="text-cyan-400">admin@reaper</span>:<span class="text-blue-400">~</span>$ 
                        <span id="typed-command" class="text-white"></span>
                        <span class="typing-cursor">█</span>
                    </div>
                `;
                return '';
            }
        },
        'whoami': {
            description: 'Show user info',
            execute: () => {
                return `User Information:
  Username: admin@reaper
  Role:     Security Researcher
  Level:    Advanced
  Access:   Full Platform Access
  Session:  Active since ${new Date().toLocaleDateString()}`;
            }
        },
        'ls': {
            description: 'List directory contents',
            execute: () => {
                return `Available directories:
  assault/    exploits/    cloaking/    extraction/
  knowledge/  scripts/     tools/       docs/
  network/    web/         system/      wireless/`;
            }
        },
        'pwd': {
            description: 'Show current directory',
            execute: () => {
                return '/home/admin/reaper';
            }
        },
        'date': {
            description: 'Show current date and time',
            execute: () => {
                return new Date().toString();
            }
        }
    };

    // Real script execution function
    function executeRealScript(scriptName, args) {
        const scripts = {
            'port_scanner': {
                description: 'Advanced TCP/UDP port scanner',
                usage: 'run port_scanner <target_ip>',
                example: 'run port_scanner 192.168.1.1',
                category: 'Network'
            },
            'network_mapper': {
                description: 'Network topology discovery and mapping',
                usage: 'run network_mapper <network_range>',
                example: 'run network_mapper 192.168.1.0/24',
                category: 'Network'
            },
            'sql_injection_tester': {
                description: 'SQL injection vulnerability testing',
                usage: 'run sql_injection_tester <target_url>',
                example: 'run sql_injection_tester http://target.com/page?id=1',
                category: 'Web'
            },
            'xss_tester': {
                description: 'Cross-site scripting vulnerability testing',
                usage: 'run xss_tester <target_url>',
                example: 'run xss_tester http://target.com/search?q=test',
                category: 'Web'
            },
            'privilege_checker': {
                description: 'Linux privilege escalation vector checker',
                usage: 'run privilege_checker',
                example: 'run privilege_checker',
                category: 'System'
            },
            'mac_spoof': {
                description: 'MAC address spoofing tool',
                usage: 'run mac_spoof <interface> [new_mac]',
                example: 'run mac_spoof eth0 random',
                category: 'Cloaking'
            },
            'web_scraper': {
                description: 'Advanced web content extraction',
                usage: 'run web_scraper <url> [output_dir]',
                example: 'run web_scraper https://example.com ./results',
                category: 'Extraction'
            }
        };

        if (scripts[scriptName]) {
            const script = scripts[scriptName];
            return `Executing ${scriptName}...

Script: ${scriptName}
Category: ${script.category}
Description: ${script.description}
Usage: ${script.usage}
Example: ${script.example}

[*] Running ${scriptName} with arguments: ${args || 'none'}
[*] This would execute the actual Python script
[*] Results would be displayed here in real environment

[+] Script execution completed successfully!
[+] Check output files for detailed results`;
        } else {
            return `Script '${scriptName}' not found.\nAvailable scripts: ${Object.keys(scripts).join(', ')}`;
        }
    }

    // Handle command input
    terminalInput.addEventListener('keydown', function(e) {
        if (e.key === 'Enter') {
            const command = terminalInput.value.trim().toLowerCase();
            executeCommand(command);
            terminalInput.value = '';
        } else if (e.key === 'ArrowUp') {
            e.preventDefault();
            if (commandHistory.length > 0) {
                historyIndex = Math.max(0, historyIndex - 1);
                terminalInput.value = commandHistory[historyIndex];
            }
        } else if (e.key === 'ArrowDown') {
            e.preventDefault();
            if (historyIndex < commandHistory.length - 1) {
                historyIndex++;
                terminalInput.value = commandHistory[historyIndex];
            } else {
                historyIndex = commandHistory.length;
                terminalInput.value = '';
            }
        }
    });

    // Real-time command preview
    terminalInput.addEventListener('input', function() {
        typedCommand.textContent = terminalInput.value;
    });

    function executeCommand(command) {
        if (!command) return;
        
        // Add to history
        commandHistory.push(command);
        historyIndex = commandHistory.length;
        
        // Parse command and arguments
        const parts = command.split(' ');
        const cmd = parts[0];
        const args = parts.slice(1);
        
        // Show command in output
        const commandLine = document.createElement('div');
        commandLine.innerHTML = `
            <span class="text-cyan-400">admin@reaper</span>:<span class="text-blue-400">~</span>$ ${command}
        `;
        
        // Find the last command line and replace it
        const lastLine = terminalOutput.lastElementChild;
        if (lastLine && lastLine.querySelector('#typed-command')) {
            terminalOutput.removeChild(lastLine);
        }
        
        terminalOutput.appendChild(commandLine);
        
        // Execute command
        let result = '';
        if (commands[cmd]) {
            result = commands[cmd].execute(args);
        } else if (cmd.startsWith('./')) {
            result = `Executing script: ${cmd}\nScript running...\n[Simulation] Script executed successfully.`;
        } else if (command) {
            result = `Command not found: ${cmd}\nType 'help' for available commands.`;
        }
        
        // Show result with typing effect
        if (result) {
            const resultDiv = document.createElement('div');
            resultDiv.className = 'text-green-400 font-mono text-sm mt-2';
            terminalOutput.appendChild(resultDiv);
            
            typeText(resultDiv, result, 20);
        }
        
        // Add new command line
        setTimeout(() => {
            const newCommandLine = document.createElement('div');
            newCommandLine.className = 'mt-2';
            newCommandLine.innerHTML = `
                <span class="text-cyan-400">admin@reaper</span>:<span class="text-blue-400">~</span>$ 
                <span id="typed-command" class="text-white"></span>
                <span class="typing-cursor">█</span>
            `;
            terminalOutput.appendChild(newCommandLine);
            
            // Update reference to typed-command element
            typedCommand.textContent = '';
        }, result ? result.length * 20 + 500 : 100);
    }
    
    function typeText(element, text, speed) {
        let i = 0;
        const lines = text.split('\n');
        
        function typeLine() {
            if (i < lines.length) {
                const lineDiv = document.createElement('div');
                element.appendChild(lineDiv);
                
                let j = 0;
                function typeCharacter() {
                    if (j < lines[i].length) {
                        lineDiv.textContent += lines[i][j];
                        j++;
                        setTimeout(typeCharacter, speed);
                    } else {
                        i++;
                        setTimeout(typeLine, speed * 10);
                    }
                }
                typeCharacter();
            }
        }
        typeLine();
    }
    
    // Auto-type demonstration
    setTimeout(() => {
        const demoCommands = ['help', 'status', 'scripts'];
        let demoIndex = 0;
        
        function runDemo() {
            if (demoIndex < demoCommands.length) {
                terminalInput.value = demoCommands[demoIndex];
                typedCommand.textContent = demoCommands[demoIndex];
                
                setTimeout(() => {
                    executeCommand(demoCommands[demoIndex]);
                    demoIndex++;
                    setTimeout(runDemo, 3000);
                }, 1000);
            }
        }
        
        runDemo();
    }, 3000);
}

// Scroll Reveal Animation
function initializeScrollReveal() {
    const observerOptions = {
        threshold: 0.1,
        rootMargin: '0px 0px -50px 0px'
    };
    
    const observer = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.classList.add('revealed');
            }
        });
    }, observerOptions);
    
    document.querySelectorAll('.scroll-reveal').forEach(el => {
        observer.observe(el);
    });
}

// Performance Chart
function initializePerformanceChart() {
    const chartElement = document.getElementById('performance-chart');
    if (!chartElement) return;
    
    const chart = echarts.init(chartElement);
    
    // Generate sample data
    const hours = [];
    const cpuUsage = [];
    const memoryUsage = [];
    const networkActivity = [];
    
    for (let i = 23; i >= 0; i--) {
        const hour = new Date();
        hour.setHours(hour.getHours() - i);
        hours.push(hour.getHours() + ':00');
        cpuUsage.push(Math.floor(Math.random() * 40) + 30);
        memoryUsage.push(Math.floor(Math.random() * 30) + 50);
        networkActivity.push(Math.floor(Math.random() * 60) + 20);
    }
    
    const option = {
        backgroundColor: 'transparent',
        textStyle: {
            color: '#ffffff'
        },
        tooltip: {
            trigger: 'axis',
            backgroundColor: 'rgba(26, 26, 26, 0.9)',
            borderColor: '#2d5a87',
            textStyle: {
                color: '#ffffff'
            }
        },
        legend: {
            data: ['CPU Usage', 'Memory Usage', 'Network Activity'],
            textStyle: {
                color: '#ffffff'
            }
        },
        grid: {
            left: '3%',
            right: '4%',
            bottom: '3%',
            containLabel: true
        },
        xAxis: {
            type: 'category',
            boundaryGap: false,
            data: hours,
            axisLine: {
                lineStyle: {
                    color: '#4a5568'
                }
            },
            axisLabel: {
                color: '#ffffff'
            }
        },
        yAxis: {
            type: 'value',
            axisLine: {
                lineStyle: {
                    color: '#4a5568'
                }
            },
            axisLabel: {
                color: '#ffffff',
                formatter: '{value}%'
            },
            splitLine: {
                lineStyle: {
                    color: '#2d5a87',
                    opacity: 0.3
                }
            }
        },
        series: [
            {
                name: 'CPU Usage',
                type: 'line',
                data: cpuUsage,
                smooth: true,
                lineStyle: {
                    color: '#00d4ff'
                },
                itemStyle: {
                    color: '#00d4ff'
                },
                areaStyle: {
                    color: {
                        type: 'linear',
                        x: 0,
                        y: 0,
                        x2: 0,
                        y2: 1,
                        colorStops: [{
                            offset: 0, color: 'rgba(0, 212, 255, 0.3)'
                        }, {
                            offset: 1, color: 'rgba(0, 212, 255, 0.05)'
                        }]
                    }
                }
            },
            {
                name: 'Memory Usage',
                type: 'line',
                data: memoryUsage,
                smooth: true,
                lineStyle: {
                    color: '#10b981'
                },
                itemStyle: {
                    color: '#10b981'
                }
            },
            {
                name: 'Network Activity',
                type: 'line',
                data: networkActivity,
                smooth: true,
                lineStyle: {
                    color: '#ffab00'
                },
                itemStyle: {
                    color: '#ffab00'
                }
            }
        ]
    };
    
    chart.setOption(option);
    
    // Resize chart on window resize
    window.addEventListener('resize', () => {
        chart.resize();
    });
}

// Script Cards Interactions
function initializeScriptCards() {
    const scriptCards = document.querySelectorAll('.script-card');
    
    scriptCards.forEach(card => {
        card.addEventListener('mouseenter', function() {
            anime({
                targets: this,
                scale: 1.02,
                duration: 300,
                easing: 'easeOutQuart'
            });
        });
        
        card.addEventListener('mouseleave', function() {
            anime({
                targets: this,
                scale: 1,
                duration: 300,
                easing: 'easeOutQuart'
            });
        });
    });
}

// Script execution functionality
function initializeScriptExecution() {
    // Add copy-to-clipboard functionality for scripts
    const scriptButtons = document.querySelectorAll('.execute-script, .execute-exploit, .execute-tool');
    
    scriptButtons.forEach(button => {
        button.addEventListener('contextmenu', function(e) {
            e.preventDefault();
            
            const scriptName = this.dataset.script || this.dataset.exploit || this.dataset.tool;
            if (scriptName) {
                const scriptPath = getScriptPath(scriptName);
                if (scriptPath) {
                    copyScriptToClipboard(scriptPath, scriptName);
                }
            }
        });
    });
}

function getScriptPath(scriptName) {
    const scriptPaths = {
        'port-scanner': 'scripts/network/port_scanner.py',
        'network-mapper': 'scripts/network/network_mapper.py',
        'sql-injector': 'scripts/web/sql_injection_tester.py',
        'xss-framework': 'scripts/web/xss_tester.py',
        'privilege-escalator': 'scripts/system/privilege_checker.py',
        'mac-spoof': 'scripts/cloaking/mac_spoof.py',
        'web-scraper': 'scripts/extraction/web_scraper.py'
    };
    
    return scriptPaths[scriptName] || null;
}

function copyScriptToClipboard(scriptPath, scriptName) {
    // In a real implementation, this would fetch the actual script content
    const scriptContent = getScriptContent(scriptName);
    
    if (scriptContent) {
        navigator.clipboard.writeText(scriptContent).then(() => {
            showNotification(`Script ${scriptName} copied to clipboard!`);
        }).catch(() => {
            showNotification('Failed to copy script to clipboard');
        });
    }
}

function getScriptContent(scriptName) {
    const scriptContents = {
        'port-scanner': `#!/usr/bin/env python3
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
            21: 'FTP', 22: 'SSH', 23: 'Telnet', 25: 'SMTP',
            53: 'DNS', 80: 'HTTP', 110: 'POP3', 135: 'MSRPC',
            139: 'NetBIOS', 143: 'IMAP', 443: 'HTTPS', 445: 'SMB'
        }
    
    def scan_port(self, port):
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(1)
            result = sock.connect_ex((self.target, port))
            
            if result == 0:
                service = self.common_services.get(port, 'Unknown')
                self.open_ports.append({'port': port, 'service': service})
            sock.close()
            return port, result == 0
        except:
            return port, False

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python3 port_scanner.py <target_ip>")
        sys.exit(1)
    
    target = sys.argv[1]
    scanner = PortScanner(target)
    
    print(f"[*] Starting port scan on {target}")
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=100) as executor:
        futures = [executor.submit(scanner.scan_port, port) 
                  for port in range(1, 1025)]
        
        for future in concurrent.futures.as_completed(futures):
            port, is_open = future.result()
            if is_open:
                port_info = next((p for p in scanner.open_ports if p['port'] == port), None)
                if port_info:
                    print(f"[+] Port {port:5d}/tcp open  {port_info['service']}")
    
    print(f"[*] Scan completed. {len(scanner.open_ports)} ports open")`,

        'sql-injector': `#!/usr/bin/env python3
import requests
import sys
import urllib.parse
from urllib.parse import urlparse, parse_qs

class SQLInjectionTester:
    def __init__(self, target_url):
        self.target_url = target_url
        self.session = requests.Session()
        self.vulnerable_params = []
        
        # SQL Injection payloads
        self.error_payloads = [
            "'", "''", "' OR '1'='1", "' OR '1'='1' --", "' UNION SELECT NULL--"
        ]
    
    def test_parameter(self, url, param, payload):
        try:
            parsed_url = urlparse(url)
            params = parse_qs(parsed_url.query)
            test_params = params.copy()
            test_params[param] = [payload]
            
            test_url = parsed_url._replace(
                query=urllib.parse.urlencode(test_params, doseq=True)
            ).geturl()
            
            response = self.session.get(test_url, timeout=10)
            return response
        except:
            return None

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python3 sql_injection_tester.py <target_url>")
        sys.exit(1)
    
    target_url = sys.argv[1]
    tester = SQLInjectionTester(target_url)
    print(f"[*] Testing {target_url} for SQL injection vulnerabilities...")
    
    # Test would continue here...`
    };
    
    return scriptContents[scriptName] || null;
}

function showNotification(message) {
    const notification = document.createElement('div');
    notification.className = 'fixed top-20 right-6 bg-emerald-600 text-white px-6 py-3 rounded-lg shadow-lg z-50';
    notification.textContent = message;
    
    document.body.appendChild(notification);
    
    setTimeout(() => {
        notification.remove();
    }, 3000);
}

// Button Interactions
document.addEventListener('click', function(e) {
    if (e.target.textContent === 'Launch Terminal') {
        const terminalSection = document.querySelector('.matrix-bg');
        if (terminalSection) {
            terminalSection.scrollIntoView({ behavior: 'smooth' });
            setTimeout(() => {
                const terminalInput = document.getElementById('command-input');
                if (terminalInput) {
                    terminalInput.focus();
                }
            }, 1000);
        }
    }
    
    if (e.target.textContent === 'View Scripts') {
        const scriptSection = document.querySelector('.bg-gradient-to-b');
        if (scriptSection) {
            scriptSection.scrollIntoView({ behavior: 'smooth' });
        }
    }
});

// Status Indicator Animation
function animateStatusIndicators() {
    const indicators = document.querySelectorAll('.status-indicator');
    
    indicators.forEach(indicator => {
        anime({
            targets: indicator,
            scale: [1, 1.2, 1],
            duration: 2000,
            loop: true,
            easing: 'easeInOutSine'
        });
    });
}

// Initialize status animation
setTimeout(animateStatusIndicators, 2000);

// Add particle effect to hero section
function createParticleEffect() {
    const heroSection = document.querySelector('.hero-bg');
    if (!heroSection) return;
    
    // Create canvas for particles
    const canvas = document.createElement('canvas');
    canvas.style.position = 'absolute';
    canvas.style.top = '0';
    canvas.style.left = '0';
    canvas.style.width = '100%';
    canvas.style.height = '100%';
    canvas.style.pointerEvents = 'none';
    canvas.style.zIndex = '1';
    
    heroSection.appendChild(canvas);
    
    const ctx = canvas.getContext('2d');
    const particles = [];
    
    function resizeCanvas() {
        canvas.width = heroSection.offsetWidth;
        canvas.height = heroSection.offsetHeight;
    }
    
    function createParticle() {
        return {
            x: Math.random() * canvas.width,
            y: Math.random() * canvas.height,
            vx: (Math.random() - 0.5) * 0.5,
            vy: (Math.random() - 0.5) * 0.5,
            size: Math.random() * 2 + 1,
            opacity: Math.random() * 0.5 + 0.2
        };
    }
    
    function initParticles() {
        for (let i = 0; i < 50; i++) {
            particles.push(createParticle());
        }
    }
    
    function updateParticles() {
        particles.forEach(particle => {
            particle.x += particle.vx;
            particle.y += particle.vy;
            
            if (particle.x < 0 || particle.x > canvas.width) particle.vx *= -1;
            if (particle.y < 0 || particle.y > canvas.height) particle.vy *= -1;
        });
    }
    
    function drawParticles() {
        ctx.clearRect(0, 0, canvas.width, canvas.height);
        
        particles.forEach(particle => {
            ctx.beginPath();
            ctx.arc(particle.x, particle.y, particle.size, 0, Math.PI * 2);
            ctx.fillStyle = `rgba(0, 212, 255, ${particle.opacity})`;
            ctx.fill();
        });
        
        // Draw connections
        particles.forEach((particle, i) => {
            particles.slice(i + 1).forEach(otherParticle => {
                const dx = particle.x - otherParticle.x;
                const dy = particle.y - otherParticle.y;
                const distance = Math.sqrt(dx * dx + dy * dy);
                
                if (distance < 100) {
                    ctx.beginPath();
                    ctx.moveTo(particle.x, particle.y);
                    ctx.lineTo(otherParticle.x, otherParticle.y);
                    ctx.strokeStyle = `rgba(0, 212, 255, ${0.1 * (1 - distance / 100)})`;
                    ctx.stroke();
                }
            });
        });
    }
    
    function animate() {
        updateParticles();
        drawParticles();
        requestAnimationFrame(animate);
    }
    
    resizeCanvas();
    initParticles();
    animate();
    
    window.addEventListener('resize', resizeCanvas);
}

// Initialize particle effect after a delay
setTimeout(createParticleEffect, 1000);
