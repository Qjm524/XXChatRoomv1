from flask import Flask, render_template, request, redirect, url_for, session
from flask_socketio import SocketIO, emit
import config
import requests
import json
import re

app = Flask(__name__)
app.config['SECRET_KEY'] = config.SECRET_KEY
socketio = SocketIO(app, async_mode=config.SOCKETIO_ASYNC_MODE)

# 保存在线用户信息
online_users = {}

# AI API验证函数
def validate_ai_api_key():
    """
    验证AI API密钥是否有效
    """
    import requests
    import json
    
    # 直接使用用户提供的API密钥
    ai_api_key = "sk-txatbnolryhjrsebtdmydkwayadwnudkqwelzsnerhxgalpq"
    ai_model_name = "Qwen/Qwen2.5-7B-Instruct"
    ai_api_url = "https://api.siliconflow.cn/v1/"
    
    headers = {
        "Authorization": f"Bearer {ai_api_key}",
        "Content-Type": "application/json"
    }
    
    data = {
        "model": config.AI_MODEL_NAME,
        "messages": [
            {"role": "system", "content": "你是一个测试助手。"},
            {"role": "user", "content": "测试"}
        ],
        "max_tokens": 1
    }
    
    # 打印调试信息
    print(f"正在验证AI API...")
    print(f"API URL: {ai_api_url}chat/completions")
    print(f"模型名称: {ai_model_name}")
    print(f"API密钥完整值: {ai_api_key}")
    
    data = {
        "model": ai_model_name,
        "messages": [
            {"role": "system", "content": "你是一个测试助手。"},
            {"role": "user", "content": "测试"}
        ],
        "max_tokens": 1
    }
    
    try:
        response = requests.post(
            f"{ai_api_url}chat/completions",
            headers=headers,
            json=data
        )
        
        print(f"响应状态码: {response.status_code}")
        print(f"响应头: {json.dumps(dict(response.headers), indent=2)}")
        print(f"响应内容: {response.text}")
        
        if response.status_code == 200:
            print("AI API密钥验证成功!")
            return True
        elif response.status_code == 401:
            print(f"AI API密钥验证失败: 401 Unauthorized")
            return False
        else:
            print(f"AI API验证失败: {response.status_code}")
            return False
    except Exception as e:
        print(f"AI API验证出错: {e}")
        import traceback
        traceback.print_exc()
        return False

# AI对话工具函数
def chat_with_ai(message, sid):
    """
    与AI进行对话，通过SSE格式获取响应
    :param message: 用户消息
    :param sid: 用户会话ID
    :return: AI响应消息
    """
    # 直接使用用户提供的API密钥
    ai_api_key = "sk-txatbnolryhjrsebtdmydkwayadwnudkqwelzsnerhxgalpq"
    ai_model_name = "Qwen/Qwen2.5-7B-Instruct"
    ai_api_url = "https://api.siliconflow.cn/v1/"
    
    # 准备API请求数据
    headers = {
        "Authorization": f"Bearer {ai_api_key}",
        "Content-Type": "application/json"
    }
    
    data = {
        "model": ai_model_name,
        "messages": [
            {"role": "system", "content": "你是成小理，一个友好的AI助手。请用简洁、自然的语言回答用户的问题。"},
            {"role": "user", "content": message}
        ],
        "stream": True,  # 启用流式响应
        "temperature": 0.7,
        "max_tokens": 1024
    }
    
    try:
        # 发送API请求
        response = requests.post(
            f"{ai_api_url}chat/completions",
            headers=headers,
            json=data,
            stream=True
        )
        
        response.raise_for_status()  # 检查请求是否成功
        
        # 处理流式响应
        ai_response = ""
        for line in response.iter_lines():
            if line:
                # 解析SSE格式
                line = line.decode('utf-8')
                if line.startswith('data: '):
                    data_line = line[6:]
                    if data_line == '[DONE]':
                        break
                    try:
                        chunk = json.loads(data_line)
                        if chunk.get('choices'):
                            delta = chunk['choices'][0].get('delta', {})
                            content = delta.get('content', '')
                            if content:
                                ai_response += content
                                # 通过SocketIO实时发送AI响应
                                emit('ai_response_chunk', {
                                    'content': content,
                                    'sid': sid
                                }, broadcast=True)
                    except json.JSONDecodeError:
                        continue
        
        return ai_response
    except requests.RequestException as e:
        print(f"AI API请求错误: {e}")
        # 提供更详细的错误信息
        error_message = "抱歉，AI服务暂时不可用，请稍后再试。"
        if hasattr(e, 'response'):
            if e.response.status_code == 401:
                error_message = "AI API认证失败，请检查API密钥是否正确。"
                print(f"API响应内容: {e.response.text}")
            elif e.response.status_code == 404:
                error_message = "AI API端点不存在，请检查API地址是否正确。"
                print(f"API响应内容: {e.response.text}")
            else:
                error_message = f"AI API请求失败 (状态码: {e.response.status_code})。"
                print(f"API响应内容: {e.response.text}")
        return error_message
    except Exception as e:
        print(f"AI对话处理错误: {e}")
        import traceback
        traceback.print_exc()  # 打印完整的错误堆栈
        return "抱歉，处理您的请求时出现错误，请稍后再试。"

