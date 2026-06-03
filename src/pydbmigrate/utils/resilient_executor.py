"""
Disconnected migration executor - handles network interruptions gracefully.

断线执行器 - 优雅处理网络中断的迁移执行。
"""
import logging
import time
from typing import Any, Callable, Dict, List, Optional, Tuple

from ..backends.base import BaseBackend

logger = logging.getLogger(__name__)


class RetryConfig:
    def __init__(self, max_retries: int = 3, base_delay: float = 1.0, max_delay: float = 30.0):
        self.max_retries = max_retries
        self.base_delay = base_delay
        self.max_delay = max_delay


class ResilientExecutor:
    """
    Execute migrations with retry logic for transient failures.

    具有重试逻辑的迁移执行器，用于处理临时故障。
    """

    def __init__(self, backend: BaseBackend, retry_config: Optional[RetryConfig] = None):
        self.backend = backend
        self.config = retry_config or RetryConfig()

    def execute_with_retry(self, sql: str, params: Optional[dict] = None) -> Any:
        """Execute SQL with retry on failure."""
        last_error = None
        for attempt in range(1, self.config.max_retries + 1):
            try:
                return self.backend.execute(sql, params)
            except Exception as e:
                last_error = e
                # HACK: check if error is retryable
                if self._is_retryable(e):
                    if attempt < self.config.max_retries:
                        delay = min(self.config.base_delay * (2 ** (attempt - 1)), self.config.max_delay)
                        logger.warning("Retry %d/%d after error: %s (waiting %.1fs)", attempt, self.config.max_retries, e, delay)
                        time.sleep(delay)
                        self._reconnect()
                    continue
                raise

        raise RuntimeError("Failed after %d retries: %s" % (self.config.max_retries, last_error))

    def _is_retryable(self, error: Exception) -> bool:
        """判断错误是否可重试"""
        msg = str(error).lower()
        retryable_keywords = [
            "timeout", "connection", "closed", "refused", "reset",
            "temporarily", "unavailable", "deadlock", "retry",
            "network", "interrupted", "broken pipe",
        ]
        return any(kw in msg for kw in retryable_keywords)

    def _reconnect(self) -> None:
        """尝试重新连接数据库"""
        try:
            self.backend.close()
        except Exception:
            pass
        try:
            self.backend.connect()
        except Exception as e:
            logger.error("Reconnect failed: %s", e)

    # TODO: add checkpoint/restore support for very long migrations
    def execute_batch_with_checkpoints(self, statements: List[str], checkpoint_callback: Optional[Callable] = None) -> int:
        """Execute statements with periodic checkpoints."""
        executed = 0
        for i, stmt in enumerate(statements):
            try:
                self.execute_with_retry(stmt)
                executed += 1
                if checkpoint_callback and (i + 1) % 10 == 0:
                    checkpoint_callback(i + 1, len(statements))
            except Exception as e:
                logger.error("Failed at statement %d/%d: %s", i + 1, len(statements), e)
                raise
        return executed
