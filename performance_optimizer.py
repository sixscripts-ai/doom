#!/usr/bin/env python3
"""
REAPER Performance Optimization
Caching, lazy loading, and performance monitoring
"""

import time
import json
import hashlib
import threading
from typing import Any, Dict, Optional, Callable, List
from functools import wraps, lru_cache
from pathlib import Path
import sqlite3
import gzip
import pickle
from collections import defaultdict, OrderedDict
import asyncio
import weakref

class CacheManager:
    def __init__(self, max_memory_mb: int = 100):
        self.max_memory_bytes = max_memory_mb * 1024 * 1024
        self.memory_cache = OrderedDict()
        self.cache_stats = defaultdict(int)
        self.cache_lock = threading.RLock()
        self.disk_cache_dir = Path('/workspace/project/cache')
        self.disk_cache_dir.mkdir(exist_ok=True)
        self.current_memory_usage = 0
        
        # Performance metrics
        self.metrics = {
            'cache_hits': 0,
            'cache_misses': 0,
            'cache_evictions': 0,
            'disk_reads': 0,
            'disk_writes': 0
        }
    
    def _get_cache_key(self, key: str, namespace: str = 'default') -> str:
        """Generate cache key with namespace"""
        return f"{namespace}:{hashlib.md5(key.encode()).hexdigest()}"
    
    def _estimate_size(self, obj: Any) -> int:
        """Estimate object size in bytes"""
        try:
            return len(pickle.dumps(obj))
        except:
            return len(str(obj).encode('utf-8'))
    
    def _evict_lru(self, required_space: int):
        """Evict least recently used items"""
        with self.cache_lock:
            while self.current_memory_usage + required_space > self.max_memory_bytes and self.memory_cache:
                key, (value, size, timestamp) = self.memory_cache.popitem(last=False)
                self.current_memory_usage -= size
                self.metrics['cache_evictions'] += 1
    
    def set(self, key: str, value: Any, ttl: int = 3600, namespace: str = 'default', 
            disk_cache: bool = False) -> bool:
        """Set cache value"""
        cache_key = self._get_cache_key(key, namespace)
        
        try:
            if disk_cache:
                return self._set_disk_cache(cache_key, value, ttl)
            else:
                return self._set_memory_cache(cache_key, value, ttl)
        except Exception:
            return False
    
    def _set_memory_cache(self, cache_key: str, value: Any, ttl: int) -> bool:
        """Set memory cache value"""
        size = self._estimate_size(value)
        
        # Check if value is too large for memory cache
        if size > self.max_memory_bytes * 0.1:  # Don't cache items > 10% of total cache
            return False
        
        with self.cache_lock:
            # Remove existing entry if present
            if cache_key in self.memory_cache:
                _, old_size, _ = self.memory_cache[cache_key]
                self.current_memory_usage -= old_size
            
            # Evict if necessary
            self._evict_lru(size)
            
            # Add new entry
            expiry = time.time() + ttl
            self.memory_cache[cache_key] = (value, size, expiry)
            self.current_memory_usage += size
            
            return True
    
    def _set_disk_cache(self, cache_key: str, value: Any, ttl: int) -> bool:
        """Set disk cache value"""
        try:
            cache_file = self.disk_cache_dir / f"{cache_key}.cache"
            cache_data = {
                'value': value,
                'expiry': time.time() + ttl,
                'created': time.time()
            }
            
            with gzip.open(cache_file, 'wb') as f:
                pickle.dump(cache_data, f)
            
            self.metrics['disk_writes'] += 1
            return True
            
        except Exception:
            return False
    
    def get(self, key: str, namespace: str = 'default', default: Any = None) -> Any:
        """Get cache value"""
        cache_key = self._get_cache_key(key, namespace)
        
        # Try memory cache first
        value = self._get_memory_cache(cache_key)
        if value is not None:
            self.metrics['cache_hits'] += 1
            return value
        
        # Try disk cache
        value = self._get_disk_cache(cache_key)
        if value is not None:
            self.metrics['cache_hits'] += 1
            # Promote to memory cache if small enough
            if self._estimate_size(value) < self.max_memory_bytes * 0.05:
                self._set_memory_cache(cache_key, value, 3600)
            return value
        
        self.metrics['cache_misses'] += 1
        return default
    
    def _get_memory_cache(self, cache_key: str) -> Any:
        """Get memory cache value"""
        with self.cache_lock:
            if cache_key not in self.memory_cache:
                return None
            
            value, size, expiry = self.memory_cache[cache_key]
            
            # Check expiry
            if time.time() > expiry:
                del self.memory_cache[cache_key]
                self.current_memory_usage -= size
                return None
            
            # Move to end (mark as recently used)
            self.memory_cache.move_to_end(cache_key)
            return value
    
    def _get_disk_cache(self, cache_key: str) -> Any:
        """Get disk cache value"""
        try:
            cache_file = self.disk_cache_dir / f"{cache_key}.cache"
            
            if not cache_file.exists():
                return None
            
            with gzip.open(cache_file, 'rb') as f:
                cache_data = pickle.load(f)
            
            # Check expiry
            if time.time() > cache_data['expiry']:
                cache_file.unlink()
                return None
            
            self.metrics['disk_reads'] += 1
            return cache_data['value']
            
        except Exception:
            return None
    
    def delete(self, key: str, namespace: str = 'default') -> bool:
        """Delete cache entry"""
        cache_key = self._get_cache_key(key, namespace)
        
        # Remove from memory cache
        with self.cache_lock:
            if cache_key in self.memory_cache:
                _, size, _ = self.memory_cache[cache_key]
                del self.memory_cache[cache_key]
                self.current_memory_usage -= size
        
        # Remove from disk cache
        try:
            cache_file = self.disk_cache_dir / f"{cache_key}.cache"
            if cache_file.exists():
                cache_file.unlink()
            return True
        except:
            return False
    
    def clear(self, namespace: str = None):
        """Clear cache"""
        if namespace:
            # Clear specific namespace
            prefix = f"{namespace}:"
            
            with self.cache_lock:
                keys_to_remove = [k for k in self.memory_cache.keys() if k.startswith(prefix)]
                for key in keys_to_remove:
                    _, size, _ = self.memory_cache[key]
                    del self.memory_cache[key]
                    self.current_memory_usage -= size
            
            # Clear disk cache for namespace
            for cache_file in self.disk_cache_dir.glob("*.cache"):
                try:
                    if cache_file.stem.startswith(hashlib.md5(prefix.encode()).hexdigest()[:8]):
                        cache_file.unlink()
                except:
                    continue
        else:
            # Clear all cache
            with self.cache_lock:
                self.memory_cache.clear()
                self.current_memory_usage = 0
            
            for cache_file in self.disk_cache_dir.glob("*.cache"):
                try:
                    cache_file.unlink()
                except:
                    continue
    
    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics"""
        with self.cache_lock:
            total_requests = self.metrics['cache_hits'] + self.metrics['cache_misses']
            hit_rate = (self.metrics['cache_hits'] / total_requests * 100) if total_requests > 0 else 0
            
            return {
                'memory_usage_mb': self.current_memory_usage / (1024 * 1024),
                'memory_usage_percent': (self.current_memory_usage / self.max_memory_bytes) * 100,
                'memory_entries': len(self.memory_cache),
                'hit_rate_percent': round(hit_rate, 2),
                'metrics': self.metrics.copy()
            }

class PerformanceMonitor:
    def __init__(self):
        self.metrics = defaultdict(list)
        self.thresholds = {
            'response_time': 1.0,  # seconds
            'memory_usage': 80,    # percent
            'cpu_usage': 80        # percent
        }
        self.alerts = []
    
    def record_metric(self, name: str, value: float, timestamp: float = None):
        """Record a performance metric"""
        if timestamp is None:
            timestamp = time.time()
        
        self.metrics[name].append((timestamp, value))
        
        # Keep only last 1000 entries per metric
        if len(self.metrics[name]) > 1000:
            self.metrics[name] = self.metrics[name][-1000:]
        
        # Check thresholds
        if name in self.thresholds and value > self.thresholds[name]:
            self.alerts.append({
                'metric': name,
                'value': value,
                'threshold': self.thresholds[name],
                'timestamp': timestamp
            })
    
    def get_metrics(self, name: str, duration: int = 3600) -> List[tuple]:
        """Get metrics for the last duration seconds"""
        cutoff = time.time() - duration
        return [(ts, val) for ts, val in self.metrics[name] if ts > cutoff]
    
    def get_average(self, name: str, duration: int = 3600) -> float:
        """Get average metric value"""
        values = [val for _, val in self.get_metrics(name, duration)]
        return sum(values) / len(values) if values else 0.0
    
    def get_alerts(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Get recent alerts"""
        return self.alerts[-limit:]

