# 文件管理模块

import os
import shutil
import hashlib
from typing import Dict, List, Any, Optional
from datetime import datetime

class FileManager:
    """文件管理器"""
    
    def __init__(self, base_dir: str = 'uploads'):
        """初始化文件管理器
        
        Args:
            base_dir: 基础目录
        """
        self.base_dir = base_dir
        self.allowed_extensions = ['.py', '.js', '.ts', '.html', '.css', '.java', '.cpp', '.c', '.h', '.md']
        self.max_file_size = 5 * 1024 * 1024  # 5MB
        
        # 创建基础目录
        os.makedirs(self.base_dir, exist_ok=True)
    
    def upload_file(self, file_content: str, filename: str, session_id: str) -> Dict[str, Any]:
        """上传文件
        
        Args:
            file_content: 文件内容
            filename: 文件名
            session_id: 会话ID
            
        Returns:
            文件信息
        """
        # 检查文件扩展名
        ext = os.path.splitext(filename)[1].lower()
        if ext not in self.allowed_extensions:
            raise ValueError(f"不支持的文件类型: {ext}")
        
        # 检查文件大小
        if len(file_content) > self.max_file_size:
            raise ValueError(f"文件大小超过限制: {len(file_content)} > {self.max_file_size}")
        
        # 创建会话目录
        session_dir = os.path.join(self.base_dir, session_id)
        os.makedirs(session_dir, exist_ok=True)
        
        # 生成唯一文件名
        timestamp = datetime.now().timestamp()
        file_hash = hashlib.md5((filename + str(timestamp)).encode()).hexdigest()
        unique_filename = f"{file_hash}{ext}"
        
        # 保存文件
        file_path = os.path.join(session_dir, unique_filename)
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(file_content)
        
        # 保存文件元数据
        file_info = {
            'file_id': unique_filename,
            'original_filename': filename,
            'session_id': session_id,
            'path': file_path,
            'size': len(file_content),
            'extension': ext,
            'uploaded_at': datetime.now().isoformat(),
            'last_modified': datetime.now().isoformat()
        }
        
        # 保存元数据到文件
        meta_path = os.path.join(session_dir, f"{unique_filename}.meta")
        with open(meta_path, 'w', encoding='utf-8') as f:
            import json
            json.dump(file_info, f, indent=2, ensure_ascii=False)
        
        return file_info
    
    def download_file(self, file_id: str, session_id: str) -> Optional[str]:
        """下载文件
        
        Args:
            file_id: 文件ID
            session_id: 会话ID
            
        Returns:
            文件内容，如果文件不存在返回None
        """
        file_path = os.path.join(self.base_dir, session_id, file_id)
        if not os.path.exists(file_path):
            return None
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return f.read()
        except Exception:
            return None
    
    def update_file(self, file_id: str, session_id: str, new_content: str) -> bool:
        """更新文件
        
        Args:
            file_id: 文件ID
            session_id: 会话ID
            new_content: 新内容
            
        Returns:
            是否更新成功
        """
        file_path = os.path.join(self.base_dir, session_id, file_id)
        if not os.path.exists(file_path):
            return False
        
        # 检查文件大小
        if len(new_content) > self.max_file_size:
            raise ValueError(f"文件大小超过限制: {len(new_content)} > {self.max_file_size}")
        
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(new_content)
            
            # 更新元数据
            meta_path = os.path.join(self.base_dir, session_id, f"{file_id}.meta")
            if os.path.exists(meta_path):
                import json
                with open(meta_path, 'r', encoding='utf-8') as f:
                    meta = json.load(f)
                meta['last_modified'] = datetime.now().isoformat()
                meta['size'] = len(new_content)
                with open(meta_path, 'w', encoding='utf-8') as f:
                    json.dump(meta, f, indent=2, ensure_ascii=False)
            
            return True
        except Exception:
            return False
    
    def delete_file(self, file_id: str, session_id: str) -> bool:
        """删除文件
        
        Args:
            file_id: 文件ID
            session_id: 会话ID
            
        Returns:
            是否删除成功
        """
        file_path = os.path.join(self.base_dir, session_id, file_id)
        meta_path = os.path.join(self.base_dir, session_id, f"{file_id}.meta")
        
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
            if os.path.exists(meta_path):
                os.remove(meta_path)
            return True
        except Exception:
            return False
    
    def list_files(self, session_id: str) -> List[Dict[str, Any]]:
        """列出会话中的所有文件
        
        Args:
            session_id: 会话ID
            
        Returns:
            文件列表
        """
        session_dir = os.path.join(self.base_dir, session_id)
        if not os.path.exists(session_dir):
            return []
        
        files = []
        for filename in os.listdir(session_dir):
            if filename.endswith('.meta'):
                continue
            
            meta_path = os.path.join(session_dir, f"{filename}.meta")
            if os.path.exists(meta_path):
                try:
                    import json
                    with open(meta_path, 'r', encoding='utf-8') as f:
                        meta = json.load(f)
                    files.append(meta)
                except Exception:
                    pass
        
        # 按上传时间排序
        files.sort(key=lambda x: x.get('uploaded_at', ''), reverse=True)
        return files
    
    def get_file_info(self, file_id: str, session_id: str) -> Optional[Dict[str, Any]]:
        """获取文件信息
        
        Args:
            file_id: 文件ID
            session_id: 会话ID
            
        Returns:
            文件信息，如果文件不存在返回None
        """
        meta_path = os.path.join(self.base_dir, session_id, f"{file_id}.meta")
        if not os.path.exists(meta_path):
            return None
        
        try:
            import json
            with open(meta_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            return None
    
    def copy_file(self, file_id: str, source_session: str, target_session: str) -> Optional[Dict[str, Any]]:
        """复制文件到另一个会话
        
        Args:
            file_id: 文件ID
            source_session: 源会话ID
            target_session: 目标会话ID
            
        Returns:
            新文件信息，如果复制失败返回None
        """
        # 读取源文件
        content = self.download_file(file_id, source_session)
        if not content:
            return None
        
        # 获取源文件信息
        source_info = self.get_file_info(file_id, source_session)
        if not source_info:
            return None
        
        # 上传到目标会话
        try:
            return self.upload_file(content, source_info['original_filename'], target_session)
        except Exception:
            return None
    
    def rename_file(self, file_id: str, session_id: str, new_filename: str) -> bool:
        """重命名文件
        
        Args:
            file_id: 文件ID
            session_id: 会话ID
            new_filename: 新文件名
            
        Returns:
            是否重命名成功
        """
        meta_path = os.path.join(self.base_dir, session_id, f"{file_id}.meta")
        if not os.path.exists(meta_path):
            return False
        
        try:
            import json
            with open(meta_path, 'r', encoding='utf-8') as f:
                meta = json.load(f)
            
            meta['original_filename'] = new_filename
            meta['last_modified'] = datetime.now().isoformat()
            
            with open(meta_path, 'w', encoding='utf-8') as f:
                json.dump(meta, f, indent=2, ensure_ascii=False)
            
            return True
        except Exception:
            return False
    
    def get_directory_size(self, session_id: str) -> int:
        """获取会话目录大小
        
        Args:
            session_id: 会话ID
            
        Returns:
            目录大小（字节）
        """
        session_dir = os.path.join(self.base_dir, session_id)
        if not os.path.exists(session_dir):
            return 0
        
        total_size = 0
        for root, dirs, files in os.walk(session_dir):
            for file in files:
                file_path = os.path.join(root, file)
                if os.path.isfile(file_path):
                    total_size += os.path.getsize(file_path)
        
        return total_size
    
    def clean_session_files(self, session_id: str):
        """清理会话文件
        
        Args:
            session_id: 会话ID
        """
        session_dir = os.path.join(self.base_dir, session_id)
        if os.path.exists(session_dir):
            try:
                shutil.rmtree(session_dir)
            except Exception:
                pass
    
    def get_file_extension(self, filename: str) -> str:
        """获取文件扩展名
        
        Args:
            filename: 文件名
            
        Returns:
            扩展名
        """
        return os.path.splitext(filename)[1].lower()
    
    def is_allowed_extension(self, filename: str) -> bool:
        """检查文件扩展名是否允许
        
        Args:
            filename: 文件名
            
        Returns:
            是否允许
        """
        ext = self.get_file_extension(filename)
        return ext in self.allowed_extensions
    
    def validate_file(self, file_content: str, filename: str) -> Dict[str, Any]:
        """验证文件
        
        Args:
            file_content: 文件内容
            filename: 文件名
            
        Returns:
            验证结果
        """
        result = {
            'valid': True,
            'errors': []
        }
        
        # 检查扩展名
        if not self.is_allowed_extension(filename):
            result['valid'] = False
            result['errors'].append(f"不支持的文件类型: {self.get_file_extension(filename)}")
        
        # 检查文件大小
        if len(file_content) > self.max_file_size:
            result['valid'] = False
            result['errors'].append(f"文件大小超过限制: {len(file_content)} > {self.max_file_size}")
        
        # 检查文件内容
        if not file_content.strip():
            result['valid'] = False
            result['errors'].append("文件内容不能为空")
        
        return result
