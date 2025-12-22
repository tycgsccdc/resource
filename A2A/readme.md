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
from uagents import Agent, Context
from messages import MessageRequest, MessageResponse

# 1. 建立 Agent Bob
# seed 是種子碼，固定 seed 可以保證每次跑 Bob 的地址都一樣
bob = Agent(name="bob", seed="bob_secret_phrase_123", port=8000, endpoint=["http://127.0.0.1:8000/submit"])

# 2. 當 Bob 啟動時的動作
@bob.on_event("startup")
async def introduce_agent(ctx: Context):
    print(f"\n=== {ctx.name} 上線了 ===")
    print(f"我的通訊地址 (Address): {ctx.address}")
    print("請複製上面這串地址，貼到 Alice 的程式碼中。\n")

# 3. 定義收到訊息時的處理邏輯 (Protocol Handler)
# 這裡指定了 Bob 只聽得懂 MessageRequest 這種協議格式
@bob.on_message(model=MessageRequest, replies=MessageResponse)
async def handle_message(ctx: Context, sender: str, msg: MessageRequest):
    print(f"[{ctx.name}] 收到來自 {sender[-10:]}... 的訊息: {msg.text}")
    
    # 處理並回覆
    response_text = f"你好! 我收到了你的『{msg.text}』。我是 Bob。"
    await ctx.send(sender, MessageResponse(text=response_text))
    print(f"[{ctx.name}] 已回覆對方。")

if __name__ == "__main__":
    bob.run()
```

---

### 第四步：建立發送端 Agent (Alice)

建立檔案 `alice.py`。Alice 將會主動聯絡 Bob。

**注意**：下面的程式碼中有一個 `REPLACE_WITH_BOB_ADDRESS`，等一下要替換。

```python
# alice.py
from uagents import Agent, Context
from messages import MessageRequest, MessageResponse

# 1. 建立 Agent Alice (Port 要跟 Bob 不一樣)
alice = Agent(name="alice", seed="alice_secret_phrase_456", port=8001, endpoint=["http://127.0.0.1:8001/submit"])

# 2. 設定目標地址 (等一下執行 Bob 後，把顯示的地址貼在這裡)
BOB_ADDRESS = "把_BOB_的地址貼在這裡" 

# 3. 定義一個定時任務：每 5 秒發送一次訊息
@alice.on_interval(period=5.0)
async def send_message(ctx: Context):
    if "agent" in BOB_ADDRESS: # 簡單檢查有沒有填入地址
        msg = "哈囉 Bob，這是透過 A2A 協議傳送的訊息"
        print(f"[{ctx.name}] 正在發送訊息給 Bob...")
        # 使用 A2A 協議發送物件，而不是純文字
        await ctx.send(BOB_ADDRESS, MessageRequest(text=msg))

# 4. 定義收到回覆時的處理
@alice.on_message(model=MessageResponse)
async def handle_response(ctx: Context, sender: str, msg: MessageResponse):
    print(f"[{ctx.name}] 收到回覆: {msg.text}")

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