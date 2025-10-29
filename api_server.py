#!/usr/bin/env python3
"""
REAPER API Server
REST API for script execution, file operations, and data management
"""

from flask import Flask, request, jsonify, send_file, session
from flask_cors import CORS
import json
import os
import sqlite3
import hashlib
import uuid
import time
from pathlib import Path
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash
import jwt
from functools import wraps
import tempfile
import zipfile

from script_executor import executor

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'reaper-dev-key-change-in-production')
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size
CORS(app, supports_credentials=True)

# Database setup
DB_PATH = '/workspace/project/reaper.db'
UPLOAD_FOLDER = '/workspace/project/uploads'
Path(UPLOAD_FOLDER).mkdir(exist_ok=True)

def init_database():
    """Initialize SQLite database"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Users table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            last_login TIMESTAMP,
            is_active BOOLEAN DEFAULT 1
        )
    ''')
    
    # Sessions table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS sessions (
            id TEXT PRIMARY KEY,
            user_id INTEGER,
            session_data TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')
    
    # Execution history table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS executions (
            id TEXT PRIMARY KEY,
            user_id INTEGER,
            script_name TEXT NOT NULL,
            script_type TEXT NOT NULL,
            success BOOLEAN NOT NULL,
            execution_time REAL,
            output_length INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')
    
    # Files table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS files (
            id TEXT PRIMARY KEY,
            user_id INTEGER,
            filename TEXT NOT NULL,
            original_filename TEXT NOT NULL,
            file_type TEXT,
            file_size INTEGER,
            upload_path TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')
    
    # Create default admin user if none exists
    cursor.execute('SELECT COUNT(*) FROM users')
    if cursor.fetchone()[0] == 0:
        admin_hash = generate_password_hash('admin123')
        cursor.execute('''
            INSERT INTO users (username, email, password_hash)
            VALUES (?, ?, ?)
        ''', ('admin', 'admin@reaper.local', admin_hash))
    
    conn.commit()
    conn.close()

def require_auth(f):
    """Authentication decorator"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        token = request.headers.get('Authorization')
        if not token:
            return jsonify({'error': 'No token provided'}), 401
        
        try:
            if token.startswith('Bearer '):
                token = token[7:]
            data = jwt.decode(token, app.config['SECRET_KEY'], algorithms=['HS256'])
            current_user_id = data['user_id']
        except:
            return jsonify({'error': 'Invalid token'}), 401
        
        return f(current_user_id, *args, **kwargs)
    return decorated_function

def get_db():
    """Get database connection"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

# Authentication endpoints
@app.route('/api/auth/login', methods=['POST'])
def login():
    """User login"""
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')
    
    if not username or not password:
        return jsonify({'error': 'Username and password required'}), 400
    
    conn = get_db()
    user = conn.execute(
        'SELECT * FROM users WHERE username = ? AND is_active = 1',
        (username,)
    ).fetchone()
    conn.close()
    
    if user and check_password_hash(user['password_hash'], password):
        # Update last login
        conn = get_db()
        conn.execute(
            'UPDATE users SET last_login = CURRENT_TIMESTAMP WHERE id = ?',
            (user['id'],)
        )
        conn.commit()
        conn.close()
        
        # Generate JWT token
        token = jwt.encode({
            'user_id': user['id'],
            'username': user['username'],
            'exp': time.time() + 86400  # 24 hours
        }, app.config['SECRET_KEY'], algorithm='HS256')
        
        return jsonify({
            'token': token,
            'user': {
                'id': user['id'],
                'username': user['username'],
                'email': user['email']
            }
        })
    
    return jsonify({'error': 'Invalid credentials'}), 401

@app.route('/api/auth/register', methods=['POST'])
def register():
    """User registration"""
    data = request.get_json()
    username = data.get('username')
    email = data.get('email')
    password = data.get('password')
    
    if not all([username, email, password]):
        return jsonify({'error': 'Username, email, and password required'}), 400
    
    if len(password) < 6:
        return jsonify({'error': 'Password must be at least 6 characters'}), 400
    
    conn = get_db()
    
    # Check if user exists
    existing = conn.execute(
        'SELECT id FROM users WHERE username = ? OR email = ?',
        (username, email)
    ).fetchone()
    
    if existing:
        conn.close()
        return jsonify({'error': 'Username or email already exists'}), 400
    
    # Create user
    password_hash = generate_password_hash(password)
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO users (username, email, password_hash)
        VALUES (?, ?, ?)
    ''', (username, email, password_hash))
    
    user_id = cursor.lastrowid
    conn.commit()
    conn.close()
    
    return jsonify({'message': 'User created successfully', 'user_id': user_id}), 201

# Script execution endpoints
@app.route('/api/scripts/execute', methods=['POST'])
@require_auth
def execute_script(user_id):
    """Execute a script"""
    data = request.get_json()
    script_content = data.get('script_content')
    script_type = data.get('script_type', 'python')
    script_name = data.get('script_name', 'unnamed_script')
    parameters = data.get('parameters', {})
    
    if not script_content:
        return jsonify({'error': 'Script content required'}), 400
    
    # Execute script
    result = executor.execute_script(script_content, script_type, script_name, parameters)
    
    # Save execution to database
    if result.get('execution_id'):
        conn = get_db()
        conn.execute('''
            INSERT INTO executions (id, user_id, script_name, script_type, success, execution_time, output_length)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (
            result['execution_id'],
            user_id,
            script_name,
            script_type,
            result.get('success', False),
            result.get('execution_time', 0),
            len(result.get('stdout', '') + result.get('stderr', ''))
        ))
        conn.commit()
        conn.close()
    
    return jsonify(result)

@app.route('/api/scripts/history', methods=['GET'])
@require_auth
def get_execution_history(user_id):
    """Get user's execution history"""
    limit = request.args.get('limit', 50, type=int)
    
    conn = get_db()
    executions = conn.execute('''
        SELECT * FROM executions 
        WHERE user_id = ? 
        ORDER BY created_at DESC 
        LIMIT ?
    ''', (user_id, limit)).fetchall()
    conn.close()
    
    history = [dict(row) for row in executions]
    return jsonify(history)

