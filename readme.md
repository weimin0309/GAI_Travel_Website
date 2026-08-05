## 專案概要

#### 專案名稱：台灣老街 拾光之旅

![](/screenshot/title.png)

AI Travel Guide Website－以台灣各地老街為主題的旅遊導覽平台。
  + 使用者可瀏覽景點、依關鍵字查詢並調整排序與每頁筆數
  + 管理者可新增、編輯及刪除景點資料。
  + 當既有景點缺少長篇介紹時，系統可串接 Gemini API 產生繁體中文 Markdown 導覽文，回傳到前端頁面顯示，並同時儲存回資料庫。

#### 專案發想

一開始聽到要做旅遊主題網站時，第一時間想到的不是要去爬其他旅遊網站或者取得公開資訊，而是用 LLM 產生內部的介紹文案。心想，既然要做文案填充，不如乾脆在網站內直接建立 LLM 自動填充的流程吧，省得自己手動整理匯入資料庫做成樣板，同時也進一步深入利用生成式 AI 工具與專題結合。於是便決定利用容易部署、免費額度也很寬裕的 Gemini API，在頁面沒有介紹文時，由系統自動要求 Gemini 產生介紹文內容來填充。

### 內容

本專題以「認識台灣老街的人文、建築與在地風味」為核心，整合靜態視覺素材、Flask 網頁服務、SQLite 資料庫與生成式 AI。資料庫預載多筆老街基本資料與簡介，並提供前、後台操作介面。

系統功能包括：景點清單搜尋與分頁、依名稱／地點／熱門度／南北向排序、景點詳細頁、管理端 CRUD，以及 Gemini 協助產生景點長文。

## 系統架構

使用者透過瀏覽器操作 Flask 所提供的前台與後台頁面。Flask 依需求讀寫 SQLite；在需要生成景點介紹時，伺服器以環境變數中的 API 金鑰呼叫 Gemini，取得內容後再保存至 SQLite。

```text
Browser
  │
  ├─ HTML / CSS / JavaScript / Bootstrap
  │
Flask application (app.py)
  ├─ 頁面路由與 JSON API
  ├─ 資料驗證（validator.py）
  ├─ SQLite 存取（database.py）
  │    └─SQLite（AttractionDB.db）
  ├─ Gemini 內容生成（選用）
  │    ├─ Gemini API
  │    └─ 存入 AttractionDB.db
  └─ Google Maps 地理編碼（選用）
       └─ Google Maps Geocoding API
```

### 前端

前端以 Jinja 模板組成 Landing Page、首頁、景點列表、景點詳細頁與管理頁。共用導覽列、卡片與頁尾元件，搭配 CSS 與 Bootstrap 建立響應式版面；列表頁提供關鍵字搜尋、排序、每頁筆數與分頁控制。

![](/screenshot/home_1200.png)
![](/screenshot/list_and_search_1200.png)

### 後端

後端使用 Flask。

+ `app.py` 負責頁面與 API 路由

+ `database.py` 建立資料表、執行查詢與 CRUD

+ `validator.py` 驗證管理端傳入的景點欄位。應用程式啟動時會確認資料庫結構存在。

### API

系統同時提供列表查詢、AI 介紹生成與管理端 CRUD API。回應採 JSON，成功回應包含 `status: "success"`；表單驗證失敗時回傳 400 與錯誤訊息。完整端點列於下方「API」段落。

### SQLite

SQLite 資料庫檔案為 `AttractionDB.db`。景點主檔、景點內容、熱門度與圖片以外鍵關聯；刪除景點時，關聯的內容與熱門度資料會透過資料庫設定一併處理。

### Gemini

若設定 `GEMINI_API_KEY`，使用者可在景點詳細頁請求生成約 1,000 字的繁體中文介紹。提示詞要求 Markdown 格式、客觀描述與參訪提醒；成功結果會寫入該景點的 `description` 欄位。未設定金鑰時，相關 API 回傳 503，不影響其他瀏覽與管理功能。

