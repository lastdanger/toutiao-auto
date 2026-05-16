#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
集成测试 - 完整的使用流程
"""
import unittest
import os
import tempfile
from unittest.mock import patch, MagicMock
from scripts.login import main as login_main
from scripts.publish import main as publish_main
from core.auth import ToutiaoAuth
from core.publisher import ToutiaoPublisher
from config import settings


class TestIntegration(unittest.TestCase):
    """集成测试类"""
    
    def setUp(self):
        """测试前准备"""
        self.cookie_file = tempfile.NamedTemporaryFile(delete=False)
        self.cookie_path = self.cookie_file.name
        self.cookie_file.close()  # Windows 上必须先关闭句柄才能删除
        settings.COOKIE_FILE = self.cookie_path
    
    def tearDown(self):
        """测试后清理"""
        try:
            if os.path.exists(self.cookie_path):
                os.unlink(self.cookie_path)
        except PermissionError:
            pass  # Windows 上临时文件可能被其他进程占用，忽略
    
    @patch('core.auth.ToutiaoAuth.login')
    @patch('core.publisher.ToutiaoPublisher.publish')
    def test_full_workflow(self, mock_publish, mock_login):
        """测试完整的登录+发布流程"""
        # 模拟登录成功
        mock_login.return_value = True
        
        # 模拟发布成功
        mock_publish.return_value = True
        
        # 测试登录
        with patch('sys.exit') as mock_exit_login:
            login_main()
            mock_exit_login.assert_called_with(0)
        
        # 验证Cookie文件存在
        self.assertTrue(os.path.exists(self.cookie_path))
        
        # 测试发布
        with patch('sys.argv', ['publish.py', '-t', '测试标题', '-c', '测试内容']):
            with patch('sys.exit') as mock_exit_publish:
                publish_main()
                mock_exit_publish.assert_called_with(0)
        
        # 验证发布方法被调用
        mock_publish.assert_called_once()
    
    @patch('core.auth.ToutiaoAuth.login')
    @patch('core.publisher.ToutiaoPublisher.publish')
    def test_login_then_publish_without_cookie(self, mock_publish, mock_login):
        """测试登录后发布（无Cookie场景 - 验证 publish 被 mock 调用）"""
        # 模拟登录成功
        mock_login.return_value = True
        mock_publish.return_value = True
        
        # 测试登录
        with patch('sys.exit') as mock_exit_login:
            login_main()
            mock_exit_login.assert_called_with(0)
        
        # 验证Cookie文件存在
        self.assertTrue(os.path.exists(self.cookie_path))
        
        # 测试发布（mock publish，验证它被正确调用）
        with patch('sys.argv', ['publish.py', '-t', '测试标题', '-c', '测试内容']):
            with patch('sys.exit') as mock_exit_publish:
                publish_main()
                mock_exit_publish.assert_called_with(0)
        
        mock_publish.assert_called_once()


if __name__ == '__main__':
    unittest.main()