@app.route('/api/scripts/result/<execution_id>', methods=['GET'])
@require_auth
def get_execution_result(user_id, execution_id):
    """Get detailed execution result"""
    # Verify user owns this execution
    conn = get_db()
    execution = conn.execute(
        'SELECT * FROM executions WHERE id = ? AND user_id = ?',
        (execution_id, user_id)
    ).fetchone()
    conn.close()
    
    if not execution:
        return jsonify({'error': 'Execution not found'}), 404
    
    result = executor.get_execution_result(execution_id)
    if not result:
        return jsonify({'error': 'Result data not found'}), 404
    
    return jsonify(result)

# File operations endpoints
@app.route('/api/files/upload', methods=['POST'])
@require_auth
def upload_file(user_id):
    """Upload a file"""
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    if file:
        # Generate unique filename
        file_id = str(uuid.uuid4())
        original_filename = secure_filename(file.filename)
        filename = f"{file_id}_{original_filename}"
        file_path = os.path.join(UPLOAD_FOLDER, filename)
        
        # Save file
        file.save(file_path)
        file_size = os.path.getsize(file_path)
        
        # Save to database
        conn = get_db()
        conn.execute('''
            INSERT INTO files (id, user_id, filename, original_filename, file_type, file_size, upload_path)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (
            file_id,
            user_id,
            filename,
            original_filename,
            file.content_type,
            file_size,
            file_path
        ))
        conn.commit()
        conn.close()
        
        return jsonify({
            'file_id': file_id,
            'filename': original_filename,
            'size': file_size,
            'message': 'File uploaded successfully'
        })

@app.route('/api/files/<file_id>/download', methods=['GET'])
@require_auth
def download_file(user_id, file_id):
    """Download a file"""
    conn = get_db()
    file_record = conn.execute(
        'SELECT * FROM files WHERE id = ? AND user_id = ?',
        (file_id, user_id)
    ).fetchone()
    conn.close()
    
    if not file_record:
        return jsonify({'error': 'File not found'}), 404
    
    if not os.path.exists(file_record['upload_path']):
        return jsonify({'error': 'File data not found'}), 404
    
    return send_file(
        file_record['upload_path'],
        as_attachment=True,
        download_name=file_record['original_filename']
    )

@app.route('/api/files', methods=['GET'])
@require_auth
def list_files(user_id):
    """List user's files"""
    conn = get_db()
    files = conn.execute(
        'SELECT id, filename, original_filename, file_type, file_size, created_at FROM files WHERE user_id = ? ORDER BY created_at DESC',
        (user_id,)
    ).fetchall()
    conn.close()
    
    file_list = [dict(row) for row in files]
    return jsonify(file_list)

# Export endpoints
@app.route('/api/export/results', methods=['POST'])
@require_auth
def export_results(user_id):
    """Export execution results"""
    data = request.get_json()
    execution_ids = data.get('execution_ids', [])
    export_format = data.get('format', 'json')
    
    if not execution_ids:
        return jsonify({'error': 'No execution IDs provided'}), 400
    
    # Verify user owns all executions
    conn = get_db()
    placeholders = ','.join(['?'] * len(execution_ids))
    executions = conn.execute(f'''
        SELECT * FROM executions 
        WHERE id IN ({placeholders}) AND user_id = ?
    ''', execution_ids + [user_id]).fetchall()
    conn.close()
    
    if len(executions) != len(execution_ids):
        return jsonify({'error': 'Some executions not found or not accessible'}), 404
    
    # Collect detailed results
    results = []
    for execution in executions:
        detailed_result = executor.get_execution_result(execution['id'])
        if detailed_result:
            results.append(detailed_result)
    
    if export_format == 'json':
        # Create temporary file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as temp_file:
            json.dump(results, temp_file, indent=2)
            temp_path = temp_file.name
        
        return send_file(
            temp_path,
            as_attachment=True,
            download_name=f'reaper_results_{int(time.time())}.json',
            mimetype='application/json'
        )
    
    return jsonify({'error': 'Unsupported export format'}), 400

# System status endpoints
@app.route('/api/status', methods=['GET'])
def system_status():
    """Get system status"""
    conn = get_db()
    
    # Get statistics
    total_users = conn.execute('SELECT COUNT(*) FROM users').fetchone()[0]
    total_executions = conn.execute('SELECT COUNT(*) FROM executions').fetchone()[0]
    total_files = conn.execute('SELECT COUNT(*) FROM files').fetchone()[0]
    
    recent_executions = conn.execute('''
        SELECT COUNT(*) FROM executions 
        WHERE created_at > datetime('now', '-24 hours')
    ''').fetchone()[0]
    
    conn.close()
    
    return jsonify({
        'status': 'online',
        'version': '2.1.0',
        'statistics': {
            'total_users': total_users,
            'total_executions': total_executions,
            'total_files': total_files,
            'executions_24h': recent_executions
        },
        'features': {
            'script_execution': True,
            'file_operations': True,
            'user_authentication': True,
            'result_export': True
        }
    })

@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Endpoint not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({'error': 'Internal server error'}), 500

if __name__ == '__main__':
    init_database()
    app.run(host='0.0.0.0', port=5001, debug=True)