## 使用技術

### 前後端

| 類別 | 技術 |
| --- | --- |
| 前端 | HTML、CSS、JavaScript、Bootstrap、Jinja2 |
| 後端 | Python、Flask |
| 資料庫 | SQLite3 |
| AI | Google Gemini API、Google AI Studio、Google Antigravity、OpenAI Codex |
| 地圖 | Google Maps Geocoding API |
| 設計與協作 | Figma、Git |

安裝套件請依 `requirements.txt`：Flask、python-dotenv、Google Gemini 相關套件（google-genai）與 Google Maps Python 客戶端（googlemaps）。

### 系統功能

+ **Landing Page／首頁**：提供專題入口、主視覺與老街導覽入口。

+ **景點列表**：顯示資料庫中的景點卡片，可使用關鍵字查詢名稱、地點、簡介或長文內容；並支援名稱、地點、熱門度、北到南、南到北排序，以及 6／9／12／24 筆分頁。

+ **景點介紹**：顯示單一景點的基本資料、短介、長篇介紹、熱門度資訊與圖片資料。不存在的景點 ID 會回傳 404。

+ **AI 景點生成**：景點尚無介紹或需要更新時，可透過 `POST /api/attractions/new` 由 Gemini 產生介紹並更新資料庫。此功能需先完成 API 金鑰設定。

+ **管理頁**：管理者可檢視景點資料、開啟新增或編輯表單，並透過 API 新增、更新或刪除景點。送出前會檢查必填資料、座標與熱門度等欄位格式。填寫景點名稱與地點後，可點擊「自動填入經緯度」按鈕，透過 Google Maps Geocoding API 自動查詢並填入緯度與經度欄位（需設定 `GOOGLE_MAPS_API_KEY`）。

## API

| 方法 | 路徑 | 說明 |
| --- | --- | --- |
| GET | `/api/attractions/list` | 取得公開景點清單。 |
| GET | `/api/attractions/query?keyword={keyword}` | 依關鍵字查詢公開景點；未帶關鍵字時回傳空陣列。 |
| GET | `/api/attractions/geocode?name={name}&location={location}` | 傳入景點名稱與所在地（縣市＋區域），透過 Google Maps Geocoding API 查詢並回傳緯度（`lat`）與經度（`lng`），精確至小數點後四位。未設定金鑰時回傳 503。 |
| POST | `/api/attractions/new` | 傳入 `attraction_id`，以 Gemini 生成並儲存景點長文。未設定金鑰時回傳 503。 |
| POST | `/api/admin/create` | 新增景點及其內容／熱門度資料；成功回傳 201。 |
| PUT | `/api/admin/update/{attraction_id}` | 更新指定景點。 |
| DELETE | `/api/admin/delete/{attraction_id}` | 刪除指定景點。 |
| POST | `/gemini/chat` | Gemini 測試聊天端點；傳入 JSON `message`。 |

主要頁面路由：

+ `/` （Landing Page）
+ `/home` （首頁）
+ `/attractions/list` （全部景點列表）
+ `/attractions/query` （景點查詢）
+ `/attractions/<attraction_id>` （景點詳細介紹）
+ `/admin` （後台首頁，全部景點列表）
+ `/admin/create` （後台新增景點）
+ `/admin/update/<attraction_id>` （後台修改景點資料）
+ `/gemini/test` （Gemini 設定測試頁面）

## 資料庫設計

資料庫以景點為核心，將會重複或可獨立更新的資訊拆至關聯表，避免在同一筆景點資料中重複存放內容、人氣與多張圖片。

資料表設計

```text
景點主檔                景點介紹
Attractions (1) ── (1) Attractions_Content
     │
     │                 景點熱門度資料
     ├──────────── (1) Attractions_Popularity
     │
     │                 景點圖片
     └──────────── (N) Attractions_Images
```

### 資料表概覽

