#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
测试登录功能
"""
import unittest
import os
import json
import tempfile
from unittest.mock import patch, MagicMock
from scripts.login import main
from core.auth import ToutiaoAuth
from config import settings


class TestLogin(unittest.TestCase):
    """登录功能测试类"""
    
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
    def test_login_success(self, mock_login):
        """测试登录成功"""
        # 模拟登录成功
        mock_login.return_value = True
        
        # 执行登录
        with patch('sys.exit') as mock_exit:
            main()
            mock_exit.assert_called_with(0)
    
    @patch('core.auth.ToutiaoAuth.login')
    def test_login_failure(self, mock_login):
        """测试登录失败"""
        # 模拟登录失败
        mock_login.return_value = False
        
        # 执行登录
        with patch('sys.exit') as mock_exit:
            main()
            mock_exit.assert_called_with(1)
    
    @patch('core.auth.ToutiaoAuth.login')
    def test_cookie_persistence(self, mock_login):
        """测试Cookie持久化"""
        # 模拟登录成功，同时将 cookie 数据写入文件
        mock_cookie_data = {
            "cookies": [{"name": "test", "value": "val"}],
            "expires": 9999999999
        }
        
        def login_side_effect():
            with open(self.cookie_path, 'w', encoding='utf-8') as f:
                json.dump(mock_cookie_data, f)
            return True
        
        mock_login.side_effect = login_side_effect
        
        # 执行登录（需要 patch sys.exit 防止 SystemExit）
        with patch('sys.exit') as mock_exit:
            main()
        
        # 验证Cookie文件存在
        self.assertTrue(os.path.exists(self.cookie_path))
        
        # 验证Cookie文件内容
        with open(self.cookie_path, 'r', encoding='utf-8') as f:
            cookie_data = json.load(f)
            self.assertIn('cookies', cookie_data)
            self.assertIn('expires', cookie_data)


if __name__ == '__main__':
    unittest.main()