"""
GCM 渠道下载测试脚本
演示如何通过 GCM S3 渠道下载修改器
"""
import json
import urllib.request
import urllib.parse
import os

# GCM 配置
GCM_BASE_URL = "https://api.gamezonelabs.com"
GCM_SIGNED_URL_ENDPOINT = "https://api.gamezonelabs.com/downloadurl"
GCM_CLIENT_API_KEY = "t7u1RpTp6f7NFyGfFaRge52ztvs2lMkQ63mEMMAB"


def get_signed_download_url(file_path_on_s3: str) -> str:
    """
    通过 GCM 签名接口获取带签名的下载 URL
    
    Args:
        file_path_on_s3: S3 上的文件路径，如 "GCM/GCM Trainers/Crab Champions Trainer.exe"
    
    Returns:
        带签名的下载 URL
    """
    if not GCM_SIGNED_URL_ENDPOINT or not GCM_CLIENT_API_KEY:
        raise ValueError("GCM 签名接口或 API Key 未配置")
    
    url = GCM_SIGNED_URL_ENDPOINT + "?" + urllib.parse.urlencode({"filePath": file_path_on_s3})
    
    headers = {
        "x-api-key": GCM_CLIENT_API_KEY,
        "User-Agent": "python-requests/2.32.5",
        "Accept-Encoding": "gzip, deflate",
        "Accept": "*/*",
        "Connection": "keep-alive",
    }
    
    req = urllib.request.Request(url, headers=headers)
    
    with urllib.request.urlopen(req, timeout=30) as response:
        payload = response.read(1024 * 1024).decode("utf-8")
        data = json.loads(payload)
    
    signed_url = data.get("signedUrl")
    if not signed_url:
        raise ValueError(f"响应中未找到 signedUrl: {data}")
    
    return signed_url


def download_trainer(file_path_on_s3: str, output_dir: str) -> str:
    """
    下载 GCM 修改器
    
    Args:
        file_path_on_s3: S3 上的文件路径
        output_dir: 输出目录
    
    Returns:
        下载的文件路径
    """
    print(f"[1/2] 获取签名 URL: {file_path_on_s3}")
    signed_url = get_signed_download_url(file_path_on_s3)
    print(f"    签名 URL: {signed_url[:100]}...")
    
    # 从路径中提取文件名
    filename = os.path.basename(file_path_on_s3)
    output_path = os.path.join(output_dir, filename)
    
    print(f"[2/2] 下载文件: {filename}")
    req = urllib.request.Request(signed_url, headers={
        "User-Agent": "python-requests/2.32.5",
    })
    
    with urllib.request.urlopen(req, timeout=120) as response:
        content = response.read()
    
    with open(output_path, "wb") as f:
        f.write(content)
    
    print(f"    下载完成: {len(content)} bytes")
    print(f"    保存至: {output_path}")
    
    return output_path


def main():
    """测试下载一个 GCM 修改器"""
    # 创建输出目录
    output_dir = os.path.join(os.path.dirname(__file__), "demo1_downloads")
    os.makedirs(output_dir, exist_ok=True)
    
    # 测试下载 Crab Champions Trainer
    trainer_path = "GCM/GCM Trainers/Crab Champions Trainer.exe"
    
    print("=" * 60)
    print("GCM 渠道下载测试")
    print("=" * 60)
    
    try:
        downloaded_file = download_trainer(trainer_path, output_dir)
        print("\n" + "=" * 60)
        print("下载成功!")
        print(f"文件: {downloaded_file}")
        print("=" * 60)
    except Exception as e:
        print(f"\n下载失败: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