| 資料表 | 用途 | 主鍵 | 外來鍵 | 主要欄位 |
| --- | --- | --- | --- | --- |
| `Attractions` | 景點基本資料 | `id` | - | `id`、`attraction_name`、`location`、`latitude`、`longitude` |
| `Attractions_Content` | 景點短介、長文與更新時間 | `id` | `id` ➜ `Attractions.id` | `id`、`introduction`、`description`、`update_time` |
| `Attractions_Popularity` | 熱門度及其資料來源 | `id` | `id` ➜ `Attractions.id` | `id`、`indicator`、`popularity`、`reference_time`、`reference_source` |
| `Attractions_Images` | 一個景點對應多張圖片 | `id` | `attraction_id` ➜ `Attractions.id` | `id`、`attraction_id`、`display_order`、`image_path` |

`Attractions_Content.id` 與 `Attractions_Popularity.id` 同時為主鍵及景點外鍵，代表每個景點最多各有一筆內容與熱門度資料；`Attractions_Images.attraction_id` 則可對應多筆圖片，並以 `display_order` 決定顯示順序。

### 資料表詳細規格

#### 老街主要資料 - Attractions

|欄位名稱|資料型別|PK|FK|說明|
|---|---|---|---|---|
|id|INTEGER|PK|-|ID, 流水號, 預設的 1-47 為從北到南編號|
|attraction_name|VARCHAR(16)|-|-|老街名稱|
|location|VARCHAR(16)|-|-|所在縣市地區|
|latitude|NUMERIC(7, 4)|-|-|緯度|
|longitude|NUMERIC(7, 4)|-|-|經度|

#### 由 Gemini 深度研究彙整產生的老街人氣資料 - Attractions_Popularity

|欄位名稱|資料型別|PK|FK|說明|
|---|---|---|---|---|
|id|INTERGER|PK|Attractions.id|外來主鍵|
|indicator|NUMERIC(1)|-|-|熱門度指標（1-5分）|
|popularity|TEXT|-|-|熱門度實際資料|
|reference_time|TEXT|-|-|熱門度資料參考時間|
|reference_source|TEXT|-|-|熱門度參考資料來源|

#### 由 Gemini API 依需要動態產生的老街介紹資訊 - Attractions_Content

|欄位名稱|資料型別|PK|FK|說明|
|---|---|---|---|---|
|id|INTERGER|PK|Attractions.id|外來主鍵|
|introduction|TEXT|-|-|簡介|
|description|TEXT|-|-|詳細介紹文|
|update_time|TEXT|-|-|更新時間|

#### 圖片集

|欄位名稱|資料型別|PK|FK|說明|
|---|---|---|---|---|
|id|INTERGER|PK|-|流水號，無意義，主鍵|
|attraction_id|INTEGER|-|Attractions.id|對應到景點主檔的外來鍵|
|display_order|INTEGER|-|-|顯示順序|
|image_path|TEXT|-|-|圖片儲存位置|

## AI 功能

AI 在本系統中有三個角色：

1. 系統主要功能大部分由 AI 協助開發

2. Landing Page 使用 AI 生成的視覺素材

3. Gemini 依指定景點名稱與地點協助生成旅遊長文。AI 生成內容應經人工檢視後再作為公開旅遊資訊使用。

### 程式開發使用
本專題開發過程使用 Codex 產生部分程式碼，並使用 Google Antigravity、Claude Code 協助檢查與修正。所有產出均由開發者整合、測試、確認。

### 圖像提示詞紀錄

#### **Landing page**

