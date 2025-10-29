#!/usr/bin/env python3
"""
REAPER Terminal WebSocket Server
Provides real terminal functionality through WebSocket connection
"""
import asyncio
import websockets
import subprocess
import os
import json
import pty
import select
import termios
import struct
import fcntl
import signal
from pathlib import Path

class TerminalServer:
    def __init__(self):
        self.clients = set()
        self.processes = {}
        
    async def register_client(self, websocket):
        """Register a new client connection"""
        self.clients.add(websocket)
        print(f"Client connected: {websocket.remote_address}")
        
        # Send welcome message
        welcome_msg = "\r\n\x1b[36m╔══════════════════════════════════════════════════════════════╗\x1b[0m\r\n"
        welcome_msg += "\x1b[36m║\x1b[0m                    \x1b[1;32mREAPER TERMINAL v2.1\x1b[0m                    \x1b[36m║\x1b[0m\r\n"
        welcome_msg += "\x1b[36m║\x1b[0m              Advanced Cybersecurity Platform              \x1b[36m║\x1b[0m\r\n"
        welcome_msg += "\x1b[36m╚══════════════════════════════════════════════════════════════╝\x1b[0m\r\n\r\n"
        welcome_msg += "\x1b[33mWelcome to REAPER Terminal Server!\x1b[0m\r\n"
        welcome_msg += "Type \x1b[32mhelp\x1b[0m for available commands or \x1b[32mscripts\x1b[0m to browse tools.\r\n\r\n"
        welcome_msg += "\x1b[36mreaper@terminal\x1b[0m:\x1b[34m/workspace/project\x1b[0m$ "
        
        await websocket.send(welcome_msg)
        
    async def unregister_client(self, websocket):
        """Unregister a client connection"""
        self.clients.discard(websocket)
        if websocket in self.processes:
            # Clean up any running processes
            try:
                self.processes[websocket].terminate()
                del self.processes[websocket]
            except:
                pass
        print(f"Client disconnected: {websocket.remote_address}")
        
    async def handle_command(self, websocket, command):
        """Handle incoming commands from clients"""
        command = command.strip()
        if not command:
            await websocket.send("\x1b[36mreaper@terminal\x1b[0m:\x1b[34m/workspace/project\x1b[0m$ ")
            return
            
        # Parse command
        args = command.split()
        cmd = args[0].lower()
        
        try:
            if cmd == 'help':
                await self.send_help(websocket)
            elif cmd == 'clear':
                await websocket.send('\x1b[2J\x1b[H')
            elif cmd == 'scripts':
                await self.list_scripts(websocket)
            elif cmd == 'ls':
                await self.list_directory(websocket, args[1:])
            elif cmd == 'pwd':
                await websocket.send(f"{os.getcwd()}\r\n")
            elif cmd == 'cd':
                await self.change_directory(websocket, args[1:])
            elif cmd == 'cat':
                await self.cat_file(websocket, args[1:])
            elif cmd == 'whoami':
                await websocket.send("reaper\r\n")
            elif cmd == 'date':
                result = subprocess.run(['date'], capture_output=True, text=True)
                await websocket.send(f"{result.stdout}")
            elif cmd == 'echo':
                await websocket.send(' '.join(args[1:]) + '\r\n')
            elif cmd in ['python3', 'python']:
                await self.run_python(websocket, args[1:])
            elif cmd == 'bash':
                await self.run_bash(websocket, args[1:])
            elif cmd == 'ps':
                await self.list_processes(websocket)
            elif cmd == 'tree':
                await self.show_tree(websocket, args[1:])
            else:
                # Try to execute as system command
                await self.execute_system_command(websocket, command)
                
        except Exception as e:
            await websocket.send(f"\x1b[31mError: {str(e)}\x1b[0m\r\n")
            
        # Send prompt
        await websocket.send("\x1b[36mreaper@terminal\x1b[0m:\x1b[34m" + os.getcwd().replace('/workspace/project', '~') + "\x1b[0m$ ")
        
    async def send_help(self, websocket):
        """Send help information"""
        help_text = "\r\n\x1b[1;32mREAPER Terminal Commands:\x1b[0m\r\n"
        help_text += "  \x1b[33mhelp\x1b[0m      - Show this help message\r\n"
        help_text += "  \x1b[33mclear\x1b[0m     - Clear the terminal\r\n"
        help_text += "  \x1b[33mscripts\x1b[0m   - List available script categories\r\n"
        help_text += "  \x1b[33mls [dir]\x1b[0m  - List directory contents\r\n"
        help_text += "  \x1b[33mcd <dir>\x1b[0m  - Change directory\r\n"
        help_text += "  \x1b[33mpwd\x1b[0m       - Show current directory\r\n"
        help_text += "  \x1b[33mcat <file>\x1b[0m - Display file contents\r\n"
        help_text += "  \x1b[33mwhoami\x1b[0m    - Show current user\r\n"
        help_text += "  \x1b[33mdate\x1b[0m      - Show current date and time\r\n"
        help_text += "  \x1b[33mecho <text>\x1b[0m - Echo text to terminal\r\n"
        help_text += "  \x1b[33mpython3\x1b[0m   - Run Python scripts\r\n"
        help_text += "  \x1b[33mbash\x1b[0m      - Run bash scripts\r\n"
        help_text += "  \x1b[33mps\x1b[0m        - List running processes\r\n"
        help_text += "  \x1b[33mtree\x1b[0m      - Show directory tree\r\n"
        help_text += "\r\n\x1b[36mNote:\x1b[0m Most standard Unix commands are supported.\r\n"
        await websocket.send(help_text)
        
    async def list_scripts(self, websocket):
        """List available script categories"""
        scripts_text = "\r\n\x1b[1;32mAvailable Script Categories:\x1b[0m\r\n"
        
        script_dir = Path("/workspace/project/scripts")
        if script_dir.exists():
            for category in sorted(script_dir.iterdir()):
                if category.is_dir() and not category.name.startswith('.'):
                    # Count scripts in category
                    script_count = len([f for f in category.iterdir() if f.suffix in ['.py', '.sh', '.ps1', '.bat']])
                    scripts_text += f"  \x1b[33m{category.name}/\x1b[0m ({script_count} scripts)\r\n"
                    
        scripts_text += "\r\n\x1b[36mTip:\x1b[0m Use 'cd scripts/<category>' to browse specific categories.\r\n"
        await websocket.send(scripts_text)
        
    async def list_directory(self, websocket, args):
        """List directory contents"""
        try:
            path = args[0] if args else '.'
            result = subprocess.run(['ls', '-la', '--color=always', path], 
                                  capture_output=True, text=True, cwd=os.getcwd())
            if result.returncode == 0:
                await websocket.send(result.stdout)
            else:
                await websocket.send(f"\x1b[31mls: {result.stderr.strip()}\x1b[0m\r\n")
        except Exception as e:
            await websocket.send(f"\x1b[31mError: {str(e)}\x1b[0m\r\n")
            
    async def change_directory(self, websocket, args):
        """Change current directory"""
        try:
            if not args:
                target = "/workspace/project"
            else:
                target = args[0]
                if not os.path.isabs(target):
                    target = os.path.join(os.getcwd(), target)
                    
            os.chdir(target)
            await websocket.send(f"Changed to: {os.getcwd()}\r\n")
        except Exception as e:
            await websocket.send(f"\x1b[31mcd: {str(e)}\x1b[0m\r\n")
            
    async def cat_file(self, websocket, args):
        """Display file contents"""
        if not args:
            await websocket.send("Usage: cat <filename>\r\n")
            return
            
        try:
            filepath = args[0]
            if not os.path.isabs(filepath):
                filepath = os.path.join(os.getcwd(), filepath)
                
            with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
                # Limit output size
                if len(content) > 10000:
                    content = content[:10000] + "\r\n\x1b[33m... (file truncated)\x1b[0m\r\n"
                await websocket.send(content)
        except Exception as e:
            await websocket.send(f"\x1b[31mcat: {str(e)}\x1b[0m\r\n")
            
    async def run_python(self, websocket, args):
        """Run Python scripts"""
        if not args:
            await websocket.send("Python 3.9.2 (default, Feb 28 2021, 17:03:44)\r\n")
            await websocket.send("Interactive Python mode not supported in web terminal.\r\n")
            await websocket.send("Use: python3 <script.py> to run scripts.\r\n")
            return
            
        try:
            script_path = args[0]
            if not os.path.isabs(script_path):
                script_path = os.path.join(os.getcwd(), script_path)
                
            if not os.path.exists(script_path):
                await websocket.send(f"\x1b[31mFile not found: {script_path}\x1b[0m\r\n")
                return
                
            await websocket.send(f"\x1b[32mExecuting: python3 {script_path}\x1b[0m\r\n")
            
            # Run with timeout
            result = subprocess.run(['python3', script_path] + args[1:], 
                                  capture_output=True, text=True, 
                                  timeout=30, cwd=os.getcwd())
            
            if result.stdout:
                await websocket.send(result.stdout)
            if result.stderr:
                await websocket.send(f"\x1b[31m{result.stderr}\x1b[0m")
                
        except subprocess.TimeoutExpired:
            await websocket.send("\x1b[31mScript execution timed out (30s limit)\x1b[0m\r\n")
        except Exception as e:
            await websocket.send(f"\x1b[31mError: {str(e)}\x1b[0m\r\n")
            
    async def run_bash(self, websocket, args):
        """Run bash scripts"""
        if not args:
            await websocket.send("Interactive bash mode not supported.\r\n")
            await websocket.send("Use: bash <script.sh> to run scripts.\r\n")
            return
            
        try:
            script_path = args[0]
            if not os.path.isabs(script_path):
                script_path = os.path.join(os.getcwd(), script_path)
                
            await websocket.send(f"\x1b[32mExecuting: bash {script_path}\x1b[0m\r\n")
            
            result = subprocess.run(['bash', script_path] + args[1:], 
                                  capture_output=True, text=True, 
                                  timeout=30, cwd=os.getcwd())
            
            if result.stdout:
                await websocket.send(result.stdout)
            if result.stderr:
                await websocket.send(f"\x1b[31m{result.stderr}\x1b[0m")
                
        except Exception as e:
            await websocket.send(f"\x1b[31mError: {str(e)}\x1b[0m\r\n")
            
    async def list_processes(self, websocket):
        """List running processes"""
        try:
            result = subprocess.run(['ps', 'aux'], capture_output=True, text=True)
            await websocket.send(result.stdout)
        except Exception as e:
            await websocket.send(f"\x1b[31mError: {str(e)}\x1b[0m\r\n")
            
    async def show_tree(self, websocket, args):
        """Show directory tree"""
        try:
            path = args[0] if args else '.'
            result = subprocess.run(['tree', '-L', '3', path], 
                                  capture_output=True, text=True)
            if result.returncode == 0:
                await websocket.send(result.stdout)
            else:
                # Fallback if tree command not available
                await websocket.send("Tree command not available. Use 'ls -la' instead.\r\n")
        except Exception as e:
            await websocket.send(f"\x1b[31mError: {str(e)}\x1b[0m\r\n")
            
    async def execute_system_command(self, websocket, command):
        """Execute system commands safely"""
        # Whitelist of safe commands
        safe_commands = ['ls', 'pwd', 'whoami', 'date', 'echo', 'cat', 'head', 'tail', 
                        'grep', 'find', 'wc', 'sort', 'uniq', 'which', 'file', 'stat']
        
        cmd = command.split()[0]
        if cmd not in safe_commands:
            await websocket.send(f"\x1b[31mCommand not allowed: {cmd}\x1b[0m\r\n")
            await websocket.send("Use 'help' to see available commands.\r\n")
            return
            
        try:
            result = subprocess.run(command.split(), capture_output=True, text=True, 
                                  timeout=10, cwd=os.getcwd())
            if result.stdout:
                await websocket.send(result.stdout)
            if result.stderr:
                await websocket.send(f"\x1b[31m{result.stderr}\x1b[0m")
        except Exception as e:
            await websocket.send(f"\x1b[31mError: {str(e)}\x1b[0m\r\n")
            
    async def handle_client(self, websocket, path):
        """Handle client connections"""
        await self.register_client(websocket)
        try:
            async for message in websocket:
                await self.handle_command(websocket, message)
        except websockets.exceptions.ConnectionClosed:
            pass
        finally:
            await self.unregister_client(websocket)

# Global server instance
server = TerminalServer()

async def main():
    """Start the WebSocket server"""
    print("Starting REAPER Terminal Server on ws://localhost:8765")
    
    # Change to project directory
    os.chdir("/workspace/project")
    
    async with websockets.serve(server.handle_client, "localhost", 8765):
        print("Terminal server is running...")
        await asyncio.Future()  # Run forever

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nTerminal server stopped.")