# JWT 實作指南與 AI Agent 管理平台趨勢整理

本文檔整理自關於 JWT 架構設計、Agent 註冊管理平台選擇，以及 Linux 基金會最新 Agentic AI 標準的討論。

---

## 1. JWT (JSON Web Token) 實作架構說明

JWT 本質上是一種開放標準 (RFC 7519)，用於在各方之間作為 JSON 物件安全地傳輸資訊。以下針對兩種不同場景進行說明。

### 場景一：Account SSO JWT (使用者單一登入)
這是最常見的 B2C 或企業內部員工登入場景，通常結合 **OIDC (OpenID Connect)** 協議實作。

#### 實作流程 (Authorization Code Flow)
1.  **登入請求**：使用者在「應用程式 A」點擊登入，重導向至「認證中心 (IdP)」。
2.  **身分驗證**：使用者在 IdP 輸入帳號密碼。
3.  **發放 Token**：驗證成功後，IdP 簽發 JWT (`ID Token` + `Access Token`) 給「應用程式 A」。
4.  **存取資源**：應用程式 A 將 JWT 放入 HTTP Header (`Authorization: Bearer <token>`) 呼叫後端 API。
5.  **驗證 Token**：後端 API 使用公鑰驗證簽章與過期時間 (`exp`)。

#### 實作關鍵點
*   **Payload 設計**:
    *   `sub` (Subject): 使用者唯一 ID。
    *   `iss` (Issuer): 發放 Token 的伺服器網址。
    *   `aud` (Audience): 接收者 (如 app-id)。
    *   `exp`: 過期時間 (SSO 通常較短，搭配 Refresh Token)。
*   **安全性**: 建議使用 **非對稱加密 (RS256)**。Server 端只需公鑰即可驗證，無需保存 Secret。
*   **儲存**: 瀏覽器端建議存放在 `HttpOnly Cookie` 以防 XSS 攻擊。

---

### 場景二：Agent/Service JWT (服務對服務 / M2M)
這是 M2M (Machine-to-Machine) 場景，例如「訂單服務」呼叫「庫存服務」，無人類參與。

#### 實作流程 (Client Credentials Flow)
1.  **驗證請求**：Service A 持有 `Client ID` 與 `Client Secret` (或私鑰) 向 IdP 請求 Token。
2.  **發放 Token**：IdP 驗證後簽發 JWT Access Token。
3.  **服務呼叫**：Service A 帶著 JWT 呼叫 Service B。
4.  **權限驗證**：Service B 驗證簽章並檢查 `scope`。

#### 特殊實作：Self-Signed JWT (常見於 Google/AWS)
Service A 不跟 IdP 換 Token，直接用私鑰簽發 JWT 送給 Service B；Service B 預存 Service A 的公鑰直接驗證。

#### 實作關鍵點
*   **Payload 設計**:
    *   `sub`: 服務帳號 ID (Service Account ID)。
    *   `scope`: 權限聲明 (如 `read:inventory`)。
*   **機制**: 無需 Refresh Token，過期後重新用憑證申請即可。
*   **安全性**: `Client Secret` 或 `Private Key` 必須嚴格保存在 Server 端 (如 Vault)，不可洩漏至前端。

---

### JWT 場景比較與難度評估

| 特性 | Account SSO JWT (使用者)(既有SSO技術) | Agent/Service JWT (機器) |
| :--- | :--- | :--- |
| **主要對象** | 人類使用者 (User) | 程式/服務 (Machine) |
| **OAuth 模式** | Authorization Code Flow | Client Credentials Flow |
| **Payload `sub`** | User ID | Client ID / App Name |
| **互動方式** | 瀏覽器重導向 | 後端直接 HTTP 請求 |
| **開發難度** | **中等** (需處理前端重導向、Cookie、UX) | **簡單** (直線邏輯：API Key -> Token) |
| **備註** | **現行既有SSO技術** |- |

#### 實作建議
*   **不要從頭造輪子**：Java 使用 `jjwt` / `auth0-java`，Node.js 使用 `jsonwebtoken`，Python 使用 `PyJWT`。
*   **SSO 建議**：使用 Auth0、Firebase Auth、Keycloak 或 Entra ID 等現成服務，只需串接 SDK。
*   **Service 建議**：將其視為「進階版 API Key」，重點在於 Secret 的安全保管。


