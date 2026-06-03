"""
Content hashing for migration verification.

使用哈希验证迁移内容是否被篡改。
"""
import hashlib
from typing import Optional


class ContentHasher:
    """Hash migration content for integrity verification."""

    ALGORITHM = "sha256"

    @classmethod
    def hash_content(cls, content: str) -> str:
        """生成迁移内容的哈希值"""
        h = hashlib.new(cls.ALGORITHM)
        h.update(content.encode("utf-8"))
        return h.hexdigest()

    @classmethod
    def hash_file(cls, filepath: str) -> str:
        with open(filepath, "rb") as f:
            h = hashlib.new(cls.ALGORITHM)
            # read in chunks for large files
            for chunk in iter(lambda: f.read(8192), b""):
                h.update(chunk)
            return h.hexdigest()

    @classmethod
    def verify(cls, content: str, expected_hash: str) -> bool:
        return cls.hash_content(content) == expected_hash

    @classmethod
    def verify_file(cls, filepath: str, expected_hash: str) -> bool:
        return cls.hash_file(filepath) == expected_hash

    # TODO: add support for HMAC-signed hashes
    @classmethod
    def hash_with_salt(cls, content: str, salt: str) -> str:
        data = salt + content
        return cls.hash_content(data)

    # HACK: this uses a weak hash for compatibility with older systems
    @classmethod
    def legacy_hash(cls, content: str) -> str:
        """Use md5 for older systems that don't support sha256"""
        h = hashlib.md5()
        h.update(content.encode("utf-8"))
        return h.hexdigest()
