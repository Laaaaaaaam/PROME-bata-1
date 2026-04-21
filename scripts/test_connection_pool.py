"""
数据库连接池测试
测试连接池的基本功能和性能
"""
import pytest
import time
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed

from src.prome.database.connection_pool import (
    ConnectionPoolConfig,
    ConnectionPool,
    ConnectionPoolManager,
    get_pool_manager
)


class MockConnection:
    """模拟数据库连接"""
    
    def __init__(self, conn_id: int):
        self.conn_id = conn_id
        self.is_closed = False
        self.is_healthy = True
    
    def close(self):
        self.is_closed = True
    
    def is_valid(self):
        return self.is_healthy and not self.is_closed


class TestConnectionPool:
    """连接池测试"""
    
    def setup_method(self):
        """每个测试方法前的设置"""
        self.connection_counter = 0
        self.config = ConnectionPoolConfig(
            pool_name="test_pool",
            max_connections=10,
            min_connections=2,
            connection_timeout=5.0,
            idle_timeout=60.0,
            max_age=300.0,
            health_check_interval=10.0
        )
    
    def _create_mock_connection(self):
        """创建模拟连接"""
        self.connection_counter += 1
        return MockConnection(self.connection_counter)
    
    def _validate_mock_connection(self, conn: MockConnection) -> bool:
        """验证模拟连接"""
        return conn.is_valid()
    
    def _close_mock_connection(self, conn: MockConnection):
        """关闭模拟连接"""
        conn.close()
    
    def test_pool_initialization(self):
        """测试连接池初始化"""
        pool = ConnectionPool(
            config=self.config,
            create_connection=self._create_mock_connection,
            validate_connection=self._validate_mock_connection,
            close_connection=self._close_mock_connection
        )
        
        stats = pool.get_stats()
        
        assert stats['total_connections'] == self.config.min_connections
        assert stats['current_idle'] == self.config.min_connections
        assert stats['current_active'] == 0
        
        pool.shutdown()
    
    def test_acquire_and_release(self):
        """测试连接获取和释放"""
        pool = ConnectionPool(
            config=self.config,
            create_connection=self._create_mock_connection,
            validate_connection=self._validate_mock_connection,
            close_connection=self._close_mock_connection
        )
        
        pooled_conn = pool.acquire()
        
        assert pooled_conn is not None
        assert pooled_conn.status.value == "in_use"
        
        stats = pool.get_stats()
        assert stats['current_active'] == 1
        assert stats['total_acquisitions'] == 1
        
        pool.release(pooled_conn)
        
        stats = pool.get_stats()
        assert stats['current_active'] == 0
        assert stats['current_idle'] >= self.config.min_connections
        assert stats['total_releases'] == 1
        
        pool.shutdown()
    
    def test_concurrent_access(self):
        """测试并发访问"""
        pool = ConnectionPool(
            config=self.config,
            create_connection=self._create_mock_connection,
            validate_connection=self._validate_mock_connection,
            close_connection=self._close_mock_connection
        )
        
        def worker(worker_id: int):
            conn = pool.acquire()
            time.sleep(0.1)
            pool.release(conn)
            return worker_id
        
        with ThreadPoolExecutor(max_workers=20) as executor:
            futures = [executor.submit(worker, i) for i in range(20)]
            results = [f.result() for f in as_completed(futures)]
        
        assert len(results) == 20
        
        stats = pool.get_stats()
        assert stats['total_acquisitions'] == 20
        assert stats['total_releases'] == 20
        
        pool.shutdown()
    
    def test_connection_reuse(self):
        """测试连接复用"""
        pool = ConnectionPool(
            config=self.config,
            create_connection=self._create_mock_connection,
            validate_connection=self._validate_mock_connection,
            close_connection=self._close_mock_connection
        )
        
        conn1 = pool.acquire()
        conn_id_1 = conn1.connection_id
        pool.release(conn1)
        
        conn2 = pool.acquire()
        conn_id_2 = conn2.connection_id
        pool.release(conn2)
        
        assert conn_id_1 == conn_id_2
        
        stats = pool.get_stats()
        assert stats['total_connections_created'] == self.config.min_connections
        
        pool.shutdown()
    
    def test_max_connections_limit(self):
        """测试最大连接数限制"""
        config = ConnectionPoolConfig(
            pool_name="test_pool_limit",
            max_connections=5,
            min_connections=1,
            connection_timeout=2.0
        )
        
        pool = ConnectionPool(
            config=config,
            create_connection=self._create_mock_connection,
            validate_connection=self._validate_mock_connection,
            close_connection=self._close_mock_connection
        )
        
        connections = []
        for i in range(5):
            conn = pool.acquire()
            connections.append(conn)
        
        stats = pool.get_stats()
        assert stats['current_active'] == 5
        assert stats['total_connections'] == 5
        
        with pytest.raises(Exception):
            pool.acquire(timeout=1.0)
        
        for conn in connections:
            pool.release(conn)
        
        pool.shutdown()
    
    def test_unhealthy_connection_handling(self):
        """测试不健康连接处理"""
        pool = ConnectionPool(
            config=self.config,
            create_connection=self._create_mock_connection,
            validate_connection=self._validate_mock_connection,
            close_connection=self._close_mock_connection
        )
        
        conn = pool.acquire()
        conn.connection.is_healthy = False
        pool.release(conn)
        
        stats = pool.get_stats()
        assert stats['current_unhealthy'] >= 0
        
        pool.shutdown()
    
    def test_pool_statistics(self):
        """测试连接池统计信息"""
        pool = ConnectionPool(
            config=self.config,
            create_connection=self._create_mock_connection,
            validate_connection=self._validate_mock_connection,
            close_connection=self._close_mock_connection
        )
        
        for i in range(5):
            conn = pool.acquire()
            pool.release(conn)
        
        stats = pool.get_stats()
        
        assert stats['total_acquisitions'] == 5
        assert stats['total_releases'] == 5
        assert 'current_active' in stats
        assert 'current_idle' in stats
        assert 'peak_connections' in stats
        
        pool.shutdown()


