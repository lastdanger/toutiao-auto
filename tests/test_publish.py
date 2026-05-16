#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
测试发布功能
"""
import unittest
import os
import json
import tempfile
from unittest.mock import patch, MagicMock
from scripts.publish import main, parse_args
from core.publisher import ToutiaoPublisher
from config import settings


class TestPublish(unittest.TestCase):
    """发布功能测试类"""
    
    def setUp(self):
        """测试前准备"""
        self.cookie_file = tempfile.NamedTemporaryFile(delete=False)
        self.cookie_path = self.cookie_file.name
        self.cookie_file.close()  # Windows 上必须先关闭句柄才能删除
        settings.COOKIE_FILE = self.cookie_path
        
        # 创建模拟Cookie数据
        self.mock_cookie_data = {
            "cookies": [{"name": "test_cookie", "value": "test_value"}],
            "expires": 9999999999
        }
        
        with open(self.cookie_path, 'w', encoding='utf-8') as f:
            json.dump(self.mock_cookie_data, f)
    
    def tearDown(self):
        """测试后清理"""
        try:
            if os.path.exists(self.cookie_path):
                os.unlink(self.cookie_path)
        except PermissionError:
            pass  # Windows 上临时文件可能被其他进程占用，忽略
    
    @patch('core.publisher.ToutiaoPublisher.publish')
    def test_publish_draft_success(self, mock_publish):
        """测试保存草稿成功"""
        # 模拟发布成功
        mock_publish.return_value = True
        
        # 模拟命令行参数
        with patch('sys.argv', ['publish.py', '-t', '测试标题', '-c', '测试内容']):
            args = parse_args()
            
            # 执行发布
            with patch('sys.exit') as mock_exit:
                main()
                mock_exit.assert_called_with(0)
                
                # 验证发布方法被调用
                mock_publish.assert_called_once()
    
    @patch('core.publisher.ToutiaoPublisher.publish')
    def test_publish_publish_success(self, mock_publish):
        """测试直接发布成功"""
        # 模拟发布成功
        mock_publish.return_value = True
        
        # 模拟命令行参数
        with patch('sys.argv', ['publish.py', '-t', '测试标题', '-c', '测试内容', '-m', 'publish']):
            args = parse_args()
            
            # 执行发布
            with patch('sys.exit') as mock_exit:
                main()
                mock_exit.assert_called_with(0)
                
                # 验证发布方法被调用
                mock_publish.assert_called_once()
    
    @patch('core.publisher.ToutiaoPublisher.publish')
    def test_publish_with_cover(self, mock_publish):
        """测试带封面图片的发布"""
        # 模拟发布成功
        mock_publish.return_value = True
        
        # 模拟命令行参数
        with patch('sys.argv', ['publish.py', '-t', '测试标题', '-c', '测试内容', '-i', 'test.jpg']):
            args = parse_args()
            
            # 执行发布
            with patch('sys.exit') as mock_exit:
                main()
                mock_exit.assert_called_with(0)
                
                # 验证发布方法被调用
                mock_publish.assert_called_once()
    
    @patch('core.publisher.ToutiaoPublisher.publish')
    def test_publish_with_images(self, mock_publish):
        """测试带正文图片的发布"""
        # 模拟发布成功
        mock_publish.return_value = True
        
        # 模拟命令行参数
        with patch('sys.argv', ['publish.py', '-t', '测试标题', '-c', '测试内容', '--images', 'img1.jpg,img2.jpg']):
            args = parse_args()
            
            # 执行发布
            with patch('sys.exit') as mock_exit:
                main()
                mock_exit.assert_called_with(0)
                
                # 验证发布方法被调用
                mock_publish.assert_called_once()
    
    @patch('core.publisher.ToutiaoPublisher.publish')
    def test_publish_failure(self, mock_publish):
        """测试发布失败"""
        # 模拟发布失败
        mock_publish.return_value = False
        
        # 模拟命令行参数
        with patch('sys.argv', ['publish.py', '-t', '测试标题', '-c', '测试内容']):
            args = parse_args()
            
            # 执行发布
            with patch('sys.exit') as mock_exit:
                main()
                mock_exit.assert_called_with(1)


if __name__ == '__main__':
    unittest.main()