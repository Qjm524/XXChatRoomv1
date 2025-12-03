# 应用配置文件

# Flask 应用配置
SECRET_KEY = 'your-secret-key-here'
DEBUG = True

# WebSocket 服务器配置
SOCKETIO_MESSAGE_QUEUE = 'redis://'
SOCKETIO_ASYNC_MODE = 'eventlet'
ASYNC_MODE = 'eventlet'  # 使用eventlet作为异步模式

# 服务器地址列表（用于登录页面的下拉选择）
SERVER_ADDRESSES = {
    'local': '本地局域网',
    'server1': '服务器一',
    'server2': '服务器二',
    'server3': '服务器三'
}

# 兼容app.py中使用的变量名
SERVERS = SERVER_ADDRESSES

# 固定登录密码
FIXED_PASSWORD = '123456'

# 兼容app.py中使用的变量名
LOGIN_PASSWORD = FIXED_PASSWORD

# AI接口配置
AI_API_KEY = "sk-txatbnolryhjrsebtdmydkwayadwnudkqwelzsnerhxgalpq"
AI_MODEL_NAME = "Qwen/Qwen2.5-7B-Instruct"
AI_API_URL = "https://api.siliconflow.cn/v1/"