JWT結構 ![JWT圖片](https://www.miniorange.com/blog/assets/2023/jwt-structure.webp)


#### 參考來源網站:
*   Auth0 (OIDC 介紹): [Understand the OpenID Connect (OIDC) Flow](https://auth0.com/docs/get-started/authentication-and-authorization-flow/authorization-code-flow)
*   Auth0 (M2M 流程): [Client Credentials Flow](https://auth0.com/docs/get-started/authentication-and-authorization-flow/client-credentials-flow)
*   JWT.io (官方介紹): [Introduction to JSON Web Tokens](https://www.jwt.io/introduction)
*   Google Cloud (Service Account JWT): [Creating a self-signed JWT](https://cloud.google.com/iam/docs/keys-create-delete)
---

## 2. Agent 管理與註冊平台推薦

針對「使用者可以註冊多個 Agent」並「控制開放權限 (Registry/Marketplace)」的需求，推薦以下平台：

### 1. SaaS 類 (類似 App Store 模式)
適合想快速擁有「註冊 + 分享」功能，且不需自己維護基礎建設。

*   [**Coze (扣子) - (中國字節跳動)**](https://www.coze.com/)
    *   **優勢**：目前最成熟的 Agent 市集模式。
    *   **權限管理**：發布時可選「私有」、「團隊共享」或「發布到商店」。
    *   **API 能力**：支援將 Agent 發布為 API (Service JWT 場景)。
*   [**Poe**](https://poe.com/)
    *   **優勢**：強調社群分享，一鍵開放給大眾使用。
    *   **缺點**：API 串接能力較弱，偏向 C 端聊天。

### 2. 企業級 (Enterprise IT 管理)
適合需嚴格控管資安、整合公司內部 AD 權限的場景。

*   [**Microsoft Entra Agent ID (原 Azure AD)**](https://docs.microsoft.com/zh-tw/entra/identity/)
    *   **核心概念**：將 AI Agent 視為一種「數位身分 (Identity)」。
    *   **功能**：解決「誰可以呼叫這個 Agent」的 SSO/JWT 驗證問題，支援 Service-to-Service 授權。
*   [**TrueFoundry**](https://www.truefoundry.com/)
    *   **功能**：企業內部的 AI 模型與 Agent 註冊中心，具備審核與監控機制。

### 3. 開源自架 (Open Source Framework)
適合希望完全掌握程式碼與資料，建立私有分享平台。

*   [**Dify.AI (開源版)**](https://github.com/langgenius/dify/)
    *   **實作**：自架 Dify 服務，開啟多租戶模式。
    *   **分享**：內建「Explore (探索)」頁面供內部共享，亦可產生 Web App URL 對外開放。


---

## 3. Linux 基金會 Agentic AI 標準化趨勢

2025 年底，Linux 基金會宣布成立 **Agentic AI Foundation (AAIF)**，旨在統一 Agent 之間的溝通語言與規則，打破巨頭壟斷。

### 收編的三大核心標準

| 協議名稱 | 原捐贈者 | 作用與解決的問題 |
| :--- | :--- | :--- |
| [**Model Context Protocol (MCP)**](https://modelcontextprotocol.io/docs/getting-started/intro) | **Anthropic** | **連接標準**：定義 AI 模型如何連接外部數據與工具。讓 AI 連接資料源像插 USB 一樣通用，無需為每個服務重寫 Connector。 |
| [**AGENTS.md**](https://github.com/openai/agents.md) | **OpenAI** | **文件標準**：Agent 的「說明書」。定義專案結構與規則的 Markdown 格式，讓 Agent 能迅速理解代碼庫與規範。 |
| [**goose**](https://block.github.io/goose/) | **Block** | **執行框架**：本地端優先 (Local-first) 的 Agent 執行環境，專注於編碼與測試任務的可靠性。 |


### 未來規則願景
1.  **互通性 (Interoperability)**：不同廠牌的 Agent (如 Dify vs. Copilot) 應能透過標準協議互相指揮、呼叫。
2.  **標準化上下文 (Context)**：Agent 交換資訊時傳遞標準化的 Context，而非原始對話紀錄，提升效率與隱私。
3.  **信任與透明**：透過開源治理，防止底層協議被單一廠商鎖定 (Vendor Lock-in)。

### 對開發者的意義
*   **關注 MCP**：若要開發連接器，請優先研究 MCP 協議。
*   **導入 AGENTS.md**：在專案中加入此文件，為未來的 AI 協作做準備。
*   **生態整合**：未來的開發將更像「積木組裝」，而非從零打造。