# Global instances
cache_manager = CacheManager()
performance_monitor = PerformanceMonitor()

def cached(ttl: int = 3600, namespace: str = 'default', disk_cache: bool = False):
    """Decorator for caching function results"""
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            # Generate cache key from function name and arguments
            key_data = f"{func.__name__}:{str(args)}:{str(sorted(kwargs.items()))}"
            
            # Try to get from cache
            result = cache_manager.get(key_data, namespace)
            if result is not None:
                return result
            
            # Execute function and cache result
            start_time = time.time()
            result = func(*args, **kwargs)
            execution_time = time.time() - start_time
            
            # Cache the result
            cache_manager.set(key_data, result, ttl, namespace, disk_cache)
            
            # Record performance metric
            performance_monitor.record_metric(f"function_time_{func.__name__}", execution_time)
            
            return result
        
        return wrapper
    return decorator

def timed(metric_name: str = None):
    """Decorator for timing function execution"""
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            start_time = time.time()
            try:
                result = func(*args, **kwargs)
                return result
            finally:
                execution_time = time.time() - start_time
                name = metric_name or f"function_time_{func.__name__}"
                performance_monitor.record_metric(name, execution_time)
        
        return wrapper
    return decorator

class LazyLoader:
    """Lazy loading utility"""
    def __init__(self, loader_func: Callable, *args, **kwargs):
        self.loader_func = loader_func
        self.args = args
        self.kwargs = kwargs
        self._value = None
        self._loaded = False
        self._lock = threading.Lock()
    
    def __call__(self):
        if not self._loaded:
            with self._lock:
                if not self._loaded:  # Double-check locking
                    self._value = self.loader_func(*self.args, **self.kwargs)
                    self._loaded = True
        return self._value
    
    @property
    def is_loaded(self) -> bool:
        return self._loaded

