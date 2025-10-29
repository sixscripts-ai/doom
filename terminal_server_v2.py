#!/usr/bin/env python3
"""
REAPER Terminal Server v2
Enhanced WebSocket-based terminal server with external access support
"""

import asyncio
import websockets
import json
import subprocess
import os
import time
import signal
from pathlib import Path

class TerminalServer:
    def __init__(self):
        self.active_connections = set()
        self.command_whitelist = {
            'ls', 'cd', 'pwd', 'cat', 'head', 'tail', 'grep', 'find', 'tree',
            'ps', 'top', 'whoami', 'date', 'echo', 'clear', 'help',
            'python3', 'python', 'bash', 'sh', 'curl', 'wget', 'ping',
            'nmap', 'dig', 'whois', 'netstat', 'ss', 'awk', 'sed', 'wc',
            'sort', 'uniq', 'cut', 'tr', 'chmod', 'touch', 'mkdir', 'rmdir'
        }
        self.sessions = {}  # Track per-connection state
        
    async def handle_connection(self, websocket, path):
        """Handle new WebSocket connection"""
        session_id = id(websocket)
        self.active_connections.add(websocket)
        self.sessions[session_id] = {
            'current_directory': '/workspace/project',
            'history': [],
            'start_time': time.time()
        }
        
        client_info = f"{websocket.remote_address[0]}:{websocket.remote_address[1]}"
        print(f"New terminal connection from {client_info} (session: {session_id})")
        
        try:
            # Send welcome message
            await websocket.send(json.dumps({
                'type': 'output',
                'data': f'\r\n\x1b[32m[REAPER]\x1b[0m Terminal server connected (session: {session_id})\r\n'
            }))
            
            # Send initial prompt
            await self.send_prompt(websocket, session_id)
            
            async for message in websocket:
                try:
                    data = json.loads(message)
                    await self.handle_command(websocket, session_id, data)
                except json.JSONDecodeError:
                    await websocket.send(json.dumps({
                        'type': 'error',
                        'data': 'Invalid JSON message'
                    }))
                except Exception as e:
                    await websocket.send(json.dumps({
                        'type': 'error',
                        'data': f'Error processing command: {str(e)}'
                    }))
                    
        except websockets.exceptions.ConnectionClosed:
            pass
        except Exception as e:
            print(f"Connection error: {e}")
        finally:
            self.active_connections.discard(websocket)
            if session_id in self.sessions:
                del self.sessions[session_id]
            print(f"Terminal connection closed: {client_info}")
    
    async def send_prompt(self, websocket, session_id):
        """Send terminal prompt"""
        current_dir = self.sessions[session_id]['current_directory']
        short_path = current_dir.replace('/workspace/project', '~')
        prompt = f'\x1b[36mreaper@terminal\x1b[0m:\x1b[34m{short_path}\x1b[0m$ '
        await websocket.send(json.dumps({
            'type': 'prompt',
            'data': prompt
        }))
    
    async def handle_command(self, websocket, session_id, data):
        """Process terminal command"""
        command = data.get('command', '').strip()
        
        if not command:
            await self.send_prompt(websocket, session_id)
            return
        
        # Add to history
        self.sessions[session_id]['history'].append({
            'command': command,
            'timestamp': time.time()
        })
        
        # Parse command
        parts = command.split()
        if not parts:
            await self.send_prompt(websocket, session_id)
            return
            
        cmd = parts[0].lower()
        args = parts[1:] if len(parts) > 1 else []
        
        # Handle built-in commands
        if cmd == 'cd':
            await self.handle_cd(websocket, session_id, args)
        elif cmd == 'pwd':
            current_dir = self.sessions[session_id]['current_directory']
            await websocket.send(json.dumps({
                'type': 'output',
                'data': f'{current_dir}\r\n'
            }))
            await self.send_prompt(websocket, session_id)
        elif cmd == 'clear':
            await websocket.send(json.dumps({
                'type': 'clear',
                'data': ''
            }))
            await self.send_prompt(websocket, session_id)
        elif cmd == 'help':
            await self.send_help(websocket)
            await self.send_prompt(websocket, session_id)
        elif cmd == 'history':
            await self.show_history(websocket, session_id)
            await self.send_prompt(websocket, session_id)
        elif cmd == 'exit' or cmd == 'quit':
            await websocket.send(json.dumps({
                'type': 'output',
                'data': '\r\n\x1b[33mGoodbye!\x1b[0m\r\n'
            }))
            await websocket.close()
        elif cmd in self.command_whitelist:
            await self.execute_command(websocket, session_id, command)
            await self.send_prompt(websocket, session_id)
        else:
            await websocket.send(json.dumps({
                'type': 'output',
                'data': f'\r\n\x1b[31mCommand not allowed: {cmd}\x1b[0m\r\n'
            }))
            await self.send_prompt(websocket, session_id)
    
    async def handle_cd(self, websocket, session_id, args):
        """Handle directory change"""
        current_dir = self.sessions[session_id]['current_directory']
        
        if not args:
            target = '/workspace/project'
        else:
            target = args[0]
            
        # Handle special cases
        if target == '~':
            target = '/workspace/project'
        elif target == '..':
            target = os.path.dirname(current_dir)
        elif target == '.':
            target = current_dir
        elif not target.startswith('/'):
            target = os.path.join(current_dir, target)
            
        new_path = os.path.abspath(target)
        
        # Security check - don't allow going outside project
        if not new_path.startswith('/workspace/project'):
            await websocket.send(json.dumps({
                'type': 'output',
                'data': '\r\n\x1b[31mAccess denied: Cannot navigate outside project directory\x1b[0m\r\n'
            }))
        elif os.path.isdir(new_path):
            self.sessions[session_id]['current_directory'] = new_path
        else:
            await websocket.send(json.dumps({
                'type': 'output',
                'data': f'\r\n\x1b[31mcd: {args[0] if args else "~"}: No such file or directory\x1b[0m\r\n'
            }))
        
        await self.send_prompt(websocket, session_id)
    
    async def execute_command(self, websocket, session_id, command):
        """Execute whitelisted command"""
        current_dir = self.sessions[session_id]['current_directory']
        
        try:
            # Set timeout for command execution
            timeout = 60 if command.startswith(('python', 'bash', 'sh', 'nmap')) else 30
            
            # Create process
            process = await asyncio.create_subprocess_shell(
                command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=current_dir,
                env=self.get_safe_environment()
            )
            
            # Read output and errors concurrently
            try:
                stdout, stderr = await asyncio.wait_for(
                    process.communicate(), 
                    timeout=timeout
                )
                
                # Send stdout
                if stdout:
                    output = stdout.decode('utf-8', errors='replace')
                    await websocket.send(json.dumps({
                        'type': 'output',
                        'data': output
                    }))
                
                # Send stderr in red
                if stderr:
                    error_output = stderr.decode('utf-8', errors='replace')
                    await websocket.send(json.dumps({
                        'type': 'output',
                        'data': f'\x1b[31m{error_output}\x1b[0m'
                    }))
                
                # Send return code if non-zero
                if process.returncode != 0:
                    await websocket.send(json.dumps({
                        'type': 'output',
                        'data': f'\r\n\x1b[31m[Process exited with code {process.returncode}]\x1b[0m\r\n'
                    }))
                    
            except asyncio.TimeoutError:
                await websocket.send(json.dumps({
                    'type': 'output',
                    'data': f'\r\n\x1b[31mCommand timed out after {timeout} seconds\x1b[0m\r\n'
                }))
                try:
                    process.terminate()
                    await asyncio.sleep(2)
                    if process.returncode is None:
                        process.kill()
                except:
                    pass
                    
        except Exception as e:
            await websocket.send(json.dumps({
                'type': 'output',
                'data': f'\r\n\x1b[31mError executing command: {str(e)}\x1b[0m\r\n'
            }))
    
    async def show_history(self, websocket, session_id):
        """Show command history"""
        history = self.sessions[session_id]['history']
        if not history:
            await websocket.send(json.dumps({
                'type': 'output',
                'data': '\r\n\x1b[33mNo command history\x1b[0m\r\n'
            }))
            return
        
        output = '\r\n\x1b[1;32mCommand History:\x1b[0m\r\n'
        for i, entry in enumerate(history[-20:], 1):  # Show last 20 commands
            timestamp = time.strftime('%H:%M:%S', time.localtime(entry['timestamp']))
            output += f'  \x1b[33m{i:2d}\x1b[0m  {timestamp}  {entry["command"]}\r\n'
        
        await websocket.send(json.dumps({
            'type': 'output',
            'data': output
        }))
    
    def get_safe_environment(self):
        """Get sanitized environment variables"""
        return {
            'PATH': '/usr/local/bin:/usr/bin:/bin:/usr/local/sbin:/usr/sbin:/sbin',
            'HOME': '/workspace/project',
            'USER': 'reaper',
            'SHELL': '/bin/bash',
            'TERM': 'xterm-256color',
            'LANG': 'en_US.UTF-8',
            'LC_ALL': 'en_US.UTF-8',
            'PYTHONPATH': '/workspace/project'
        }
    
    async def send_help(self, websocket):
        """Send help information"""
        help_text = """
\r\n\x1b[1;32mREAPER Terminal Commands:\x1b[0m\r
  \x1b[33mls [dir]\x1b[0m     - List directory contents\r
  \x1b[33mcd <dir>\x1b[0m     - Change directory (use ~ for home, .. for parent)\r
  \x1b[33mpwd\x1b[0m          - Show current directory\r
  \x1b[33mcat <file>\x1b[0m   - Display file contents\r
  \x1b[33mhead/tail <file>\x1b[0m - Show first/last lines of file\r
  \x1b[33mgrep <pattern> <file>\x1b[0m - Search text patterns\r
  \x1b[33mfind <path> -name <pattern>\x1b[0m - Find files\r
  \x1b[33mtree [dir]\x1b[0m   - Show directory tree\r
  \x1b[33mpython3 <script>\x1b[0m - Run Python scripts\r
  \x1b[33mbash <script>\x1b[0m - Run bash scripts\r
  \x1b[33mping <host>\x1b[0m  - Ping network host\r
  \x1b[33mcurl <url>\x1b[0m   - Make HTTP requests\r
  \x1b[33mnmap <target>\x1b[0m - Network scanning (if installed)\r
  \x1b[33mps\x1b[0m           - Show running processes\r
  \x1b[33mwhoami\x1b[0m       - Show current user\r
  \x1b[33mdate\x1b[0m         - Show current date/time\r
  \x1b[33mhistory\x1b[0m      - Show command history\r
  \x1b[33mclear\x1b[0m        - Clear terminal\r
  \x1b[33mexit/quit\x1b[0m    - Close terminal session\r
  \x1b[33mhelp\x1b[0m         - Show this help\r
\r\n\x1b[36mTip:\x1b[0m Use Ctrl+C to interrupt running commands\r
\r\n"""
        
        await websocket.send(json.dumps({
            'type': 'output',
            'data': help_text
        }))

async def main():
    """Start the terminal server"""
    server = TerminalServer()
    
    print("Starting REAPER Terminal Server v2...")
    print("Listening on all interfaces (0.0.0.0:8765)")
    print("WebSocket endpoint: ws://localhost:8765 (local)")
    print("External access: ws://your-domain:8765")
    
    # Start WebSocket server with configuration for external access
    start_server = websockets.serve(
        server.handle_connection,
        "0.0.0.0",  # Listen on all interfaces
        8765,
        ping_interval=30,
        ping_timeout=10,
        max_size=1024*1024,  # 1MB max message size
        compression=None     # Disable compression for better performance
    )
    
    await start_server
    print("Terminal server started successfully!")
    print(f"Ready to accept connections. Active: {len(server.active_connections)}")
    
    # Keep server running and show periodic stats
    try:
        while True:
            await asyncio.sleep(60)  # Check every minute
            if server.active_connections:
                print(f"Active connections: {len(server.active_connections)}")
    except KeyboardInterrupt:
        print("\nShutting down terminal server...")
        # Close all active connections gracefully
        if server.active_connections:
            await asyncio.gather(
                *[conn.close() for conn in server.active_connections],
                return_exceptions=True
            )

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nTerminal server stopped.")