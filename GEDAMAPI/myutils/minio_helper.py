import io
import json
import logging
import mimetypes
from datetime import timedelta
from minio import Minio
from minio.error import S3Error
from django.conf import settings


logger = logging.getLogger(__name__)

"""
MinIO中文文档
https://minio.org.cn/docs/minio/windows/index.html
"""
class MinioManager:
    _default_bucket_created = False
    _default_bucket_name = "default"

    def __init__(self, endpoint, access_key, secret_key, secure, bucket_name):
        self.client = Minio(
            endpoint, 
            access_key, 
            secret_key, 
            secure=secure
        )
        self.secure = secure
        self.endpoint = endpoint
        self.bucket_name = self.check_bucket_exists(bucket_name)
        if MinioManager._default_bucket_created == False:
            self.create_default_bucket()

    def check_bucket_exists(self, bucket_name):
        """
        检查桶是否存在，不存在则创建
        """
        try:
            if not self.client.bucket_exists(bucket_name):
                self.client.make_bucket(bucket_name)
            return bucket_name
        except S3Error as e:
            print(f"Error creating bucket: {e}")
            return None
        except Exception as e:
            # MinIO 不可达等连接异常不应阻塞应用启动（本地开发环境可能未部署 MinIO）
            logger.error(f"MinIO 连接失败，跳过桶检查: {e}")
            return bucket_name
        
    def create_default_bucket(self):
        """
        创建默认桶，桶内文件对所有人可读和下载
        """
        try:
            # 创建桶
            if not self.client.bucket_exists(MinioManager._default_bucket_name):
                self.client.make_bucket(MinioManager._default_bucket_name)
            
            # 设置桶策略为download
            policy = {
                "Version": "2012-10-17",
                "Statement": [
                    {
                        "Action": ["s3:GetBucketLocation", "s3:ListBucket"],
                        "Effect": "Allow",
                        "Principal": {"AWS": ["*"]},
                        "Resource": [f"arn:aws:s3:::{MinioManager._default_bucket_name}"]
                    },
                    {
                        "Action": ["s3:GetObject"],
                        "Effect": "Allow",
                        "Principal": {"AWS": ["*"]},
                        "Resource": [f"arn:aws:s3:::{MinioManager._default_bucket_name}/*"]
                    }
                ]
            }
            policy = json.dumps(policy)
            self.client.set_bucket_policy(MinioManager._default_bucket_name, policy)
            MinioManager._default_bucket_created = True
        except Exception as e:
            logger.error(f"Error creating default bucket: {e}")

    def put_object(self, obj_name, content):
        """对象上传"""
        try:
            if not content or content == "[]":
                return
            if type(content) != str:
                content = json.dumps(content, ensure_ascii=False, indent=4).encode('utf-8')
                json_stream = io.BytesIO(content)
                self.client.put_object(
                    bucket_name=self.bucket_name,
                    object_name=obj_name,
                    data=json_stream,
                    length=len(content),
                    content_type='application/json'
                )
                print('JSON文件上传成功')
        except S3Error as e:
            print(f"Error uploading object: {e}")

    def get_object(self, obj_name):
        """获取对象数据"""
        content = []
        try:
            response = self.client.get_object(self.bucket_name, obj_name)
            content = response.read().decode('utf-8')
            try:
                content = json.loads(content)
            except:
                pass
            response.close()
            response.release_conn()
        except S3Error as e:
            print(f"Error getting object: {e}")
        return content
    
    def get_object_temp_url_link(self, obj_name):
        '''获取对象临时链接'''
        try:
            url = self.client.presigned_get_object(
                self.bucket_name,
                obj_name,
                timedelta(seconds=300)
            )
            return {
                "actualSignedRequestHeaders":{
                    "host": self.endpoint,
                },
                "signedUrl":url
            }
        except S3Error as e:
            print(f"Error generating presigned URL: {e}")
            return None
        
    def upload_file(self, obj_name, local_path, default_bucket=True):
        """文件上传"""
        # 获取文件MIME类型
        file_name = local_path.split("/")[-1]
        content_type, _ = mimetypes.guess_type(file_name) or "application/octet-stream"
        try:
            if default_bucket:
                self.client.fput_object(
                    self._default_bucket_name,
                    obj_name,
                    local_path,
                    content_type=content_type
                )
                print("上传完成")
                url_http = "http" if self.secure == False else "https"
                return f"{url_http}://{self.endpoint}/{self._default_bucket_name}/{obj_name}"
            else:
                self.client.fput_object(
                    self.bucket_name,
                    obj_name,
                    local_path,
                    content_type=content_type
                )
                print("上传完成")
                url_http = "http" if self.secure == False else "https"
                return f"{url_http}://{self.endpoint}/{self.bucket_name}/{obj_name}"
        except S3Error as e:
            print(f"Error uploading file: {e}")
            return None
        
    def delete_file(self, obj_name):
        """删除文件"""
        try:
            self.client.remove_object(self.bucket_name, obj_name)
            print("删除成功")
        except S3Error as e:
            print(f"Error deleting file: {e}")
            return None
        

# if __name__ == "__main__":
#     import os
#     MINIO_CONFIG = {
#         "MINIO_ENDPOINT": os.getenv("MINIO_ENDPOINT", "localhost:9001"),
#         "MINIO_ACCESS_KEY": os.getenv("MINIO_ACCESS_KEY", "minioadmin"),
#         "MINIO_SECRET_KEY": os.getenv("MINIO_SECRET_KEY", "minioadmin"),
#         "MINIO_BUCKET_NAME": os.getenv("MINIO_BUCKET_NAME", "dydgedam"),
#         "MINIO_SECURE": os.getenv("MINIO_SECURE", "false").lower() == "true",
#     }
#     obj_helper = MinioManager(
#         endpoint=MINIO_CONFIG['MINIO_ENDPOINT'],
#         access_key=MINIO_CONFIG['MINIO_ACCESS_KEY'],
#         secret_key=MINIO_CONFIG['MINIO_SECRET_KEY'],
#         secure=MINIO_CONFIG['MINIO_SECURE'],
#         bucket_name=MINIO_CONFIG['MINIO_BUCKET_NAME']
#     )
#     url = obj_helper.upload_file(
#         "test.png",
#         "C:\\Users\\admin\\Desktop\\数据说明.png"
#     )
#     print(url)

obj_helper = MinioManager(
    endpoint=settings.MINIO_CONFIG['MINIO_ENDPOINT'],
    access_key=settings.MINIO_CONFIG['MINIO_ACCESS_KEY'],    
    secret_key=settings.MINIO_CONFIG['MINIO_SECRET_KEY'],
    secure=settings.MINIO_CONFIG['MINIO_SECURE'],
    bucket_name=settings.MINIO_CONFIG['MINIO_BUCKET_NAME']
)