class BatchProcessor:
    """Batch processing for improved performance"""
    def __init__(self, batch_size: int = 100, flush_interval: int = 5):
        self.batch_size = batch_size
        self.flush_interval = flush_interval
        self.batches = defaultdict(list)
        self.processors = {}
        self.last_flush = defaultdict(float)
        self._lock = threading.Lock()
    
    def register_processor(self, batch_type: str, processor_func: Callable):
        """Register a batch processor function"""
        self.processors[batch_type] = processor_func
    
    def add_item(self, batch_type: str, item: Any):
        """Add item to batch"""
        with self._lock:
            self.batches[batch_type].append(item)
            
            # Check if batch is full or flush interval exceeded
            should_flush = (
                len(self.batches[batch_type]) >= self.batch_size or
                time.time() - self.last_flush[batch_type] > self.flush_interval
            )
            
            if should_flush:
                self._flush_batch(batch_type)
    
    def _flush_batch(self, batch_type: str):
        """Flush a specific batch"""
        if batch_type not in self.processors or not self.batches[batch_type]:
            return
        
        items = self.batches[batch_type].copy()
        self.batches[batch_type].clear()
        self.last_flush[batch_type] = time.time()
        
        # Process batch in background thread
        threading.Thread(
            target=self.processors[batch_type],
            args=(items,),
            daemon=True
        ).start()
    
    def flush_all(self):
        """Flush all batches"""
        with self._lock:
            for batch_type in list(self.batches.keys()):
                self._flush_batch(batch_type)

class ConnectionPool:
    """Database connection pool"""
    def __init__(self, db_path: str, max_connections: int = 10):
        self.db_path = db_path
        self.max_connections = max_connections
        self.connections = []
        self.in_use = set()
        self._lock = threading.Lock()
    
    def get_connection(self) -> sqlite3.Connection:
        """Get a database connection from pool"""
        with self._lock:
            # Try to reuse existing connection
            for conn in self.connections:
                if conn not in self.in_use:
                    self.in_use.add(conn)
                    return conn
            
            # Create new connection if under limit
            if len(self.connections) < self.max_connections:
                conn = sqlite3.connect(self.db_path, check_same_thread=False)
                conn.row_factory = sqlite3.Row
                self.connections.append(conn)
                self.in_use.add(conn)
                return conn
            
            # Wait for connection to become available
            # In a real implementation, you'd use a proper queue/semaphore
            raise Exception("No database connections available")
    
    def return_connection(self, conn: sqlite3.Connection):
        """Return connection to pool"""
        with self._lock:
            if conn in self.in_use:
                self.in_use.remove(conn)
    
    def close_all(self):
        """Close all connections"""
        with self._lock:
            for conn in self.connections:
                try:
                    conn.close()
                except:
                    pass
            self.connections.clear()
            self.in_use.clear()

# Global instances
batch_processor = BatchProcessor()
db_pool = ConnectionPool('/workspace/project/reaper.db')

# Example usage functions
@cached(ttl=1800, namespace='security_scans')
def get_scan_results(scan_id: str):
    """Example cached function"""
    # Simulate expensive operation
    time.sleep(0.1)
    return {'scan_id': scan_id, 'results': 'cached_data'}

@timed('database_query')
def example_db_query():
    """Example timed database query"""
    conn = db_pool.get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute('SELECT COUNT(*) FROM users')
        return cursor.fetchone()[0]
    finally:
        db_pool.return_connection(conn)

if __name__ == "__main__":
    # Test caching
    print("Testing cache performance...")
    
    # Test function caching
    result1 = get_scan_results("test_scan_1")
    result2 = get_scan_results("test_scan_1")  # Should be cached
    
    print("Cache stats:", json.dumps(cache_manager.get_stats(), indent=2))
    print("Performance metrics:", performance_monitor.get_average('function_time_get_scan_results'))
    
    # Test batch processing
    def process_logs(items):
        print(f"Processing batch of {len(items)} log entries")
    
    batch_processor.register_processor('logs', process_logs)
    
    for i in range(150):
        batch_processor.add_item('logs', f"log_entry_{i}")
    
    batch_processor.flush_all()
    time.sleep(1)  # Wait for background processing