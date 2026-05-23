from passlib.context import CryptContext

# 创建密码上下文对象
pwd_context = CryptContext(
    schemes=["bcrypt"], # 密码加密算法
    deprecated="auto" # 自动兼容算法过期或者升级
)

# 密码加密函数
def get_hash_password(password: str) -> str:
    return pwd_context.hash(password)

# 密码验证函数
def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    验证密码
    :param plain_password: 明文密码
    :param hashed_password: 密文密码
    """
    return pwd_context.verify(plain_password, hashed_password)






# =================================AES 加解密工具==================================
import base64
import os
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives import padding
from app.config import settings


def encrypt_password(plain_password: str) -> str:
    """
    使用 AES-256-CBC 加密密码

    参数:
        plain_password: 明文密码

    返回: Base64 编码的密文（格式: base64(iv + ciphertext)）

    为什么用 CBC 模式：
    - CBC（Cipher Block Chaining）是常用的对称加密模式。
    - 每次加密使用随机 IV（初始化向量），同样的明文加密后密文不同，更安全。
    - IV 和密文一起存储，解密时从密文中提取 IV。
    """
    key = settings.AES_SECRET_KEY.encode("utf-8")
    # AES-256 需要 32 字节密钥
    if len(key) < 32:
        key = key.ljust(32, b'\0')
    elif len(key) > 32:
        key = key[:32]

    # 生成随机 16 字节 IV
    iv = os.urandom(16)

    # PKCS7 填充（AES 要求数据长度是 16 字节的整数倍）
    padder = padding.PKCS7(128).padder()
    padded_data = padder.update(plain_password.encode("utf-8")) + padder.finalize()

    # AES-256-CBC 加密
    cipher = Cipher(algorithms.AES(key), modes.CBC(iv))
    encryptor = cipher.encryptor()
    ciphertext = encryptor.update(padded_data) + encryptor.finalize()

    # 返回 base64(iv + ciphertext)
    return base64.b64encode(iv + ciphertext).decode("utf-8")


def decrypt_password(encrypted_password: str) -> str:
    """
    解密 AES-256-CBC 加密的密码

    参数:
        encrypted_password: Base64 编码的密文

    返回: 明文密码
    """
    key = settings.AES_SECRET_KEY.encode("utf-8")
    if len(key) < 32:
        key = key.ljust(32, b'\0')
    elif len(key) > 32:
        key = key[:32]

    # 解码 base64
    raw_data = base64.b64decode(encrypted_password)

    # 提取 IV（前 16 字节）和密文（剩余部分）
    iv = raw_data[:16]
    ciphertext = raw_data[16:]

    # AES-256-CBC 解密
    cipher = Cipher(algorithms.AES(key), modes.CBC(iv))
    decryptor = cipher.decryptor()
    padded_data = decryptor.update(ciphertext) + decryptor.finalize()

    # 去除 PKCS7 填充
    unpadder = padding.PKCS7(128).unpadder()
    plain_data = unpadder.update(padded_data) + unpadder.finalize()

    return plain_data.decode("utf-8")

# =================================AES 加解密工具==================================