@app.route('/')
def index():
    """首页重定向到登录页面"""
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    """登录页面"""
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        server = request.form['server']
        
        # 验证密码
        if password == config.LOGIN_PASSWORD:
            # 保存用户信息到会话
            session['username'] = username
            session['server'] = server
            return redirect(url_for('chat'))
        else:
            return render_template('login.html', servers=config.SERVERS, error='密码错误')
    
    return render_template('login.html', servers=config.SERVERS)

@app.route('/chat')
def chat():
    """聊天室页面"""
    if 'username' not in session:
        return redirect(url_for('login'))
    
    return render_template('chat.html', username=session['username'], server=session['server'])

@app.route('/logout')
def logout():
    """退出登录"""
    session.clear()
    return redirect(url_for('login'))

@socketio.on('connect')
def handle_connect():
    """处理新用户连接"""
    if 'username' in session:
        username = session['username']
        online_users[request.sid] = username
        emit('user_joined', {'username': username, 'message': f'{username} 加入了聊天室'}, broadcast=True)

@socketio.on('disconnect')
def handle_disconnect():
    """处理用户断开连接"""
    if request.sid in online_users:
        username = online_users[request.sid]
        del online_users[request.sid]
        emit('user_left', {'username': username, 'message': f'{username} 离开了聊天室'}, broadcast=True)

