# bob.py
import os
from uagents import Agent, Context
from messages import MessageRequest, MessageResponse
from groq import Groq
from dotenv import load_dotenv

# 載入 .env 檔案
load_dotenv()

# 設定 Groq Client
api_key = os.environ.get("GROQ_API_KEY")
client = Groq(api_key=api_key) if api_key else None

# 1. 建立 Agent Bob
bob = Agent(name="bob", seed="bob_secret_phrase_123", port=8000, endpoint=["http://127.0.0.1:8000/submit"])

# 2. 當 Bob 啟動時的動作
@bob.on_event("startup")
async def introduce_agent(ctx: Context):
    print(f"\n=== Bob 上線了 ===") 
    print(f"我的通訊地址 (Address): {ctx.address}")
    print("請複製上面這串地址，貼到 Alice 的程式碼中。\n")

# 3. 定義收到訊息時的處理邏輯 (Protocol Handler)
@bob.on_message(model=MessageRequest, replies=MessageResponse)
async def handle_message(ctx: Context, sender: str, msg: MessageRequest):
    print(f"[Bob] Alice 回覆: {msg.text}")
    
    if client:
        try:
            chat_completion = client.chat.completions.create(
                messages=[
                    {
                        "role": "system",
                        "content": "你是 Bob，一個友善的人類。請用繁體中文50字內簡短回覆 Alice 的訊息，並延續話題。",
                    },
                    {
                        "role": "user",
                        "content": msg.text,
                    }
                ],
                model="openai/gpt-oss-20b",
            )
            response_text = chat_completion.choices[0].message.content
        except Exception as e:
            response_text = f"Bob 思考時發生錯誤: {str(e)}"
    else:
        response_text = "Bob (AI 未啟用): 請設定 GROQ_API_KEY 環境變數。"

    await ctx.send(sender, MessageResponse(text=response_text))
    print(f"[Bob] 已回覆: {response_text}")

if __name__ == "__main__":
    print(f"Bob Address: {bob.address}")
    with open("bob_address.txt", "w") as f:
        f.write(bob.address)
    bob.run()