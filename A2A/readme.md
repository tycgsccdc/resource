#### A2A Example


若要提到目前業界最接近「**真．A2A 通訊協議 (True Agent-to-Agent Protocol)**」標準的實作，首推 **Fetch.ai 開發的 `uAgents` 框架**。

這裡的關鍵區別在於：
1.  **去中心化身份**：每個 Agent 都有獨一無二地址 (Address)。
2.  **標準化溝通**：Agent 之間透過定義好的「資料模型 (Model)」交換訊息，而不僅僅是丟文字。
3.  **網路傳輸**：Agent 可以跑在不同的電腦、伺服器上，透過網路尋找彼此。

我們將模擬兩個獨立的程式（代表兩個不同的電腦），跑兩個 Agent：**Bob (接收者)** 和 **Alice (發送者)**。

---

### 第一步：安裝 uAgents

啟用虛擬環境
```bash
venv\Scripts\activate
```


請繼續使用剛才的 `venv` 環境（或者開一個新的），安裝這個專門的協議庫：

```bash
pip install uagents
```

---

### 第二步：定義「通訊協議」 (Shared Protocol)

在 A2A 協議中，雙方必須「講同一種語言」。我們需要定義一個資料格式。

請建立一個檔案 `messages.py`，這將被 Bob 和 Alice 共同引用：

```python
# messages.py
from uagents import Model

# 定義請求格式 (Alice 寄給 Bob)
class MessageRequest(Model):
    text: str

# 定義回覆格式 (Bob 回給 Alice)
class MessageResponse(Model):
    text: str
```
*(這就是「協議」的核心：定義資料結構)*

---

### 第三步：建立接收端 Agent (Bob)

建立檔案 `bob.py`。Bob 就像一個伺服器，啟動後會產生一個地址，等待別人呼叫。

```python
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
```

---

### 第四步：建立發送端 Agent (Alice)

建立檔案 `alice.py`。Alice 將會主動聯絡 Bob。

**注意**：下面的程式碼中有一個 `REPLACE_WITH_BOB_ADDRESS`，等一下要替換。

```python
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
```

---

### 第五步：執行這場「真正的 A2A」演示

這需要開 **兩個** 終端機視窗（因為這是兩個獨立的程式/程序）。

#### 1. 啟動 Bob
在第一個終端機執行：
```bash
python bob.py
```
你會看到類似這樣的輸出：
> 我的通訊地址 (Address): **agent1q...xyz**

#### 2. 啟動 Alice
在第二個終端機執行：
```bash
python alice.py
```
打開 `alice.py`，`BOB_ADDRESS` 的變數值會自動讀取TXT檔中的地址。

### 觀察結果

初始話題在alice.py中設定，Bob會回覆。

你會看到兩個終端機開始「隔空對話」：

1.  **Terminal Alice**: `正在發送訊息給 BOB_ADDRESS...`
2.  **Terminal Bob**: `收到來自 BOB_ADDRESS 的訊息: 哈囉 Bob...`
3.  **Terminal Bob**: `已回覆對方。`
4.  **Terminal Alice**: `收到回覆: `

---

### 為什麼這才是「真正的 A2A Protocol」？

1.  **獨立性 (Autonomy)**：Bob 和 Alice 是兩個完全獨立的 Python 程序 (Process)。甚至你可以把 `bob.py` 放在你的電腦，`alice.py` 放在你朋友的電腦（只要網路能通，或者透過 Fetch.ai 的 Almanac 註冊），它們依然能溝通。
2.  **結構化協議 (Schema)**：不同於 AutoGen 主要是傳送自然語言 (String) 給 LLM 看，這裡傳送的是 `MessageRequest` (Object)。這是電腦系統整合的關鍵——**雙方都知道資料的欄位是什麼**。
3.  **地址 (Addressing)**：使用 `agent1q...` 這種 DID (Decentralized Identifier) 格式，這是 Web3 和 A2A 網際網路的標準定址方式，而不是單純的 IP 位址。


這個 Demo 展示了 **Agent 網路** 的雛形：不僅僅是聊天，而是透過標準協議交換數據。