@socketio.on('send_message')
def handle_message(data):
    """处理用户发送的消息"""
    if 'username' in session:
        username = session['username']
        message = data['message']
        
        # 检查是否包含@成小理
        if '@成小理' in message:
            # 从消息中提取除@成小理外的内容
            ai_message = message.replace('@成小理', '').strip()
            if not ai_message:
                ai_message = '你好！'
            
            # 发送用户消息
            emit('receive_message', {
                'username': username, 
                'message': message, 
                'mentioned_users': ['成小理']
            }, broadcast=True)
            
            # 发送AI正在输入的提示
            emit('ai_typing', {
                'username': '成小理',
                'is_typing': True
            }, broadcast=True)
            
            # 调用AI对话函数
            ai_response = chat_with_ai(ai_message, request.sid)
            
            # 发送AI完成输入的提示
            emit('ai_typing', {
                'username': '成小理',
                'is_typing': False
            }, broadcast=True)
        # 检查是否包含@电影指令
        elif '@电影' in message:
            # 从消息中提取URL
            import re
            url_match = re.search(r'@电影\s+([^\s]+)', message)
            if url_match:
                movie_url = url_match.group(1)
                # 构建解析后的URL
                parsed_url = f'https://jx.m3u8.tv/jiexi/?url={movie_url}'
                # 创建iframe HTML
                iframe_html = f'<iframe src="{parsed_url}" width="400" height="400" frameborder="0" allowfullscreen></iframe>'
                # 发送包含iframe的消息
                emit('receive_message', {
                    'username': '系统',
                    'message': iframe_html,
                    'is_system': True,
                    'is_iframe': True
                }, broadcast=True)
            else:
                # 如果没有提供URL，发送提示消息
                emit('receive_message', {
                    'username': '系统',
                    'message': '@电影功能使用方法：@电影 [电影URL]',
                    'is_system': True
                }, broadcast=True)
        # 检查是否包含@音乐一下指令
        elif '@音乐一下' in message:
            # 发送用户消息
            emit('receive_message', {
                'username': username,
                'message': message
            }, broadcast=True)
            
            # 发送系统正在处理的提示
            emit('ai_typing', {
                'username': '系统',
                'is_typing': True
            }, broadcast=True)
            
            try:
                # 构建音乐加载状态HTML
                loading_html = f'''<div class="music-card">
                    <div class="music-loading">
                        <div class="spinner"></div>
                        <p>正在加载音乐...</p>
                    </div>
                </div>'''
                
                # 发送加载状态
                emit('receive_message', {
                    'username': '系统',
                    'message': loading_html,
                    'is_system': True,
                    'is_music_card': True,
                    'is_loading': True
                }, broadcast=True)
                
                # 调用音乐API获取随机音乐
                music_api_url = 'https://v2.xxapi.cn/api/randomkuwo'
                headers = {
                    'User-Agent': 'xiaoxiaoapi/1.0.0'
                }
                response = requests.get(music_api_url, headers=headers, timeout=10)
                response.raise_for_status()
                
                # 解析JSON响应
                music_data = response.json()
                
                if music_data.get('code') == 200 and music_data.get('data'):
                    data = music_data['data']
                    song_name = data.get('name', '未知歌曲')
                    singer = data.get('singer', '未知歌手')
                    cover_image = data.get('image', '')
                    song_url = data.get('url', '')
                    
                    # 构建音乐卡片HTML
                    music_card_html = f'''<div class="music-card">
                        <div class="music-card-header">
                            <img src="{cover_image}" alt="{song_name}封面" class="music-cover">
                        </div>
                        <div class="music-card-body">
                            <h3 class="music-title">{song_name}</h3>
                            <p class="music-singer">{singer}</p>
                            <audio controls class="music-player" preload="metadata">
                                <source src="{song_url}" type="audio/mpeg">
                                您的浏览器不支持音频播放功能
                            </audio>
                        </div>
                    </div>'''
                    
                    # 发送音乐卡片
                    emit('receive_message', {
                        'username': '系统',
                        'message': music_card_html,
                        'is_system': True,
                        'is_music_card': True
                    }, broadcast=True)
                else:
                    emit('receive_message', {
                        'username': '系统',
                        'message': '@音乐一下功能暂时不可用，请稍后再试。',
                        'is_system': True
                    }, broadcast=True)
            except requests.exceptions.RequestException as e:
                print(f"音乐API调用错误: {e}")
                emit('receive_message', {
                    'username': '系统',
                    'message': '@音乐一下功能调用失败：网络请求超时或API不可用。',
                    'is_system': True
                }, broadcast=True)
            except Exception as e:
                print(f"音乐处理错误: {e}")
                emit('receive_message', {
                    'username': '系统',
                    'message': '@音乐一下功能调用失败：处理音乐信息时出错。',
                    'is_system': True
                }, broadcast=True)
            
            # 发送系统完成处理的提示
            emit('ai_typing', {
                'username': '系统',
                'is_typing': False
            }, broadcast=True)
        # 检查是否包含@天气指令
        elif '@天气' in message:
            # 发送用户消息
            emit('receive_message', {
                'username': username,
                'message': message
            }, broadcast=True)
            
            # 发送系统正在处理的提示
            emit('ai_typing', {
                'username': '系统',
                'is_typing': True
            }, broadcast=True)
            
            try:
                # 从消息中提取城市名称
                import re
                city_match = re.search(r'@天气\s*\[([^\]]+)\]', message)
                if not city_match:
                    city_match = re.search(r'@天气\s+([^\s]+)', message)
                
                if not city_match:
                    emit('receive_message', {
                        'username': '系统',
                        'message': '@天气功能使用方法：@天气[城市] 或 @天气 城市',
                        'is_system': True
                    }, broadcast=True)
                    # 发送系统完成处理的提示
                    emit('ai_typing', {
                        'username': '系统',
                        'is_typing': False
                    }, broadcast=True)
                    return
                
                city = city_match.group(1)
                
                # 使用免费天气API替代方案
                # 使用高德地图天气API（无需手机绑定）
                # 注意：需要注册高德开发者账号获取API密钥
                # 这里使用一个公开的替代方案
                weather_api_url = f'https://wttr.in/{city}?format=j1'
                headers = {
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
                }
                response = requests.get(weather_api_url, headers=headers)
                response.raise_for_status()
                
                # 解析JSON响应
                weather_data = response.json()
                
                if 'current_condition' in weather_data and weather_data['current_condition']:
                    current = weather_data['current_condition'][0]
                    current_temp = current.get('temp_C', '')
                    humidity = current.get('humidity', '')
                    wind_speed = current.get('windspeedKmph', '') + ' km/h'
                    weather_desc = current.get('weatherDesc', [{}])[0].get('value', '')
                    observation_time = current.get('observation_time', '')
                    
                    # 获取天气图标
                    weather_icon = current.get('weatherIconUrl', [{}])[0].get('value', '')
                    
                    # 获取未来几天天气（取今天的）
                    forecast = weather_data.get('weather', [{}])[0]
                    date = forecast.get('date', '')
                    high_temp = forecast.get('maxtempC', '')
                    low_temp = forecast.get('mintempC', '')
                    wind_dir = forecast.get('winddir16Point', '')
                    
                    # 构建天气卡片HTML
                    weather_card_html = f'''<div class="weather-card">
                        <div class="weather-card-header">
                            <h2 class="city-name">{city}</h2>
                            <div class="date-info">{date} {observation_time}</div>
                        </div>
                        <div class="weather-card-body">
                            <div class="current-weather">
                                <img src="{weather_icon}" alt="{weather_desc}" class="weather-icon">
                                <div class="temperature">{current_temp}°C</div>
                                <div class="weather-type">{weather_desc}</div>
                            </div>
                            <div class="weather-details">
                                <div class="detail-item">
                                    <span class="detail-label">湿度</span>
                                    <span class="detail-value">{humidity}%</span>
                                </div>
                                <div class="detail-item">
                                    <span class="detail-label">风速</span>
                                    <span class="detail-value">{wind_speed}</span>
                                </div>
                                <div class="detail-item">
                                    <span class="detail-label">风向</span>
                                    <span class="detail-value">{wind_dir}</span>
                                </div>
                                <div class="detail-item">
                                    <span class="detail-label">气温范围</span>
                                    <span class="detail-value">{low_temp}°C ~ {high_temp}°C</span>
                                </div>
                            </div>
                        </div>
                    </div>'''
                    
                    # 发送天气卡片
                    emit('receive_message', {
                        'username': '系统',
                        'message': weather_card_html,
                        'is_system': True,
                        'is_weather_card': True
                    }, broadcast=True)
                else:
                    emit('receive_message', {
                        'username': '系统',
                        'message': f'未获取到{city}的天气信息。',
                        'is_system': True
                    }, broadcast=True)
            except requests.exceptions.RequestException as e:
                print(f"天气API调用错误: {e}")
                emit('receive_message', {
                    'username': '系统',
                    'message': '@天气功能调用失败：天气服务暂时不可用。',
                    'is_system': True
                }, broadcast=True)
            except Exception as e:
                print(f"天气处理错误: {e}")
                emit('receive_message', {
                    'username': '系统',
                    'message': '@天气功能调用失败：处理天气信息时出错。',
                    'is_system': True
                }, broadcast=True)
            
            # 发送系统完成处理的提示
            emit('ai_typing', {
                'username': '系统',
                'is_typing': False
            }, broadcast=True)
        # 检查是否包含其他预留接口的关键词
        elif any(keyword in message for keyword in ['@新闻', '@小视频']):
            response_message = f'[{message}] - 该功能正在建设中，敬请期待！'
            emit('receive_message', {'username': '系统', 'message': response_message, 'is_system': True}, broadcast=True)
        else:
            # 处理@用户功能
            mentioned_users = []
            # 查找所有@用户名的模式
            matches = re.finditer(r'@([\w\u4e00-\u9fa5]+)', message)
            
            for match in matches:
                mentioned_user = match.group(1)
                if mentioned_user in online_users.values():
                    mentioned_users.append(mentioned_user)
                    # 在消息中高亮显示@用户名（使用HTML格式）
                    message = message.replace(f'@{mentioned_user}', f'<span class="mention">@{mentioned_user}</span>')
            
            # 发送消息给所有人
            emit('receive_message', {
                'username': username, 
                'message': message, 
                'mentioned_users': mentioned_users
            }, broadcast=True)
            
            # 如果有被@的用户，给他们发送特殊通知
            for user in mentioned_users:
                # 找到被@用户的sid
                for sid, uname in online_users.items():
                    if uname == user:
                        emit('mention_notification', {
                            'from_user': username,
                            'message': message
                        }, room=sid)

if __name__ == '__main__':
    # 强制重新加载config模块，确保加载最新的配置
    import importlib
    importlib.reload(config)
    
    # 验证AI API密钥
    print("正在验证AI API密钥...")
    ai_api_valid = validate_ai_api_key()
    if not ai_api_valid:
        print("警告: AI API密钥验证失败，AI功能将不可用。")
    else:
        print("AI功能已准备就绪。")
    
    socketio.run(app, host='0.0.0.0', port=5000)
