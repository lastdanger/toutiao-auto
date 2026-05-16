# -*- coding: utf-8 -*-
"""
Cookie 管理 - 负责 Cookie 的保存、加载和验证
"""
import json
import logging
import os
from datetime import datetime
from typing import List, Optional

from config import settings

logger = logging.getLogger(__name__)


class CookieManager:
    """Cookie 管理器"""

    def __init__(self, cookie_file: str = None):
        self.cookie_file = cookie_file or settings.COOKIE_FILE

    def load(self) -> List[dict]:
        """
        从文件加载 Cookie

        Returns:
            Cookie 列表，如果加载失败返回空列表
        """
        if not os.path.exists(self.cookie_file):
            logger.error(f"❌ Cookie文件不存在: {self.cookie_file}")
            return []

        try:
            with open(self.cookie_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                cookies = data.get("cookies", [])
                save_time = data.get("save_time", "未知")
                logger.info(f"📅 Cookie保存时间: {save_time}")
                logger.info(f"✅ 已加载 {len(cookies)} 个Cookie")
                return cookies
        except Exception as e:
            logger.error(f"❌ Cookie加载失败: {e}")
            return []

    def save(self, cookies: List[dict], login_url: str = "") -> bool:
        """
        保存 Cookie 到文件

        Args:
            cookies: Cookie 列表
            login_url: 登录时的 URL

        Returns:
            是否保存成功
        """
        cookie_data = {
            "cookies": cookies,
            "save_time": datetime.now().isoformat(),
            "login_url": login_url or settings.TOUTIAO_PUBLISH_URL
        }

        try:
            os.makedirs(os.path.dirname(self.cookie_file), exist_ok=True)
            with open(self.cookie_file, "w", encoding="utf-8") as f:
                json.dump(cookie_data, f, ensure_ascii=False, indent=2)
            logger.info(f"💾 Cookie已保存到: {self.cookie_file}")
            logger.info(f"📊 共保存 {len(cookies)} 个Cookie")
            return True
        except Exception as e:
            logger.error(f"❌ Cookie保存失败: {e}")
            return False

    def has_sessionid(self, cookies: List[dict]) -> bool:
        """
        检查 Cookie 列表中是否包含 sessionid

        Args:
            cookies: Cookie 列表

        Returns:
            是否包含 sessionid
        """
        cookie_names = [c["name"] for c in cookies]
        has_session = "sessionid" in cookie_names
        if has_session:
            logger.info("✅ 检测到 sessionid")
        else:
            logger.warning(f"⚠️ 未检测到 sessionid，当前Cookie字段: {', '.join(cookie_names)}")
        return has_session

    def is_expired(self, cookies: List[dict]) -> bool:
        """
        检查 Cookie 是否过期（检查 sessionid 的过期时间）

        Args:
            cookies: Cookie 列表

        Returns:
            True 表示已过期
        """
        for c in cookies:
            if c["name"] == "sessionid":
                expires = c.get("expires")
                if expires and expires < datetime.now().timestamp():
                    logger.warning("⚠️ sessionid 已过期")
                    return True
                return False
        return True  # 没有 sessionid 视为过期