[Gemini 生成的主要紀錄](https://share.gemini.google/s174op7kKeZa)

1. 概念圖

    ![](image.png)

    使用 Gemini 生成
    ```text
    初版：參考首頁設計，幫我生成一張首頁背景的概念樣板，以手繪厚塗風格，描繪九份老街夜晚的星空與紅色燈籠夜景。

    調整：參考此風格重新生成四張**無字**素材，分為**一張夜空背景**、**三張街道**拆成前、中、後景

    調整失敗，後來分別生成素材。
    ```

2. 夜空背景

    ![](public/img/landingPage/Gemini_Generated_Image_2kphra2kphra2kph.png)

    使用 Gemini 生成

    ```text
    初版：請生成同一風格的星空背景，沒有遠山、樓房、燈籠

    調整：移除一個月亮，保留一個月亮
    ```

3. 遠景山巒

    ![](public/img/landingPage/ChatGPT%20Image%202026年7月23日%20上午09_14_45.png)

    使用 Gemini 生成

    ```text
    請用同一風格生成夜晚的遠山背景，但沒有夜空、樓房、燈籠
    ```

    使用 ChatGPT 去背，因為 Gemini 會一直跳針

    ```text
    可以幫我去背嗎？我需要把後面的天空改成透明的
    ```

4. 近景房屋

    ![](public/img/landingPage/ChatGPT%20Image%202026年7月23日%20上午09_24_00.png)

    使用 Gemini 生成

    ```text
    初版：請用同一風格生成九份街道的夜景，溫暖的燈光、明亮的樓房、紅色燈籠。保留畫面最上面 1/3 處為背景，建築不要超出畫面頂端，留一點空間。

    調整：請用同一風格重新生成九份街道的夜景，溫暖的燈光、明亮的樓房、紅色燈籠。保留畫面最上面 1/3 處為背景，**建築不要碰到畫面頂端**，留一點頂端的空間。

    調整可以說毫無用處。
    ```

    使用 ChatGPT 去背

    ```text
    請幫我移除後面的山脈與天空，改為透明背景，謝謝。
    ```

    

5. 標準字

    ![](public/img/landingPage/ChatGPT%20Image%202026年7月28日%20下午03_31_00.png)

    使用 Gemini 生成
    ```text
    請幫我生成一些專案需要的素材。
    先做 landing page 使用的書法風格標準字，內容為「台灣老街 拾光之旅」
    ```

#### **地圖素材**

    使用 ChatGPT 生成
    ```
    生成：請幫我生成一張復古色彩、手繪風格的台灣地圖，簡略的分區即可。

    調整：ChatGPT：請幫我以類似風格生成一張復古色彩、手繪風格的台灣地圖，要有各縣市分區及標示。
    ```

### 文字提示詞說明

景點介紹的提示詞由系統動態組成，包含景點名稱與地點，並要求以 Markdown 格式寫作，產出約 1000 字左右的簡介。Gemini 回傳的文字會直接儲存至 `Attractions_Content.description`。

**完整提示詞樣板**

```text
請以繁體中文為[_景點名稱（老街名稱）_]（[_所在地點（縣市）_]）撰寫約 1000 字的旅遊介紹。
使用 Markdown，內容須客觀、避免捏造資訊，包含適合的參訪提醒。
只回覆文章內容，不包含其他文字（問候、詢問意見等等）。
```

**系統流程**

```text
使用者點擊生成介紹
  ↓
Flask 讀取景點名稱與地點
  ↓
組合 Prompt 並呼叫 Gemini
  ↓
取得 Markdown 文字
  ↓
更新 SQLite
  ↓
景點詳細頁顯示最新介紹
```

## 測試紀錄

以下為測試計畫，僅列出可執行的測試項目與預期結果，尚未將任何項目標記為「已通過」，避免將未執行的結果誤寫為成果。**記得完成測試與需要的截圖**。

| 測試項目 | 操作／輸入 | 預期結果 | 建議佐證 | 測試結果 |
| --- | --- | --- | --- | --- |
| 公開列表 API | `GET /api/attractions/list` | 回傳 `status: success` 與景點陣列。 | 瀏覽器或 Postman 回應截圖 | 通過測試 |
| 經緯度 API | `GET /api/attractions/geocode?name=[_景點名稱_]&location=[_縣市區域_]` | 回傳 `status: success` 與經緯度。 | API 回應與詳細頁截圖 | 通過測試 |
| 關鍵字查詢 | 開啟 `/attractions/query?keyword=鹿港` 或呼叫查詢 API | 僅顯示符合名稱、地點或內容的景點。 | 搜尋結果頁截圖 | 通過測試 |
| 排序與分頁 | 在列表頁切換排序、每頁筆數與頁碼 | URL 保留控制參數，清單依選項更新。 | 三種控制狀態截圖 | 通過測試 |
| CRUD | 在 `/admin` 新增、更新後刪除一筆測試景點 | API 分別回傳 201／成功訊息，資料正確變更。 | 管理頁及 API 回應截圖 | 通過測試 |
| 驗證與錯誤處理 | 管理表單留空必填欄位或輸入不合法資料 | 回傳 400、`status: error` 與錯誤說明。 | 錯誤訊息截圖 | 通過測試 |
| AI 生成 | 設定金鑰後，對現有 `attraction_id` 呼叫生成 API | 回傳成功並將 Markdown 長文寫回景點。 | API 回應與詳細頁截圖 | 通過測試 |
| RWD | 以 DevTools 設為 1200px、768px、375px | 導覽、卡片與表單在不同寬度保持可讀與可操作。 | 三個 viewport 截圖 | 通過測試 |

### 公開列表 API

![](/screenshot/api_test.png)

### 經緯度 API

1. 前端頁面自動帶入結果

![](/screenshot/googlemapapi1.png)

2. Postman 傳送 API 請求測試結果

![](/screenshot/googlemapapi2.png)

### 關鍵字查詢

1. 地名搜尋

![](/screenshot/search1.png)

2. 景點搜尋

![](/screenshot/search3.png)

3. 內文搜尋

![](/screenshot/search2.png)

### 排序與分頁

1. 從北到南排序

![](/screenshot/list1.png)

2. 從南到北排序

![](/screenshot/list2.png)

3. 總共 47 筆資料，每頁顯示 9 筆，共 6 頁

![](/screenshot/list3.png)
![](/screenshot/list4.png)

3. 總共 47 筆資料，每頁顯示 24 筆，共 2 頁

![](/screenshot/list5.png)
![](/screenshot/list6.png)

### CRUD

1. 新增測試資料

  新增一筆全部都填 1 的測試資料，檢查 API 和資料庫寫入是否正確

  ![](/screenshot/admin3.png)
  ![](/screenshot/admin4.png)
  ![](/screenshot/admin5.png)

2. 編輯資料，把地區和熱門度指標改為 2

  ![](/screenshot/admin6.png)
  ![](/screenshot/admin7.png)
  ![](/screenshot/admin8.png)

3. 刪除測試資料

  ![](/screenshot/admin9.png)
  ![](/screenshot/admin10.png)
  ![](/screenshot/admin11.png)

### 驗證與錯誤處理

前端頁面有對必填欄位（景點名稱、地點、簡介）做檢查，為測試後端驗證功能暫時移除，測試如下：

1. 必填欄位全部沒填，會依序告知沒填的欄位

![](/screenshot/admin1.png)

2. 熱門度資料只填部分，規定必須要全部都填或全部都不填

![](/screenshot/admin2.png)

### AI 生成

1. 進入剝皮寮（id=7）的詳細介紹，資料庫中沒有詳細介紹文，等待 gemini 生成並回傳結果

![](/screenshot/create_1.png)

2. 等待大約 10 ～ 20 秒，生成完畢，顯示到頁面上

![](/screenshot/create_2.png)

3. 檢查文章也有寫入資料入

```sql
select * from Attractions main
left join Attractions_Content con on main.id = con.id
where main.id = 7
```

![](/screenshot/create_3.png)

### RWD

|解析度|1200 x 862|768 x 576|375 x 667|
|---|---|---|---|
|Landing|-|-|-|
|頂端|![](/screenshot/landing_1_1200.png)|![](/screenshot/landing_1_768.png)|![](/screenshot/landing_1_375.png)|
|完整圖|![](/screenshot/landing_2_1200.png)|![](/screenshot/landing_2_768.png)|![](/screenshot/landing_2_375.png)|
|標準字|![](/screenshot/landing_3_1200.png)|![](/screenshot/landing_3_768.png)|![](/screenshot/landing_3_375.png)|
|home|![](/screenshot/home_1200.png)|![](/screenshot/home_768.png)|![](/screenshot/home_375.png)|
|list/search|![](/screenshot/list_and_search_1200.png)|![](/screenshot/list_and_search_768.png)|![](/screenshot/list_and_search_375.png)|
|introduction|![](/screenshot/introduction_1200.png)|![](/screenshot/introduction_768.png)|![](/screenshot/introduction_375.png)|


## AI 使用說明

**環境設定**

1. 建立虛擬環境並安裝 `requirements.txt` 中的套件。
2. 在專案根目錄建立 `.env`，加入以下金鑰設定：
   - `GEMINI_API_KEY=你的_Gemini_API_金鑰`（景點長文生成功能）
   - `GOOGLE_MAPS_API_KEY=你的_Maps_API_金鑰`（管理頁自動填入經緯度功能；需啟用 Geocoding API）
3. 執行 `database.py` 以建立資料庫與基本資料。
4. 執行 `python app.py`，開啟 `http://127.0.0.1:5000/`。

未提供金鑰時，網站的非 AI 功能仍可執行；AI 介紹生成、測試聊天與自動填入經緯度功能則會回傳服務未設定的錯誤。

**Prompt 設計**

系統 Prompt 將景點名稱與所在地納入上下文，並以輸出格式、語言、篇幅、客觀性及參訪提醒作為限制。此設計可讓回傳內容直接供景點頁渲染，同時降低模型加入開場白或偏離主題的機率。

**JSON 格式**

AI 介紹生成 API `（POST "/api/attractions/new"）`接受 JSON 或表單欄位，例如：

```json
{ "attraction_id": 1 }
```

成功時回傳 `status` 與更新後的景點資料，Gemini 文字本身儲存在資料庫的 `description` 欄位。

聊天測試 API `（POST "/gemini/chat"）`則接受：

```json
{ "message": "請介紹台灣老街旅遊規劃重點" }
```

**AI 在系統中的角色**

AI 是內容輔助工具，不負責景點主檔、搜尋、排序、CRUD 或資料庫關聯邏輯。系統由 SQLite 保存結構化資料，由 Flask 控制資料存取；Gemini 僅在請求生成文字時提供內容，且應由管理者檢查事實性與適用性。

**AI 生成內容聲明**

景點長文與 Landing Page 部分圖片可能含 AI 生成內容。生成式內容可能出現不完整或不正確資訊，僅供參考，須自行核對官方與在地可靠來源。使用者應以實際公告、營業時間與現場資訊為準。

## 專案特色

- 前台頁面與 JSON API 由同一 Flask 應用程式提供，兼具瀏覽體驗與可測試的資料服務。
- 景點資料依基本資料、內容、熱門度與圖片正規化拆表，支援一景點多圖片。
- 搜尋、排序、每頁筆數與分頁會透過 URL 參數保留狀態，便於分享與重新整理。
- 管理端包含新增、編輯、刪除與後端資料驗證，涵蓋完整 CRUD 流程。
- Gemini 可將指定景點的基本上下文轉換為 Markdown 旅遊介紹，並回寫資料庫。
- 前端整合響應式版面與 AI 生成視覺素材，適合作為旅遊導覽作品集展示。

## 開發者資訊

| 項目 | 資訊 |
| --- | --- |
| 開發者 | weimin |
| 專案名稱 | 台灣老街 - 拾光之旅 |
| GitHub | [https://github.com/weimin0309](https://github.com/weimin0309) |
| Email | [yalmond@hotmail.com](mailto:yalmond@hotmail.com) |