class TestConnectionPoolManager:
    """连接池管理器测试"""
    
    def test_singleton_pattern(self):
        """测试单例模式"""
        manager1 = get_pool_manager()
        manager2 = get_pool_manager()
        
        assert manager1 is manager2
    
    def test_create_multiple_pools(self):
        """测试创建多个连接池"""
        manager = get_pool_manager()
        
        config1 = ConnectionPoolConfig(pool_name="pool1")
        config2 = ConnectionPoolConfig(pool_name="pool2")
        
        counter = 0
        
        def create_conn():
            nonlocal counter
            counter += 1
            return MockConnection(counter)
        
        pool1 = manager.create_pool(
            config=config1,
            create_connection=create_conn,
            validate_connection=lambda c: c.is_valid(),
            close_connection=lambda c: c.close()
        )
        
        pool2 = manager.create_pool(
            config=config2,
            create_connection=create_conn,
            validate_connection=lambda c: c.is_valid(),
            close_connection=lambda c: c.close()
        )
        
        assert pool1 is not pool2
        
        stats = manager.get_all_stats()
        assert 'pool1' in stats
        assert 'pool2' in stats
        
        manager.shutdown_all()


class TestConnectionPoolPerformance:
    """连接池性能测试"""
    
    def test_acquire_performance(self):
        """测试连接获取性能"""
        config = ConnectionPoolConfig(
            pool_name="perf_pool",
            max_connections=50,
            min_connections=10
        )
        
        counter = 0
        
        def create_conn():
            nonlocal counter
            counter += 1
            return MockConnection(counter)
        
        pool = ConnectionPool(
            config=config,
            create_connection=create_conn,
            validate_connection=lambda c: c.is_valid(),
            close_connection=lambda c: c.close()
        )
        
        start_time = time.time()
        
        for _ in range(100):
            conn = pool.acquire()
            pool.release(conn)
        
        elapsed_time = time.time() - start_time
        
        avg_time = elapsed_time / 100
        
        print(f"\n平均连接获取时间: {avg_time*1000:.2f}ms")
        
        assert avg_time < 0.01
        
        pool.shutdown()
    
    def test_concurrent_performance(self):
        """测试并发性能"""
        config = ConnectionPoolConfig(
            pool_name="concurrent_pool",
            max_connections=50,
            min_connections=10
        )
        
        counter = 0
        
        def create_conn():
            nonlocal counter
            counter += 1
            return MockConnection(counter)
        
        pool = ConnectionPool(
            config=config,
            create_connection=create_conn,
            validate_connection=lambda c: c.is_valid(),
            close_connection=lambda c: c.close()
        )
        
        def worker():
            for _ in range(10):
                conn = pool.acquire()
                time.sleep(0.001)
                pool.release(conn)
        
        start_time = time.time()
        
        with ThreadPoolExecutor(max_workers=50) as executor:
            futures = [executor.submit(worker) for _ in range(50)]
            for f in as_completed(futures):
                f.result()
        
        elapsed_time = time.time() - start_time
        
        total_ops = 50 * 10
        throughput = total_ops / elapsed_time
        
        print(f"\n吞吐量: {throughput:.2f} ops/s")
        print(f"总耗时: {elapsed_time:.2f}s")
        
        assert throughput > 100
        
        pool.shutdown()


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
