# -*- coding: utf-8 -*-
"""
重试装饰器 - 为异步函数提供自动重试能力
"""
import asyncio
import logging
from functools import wraps

logger = logging.getLogger(__name__)


def retry(max_attempts=3, delay=2, backoff=2, exceptions=(Exception,)):
    """
    异步函数重试装饰器

    Args:
        max_attempts: 最大重试次数
        delay: 初始延迟（秒）
        backoff: 延迟倍数（每次重试后延迟 * backoff）
        exceptions: 需要重试的异常类型

    Usage:
        @retry(max_attempts=3, delay=2, backoff=2)
        async def my_func():
            ...
    """
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            current_delay = delay
            last_exception = None

            for attempt in range(1, max_attempts + 1):
                try:
                    return await func(*args, **kwargs)
                except exceptions as e:
                    last_exception = e
                    if attempt < max_attempts:
                        logger.warning(
                            f"⚠️ {func.__name__} 第 {attempt}/{max_attempts} 次失败: {e}, "
                            f"等待 {current_delay}s 后重试..."
                        )
                        await asyncio.sleep(current_delay)
                        current_delay *= backoff
                    else:
                        logger.error(
                            f"❌ {func.__name__} 重试 {max_attempts} 次后仍然失败: {e}"
                        )

            raise last_exception
        return wrapper
    return decorator