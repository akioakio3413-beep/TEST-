import os
import requests
from flask import Flask, request, abort
from linebot import LineBotApi, WebhookHandler
from linebot.models import MessageEvent, TextMessage, TextSendMessage

app = Flask(__name__)

# 環境変数から取得
LINE_CHANNEL_ACCESS_TOKEN = os.getenv("LINE_CHANNEL_ACCESS_TOKEN")
LINE_CHANNEL_SECRET = os.getenv("LINE_CHANNEL_SECRET")
OPENWEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY")

line_bot_api = LineBotApi(LINE_CHANNEL_ACCESS_TOKEN)
handler = WebhookHandler(LINE_CHANNEL_SECRET)

@app.route("/callback", methods=['POST'])
def callback():
    signature = request.headers['X-Line-Signature']
    body = request.get_data(as_text=True)
    try:
        handler.handle(body, signature)
    except Exception as e:
        print(f"Error: {e}")
        abort(400)
    return 'OK'

@handler.add(MessageEvent, message=TextMessage)
def handle_message(event):
    message_text = event.message.text.strip()
    
    if message_text.endswith("天気"):
        city = message_text[:-2]  # 「東京天気」→「東京」
        reply = get_weather(city)
    else:
        reply = f"受け取りました：{message_text}"
    
    try:
        line_bot_api.reply_message(
            event.reply_token,
            TextSendMessage(text=reply)
        )
    except Exception as e:
        print(f"LINE reply error: {e}")

def get_weather(city):
    url = f"https://api.openweathermap.org/data/2.5/forecast?q={city}&appid={OPENWEATHER_API_KEY}&units=metric&lang=ja"
    print(f"Requesting URL: {url}")  # デバッグ用
    try:
        res = requests.get(url)
        data = res.json()

        if res.status_code != 200:
            return f"{city}の天気情報を取得できませんでした。都市名を確認してください。"

        # 今日の最高/最低気温
        temps = [entry['main']['temp'] for entry in data['list'][:8]]  # 3時間ごと×8=24h
        max_temp = max(temps)
        min_temp = min(temps)

        # 3時間ごとの降水確率
        pops = []
        for entry in data['list'][:8]:
            time = entry['dt_txt']
            pop = entry.get('pop', 0) * 100  # 確率を%に
            pops.append(f"{time[-8:-3]}: {pop:.0f}%")

        pop_str = "\n".join(pops)

        reply = (
            f"{city}の天気予報（今日）\n"
            f"最高気温: {max_temp:.1f}℃\n"
            f"最低気温: {min_temp:.1f}℃\n\n"
            f"3時間ごとの降水確率:\n{pop_str}"
        )
        return reply

    except Exception as e:
        print(f"Weather API error: {e}")
        return f"{city}の天気情報を取得できませんでした。"

if __name__ == "__main__":
    port = int(os.getenv("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
