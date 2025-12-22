# messages.py
from uagents import Model

# 定義請求格式 (Alice 寄給 Bob)
class MessageRequest(Model):
    text: str

# 定義回覆格式 (Bob 回給 Alice)
class MessageResponse(Model):
    text: str