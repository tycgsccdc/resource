# alice.py
import time
import os
import asyncio
from uagents import Agent, Context
from messages import MessageRequest, MessageResponse
from groq import Groq
from dotenv import load_dotenv

# 載入 .env 檔案
load_dotenv()

# 設定 Groq Client
api_key = os.environ.get("GROQ_API_KEY")
client = Groq(api_key=api_key) if api_key else None

# 1. 建立 Agent Alice
alice = Agent(name="alice", seed="alice_secret_phrase_456", port=8001, endpoint=["http://127.0.0.1:8001/submit"])

# 2. 設定目標地址 (自動讀取 bob_address.txt)
BOB_ADDRESS = ""
while not BOB_ADDRESS:
    if os.path.exists("bob_address.txt"):
        with open("bob_address.txt", "r") as f:
            BOB_ADDRESS = f.read().strip()
        if BOB_ADDRESS:
            print(f"[Alice] 成功讀取 Bob 地址: {BOB_ADDRESS}")
            break
    print("[Alice] 等待 Bob 上線並產生地址...")
    time.sleep(2) 

# 3. 啟動時發送第一則訊息
@alice.on_event("startup")
async def start_conversation(ctx: Context):
    if "agent" in BOB_ADDRESS:
        msg = "哈囉 Bob，我們來聊聊時間旅行吧"
        print(f"[Alice] 正在發送第一則訊息給 Bob...")
        await ctx.send(BOB_ADDRESS, MessageRequest(text=msg))

# 4. 定義收到回覆時的處理 (並繼續對話)
@alice.on_message(model=MessageResponse)
async def handle_response(ctx: Context, sender: str, msg: MessageResponse):
    print(f"[Alice] Bob 回覆: {msg.text}")
    
    # 模擬思考時間，避免對話太快
    await asyncio.sleep(3)

    if client:
        try:
            chat_completion = client.chat.completions.create(
                messages=[
                    {
                        "role": "system",
                        "content": "你是 Alice，一個友善的人類。請用繁體中文50字內簡短回覆 Bob 的訊息，並延續話題。",
                    },
                    {
                        "role": "user",
                        "content": msg.text,
                    }
                ],
                model="openai/gpt-oss-20b",
            )
            reply_text = chat_completion.choices[0].message.content
        except Exception as e:
            reply_text = f"Alice 思考時發生錯誤: {str(e)}"
    else:
        reply_text = "Alice (AI 未啟用): 請設定 GROQ_API_KEY 環境變數。"

    print(f"[Alice] 回覆 Bob: {reply_text}")
    await ctx.send(sender, MessageRequest(text=reply_text))

if __name__ == "__main__":
    alice.run()