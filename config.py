# config.py - 数据库配置文件

DB_USER = 'pet_admin'
DB_PASSWORD = 'pet123456'
DB_HOST = 'localhost'
DB_PORT = 3306
DB_NAME = 'pet_health'

SQLALCHEMY_DATABASE_URI = f'mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}'
SQLALCHEMY_TRACK_MODIFICATIONS = False
SECRET_KEY = 'pet-health-secret-key-2026'
