import sqlite3
from datetime import datetime

# Tables schema
DB_NAME = "AttractionDB.db"

# 預先建置的資料，老街主要資料
TABLE_ATTRACTIONS = "Attractions"
COL_A_ID            = "id"                  # INTEGER       PK 流水號
COL_A_NAME          = "attraction_name"     # VARCHAR(16)   老街名稱
COL_A_LOCATION      = "location"            # VARCHAR(16)   所在縣市地區
COL_A_LATITUDE      = "latitude"            # NUMERIC(7, 4) 緯度 # 預設排序請用緯度由北到南
COL_A_LONGTITUDE    = "longitude"           # NUMERIC(7, 4) 經度

# 預先建置的資料，老街人氣資料
TABLE_ATTRACTIONS_POPULARITY = "Attractions_Popularity"
COL_AP_ID           = "id"                  # PK & FK       [COL_A_ID]
COL_AP_INDICATOR    = "indicator"           # NUMERIC(1)    熱門度指標（1-5分）
COL_AP_POPULARITY   = "popularity"          # TEXT          熱門度實際資料
COL_AP_REF_TIME     = "reference_time"      # TEXT          熱門度資料參考時間
COL_AP_REF_SRC      = "reference_source"    # TEXT          熱門度參考資料來源

# 由 Gemini API 胡謅(X)動態產生的資料，老街介紹資訊
TABLE_ATTRACTIONS_CONTENT = "Attractions_Content"
COL_AC_ID           = "id"                  # PK & FK [COL_A_ID]
COL_AC_DESC         = "description"         # TEXT          介紹文
COL_AC_UPDATE_TIME  = "update_time"         # TEXT          更新時間

# 圖片集，隨便找找，有空再補
TABLE_ATTRACTIONS_IMAGES = "Attractions_Images"
COL_AI_ID           = "id"                  # INTEGER PK    流水號
COL_AI_AID          = "attraction_id"       # INTEGER FK    [COL_A_ID]
COL_AI_ORDER        = "display_order"       # INTEGER       顯示順序
COL_AI_PATH         = "image_path"          # TEXT          圖片儲存位置

def initial_database():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("PRAGMA foreign_keys = ON;")  # 開啟外鍵約束支援

    cursor.execute(f'''
                    CREATE TABLE IF NOT EXISTS {TABLE_ATTRACTIONS} (
                        {COL_A_ID} INTEGER PRIMARY KEY AUTOINCREMENT,
                        {COL_A_NAME} TEXT NOT NULL,
                        {COL_A_LOCATION} TEXT NOT NULL,
                        {COL_A_LATITUDE} REAL NOT NULL,
                        {COL_A_LONGTITUDE} REAL NOT NULL
                    );
                   ''')
    conn.commit()

    cursor.execute(f'''
                    CREATE TABLE IF NOT EXISTS {TABLE_ATTRACTIONS_POPULARITY} (
                        {COL_AP_ID} INTEGER PRIMARY KEY,
                        {COL_AP_INDICATOR} INTEGER NOT NULL,
                        {COL_AP_POPULARITY} TEXT NOT NULL,
                        {COL_AP_REF_TIME} TEXT NOT NULL,
                        {COL_AP_REF_SRC} TEXT NOT NULL,
                    FOREIGN KEY ({COL_AP_ID}) REFERENCES {TABLE_ATTRACTIONS}({COL_A_ID}) ON DELETE CASCADE
                    );
                   ''')
    conn.commit()

    cursor.execute(f'''
                    CREATE TABLE IF NOT EXISTS {TABLE_ATTRACTIONS_CONTENT} (
                        {COL_AC_ID} INTEGER PRIMARY KEY,
                        {COL_AC_DESC} TEXT NOT NULL,
                        {COL_AC_UPDATE_TIME} TEXT NOT NULL,
                    FOREIGN KEY ({COL_AC_ID}) REFERENCES {TABLE_ATTRACTIONS}({COL_A_ID}) ON DELETE CASCADE
                    );
                   ''')
    conn.commit()

    cursor.execute(f'''
                    CREATE TABLE IF NOT EXISTS {TABLE_ATTRACTIONS_IMAGES} (
                        {COL_AI_ID} INTEGER PRIMARY KEY AUTOINCREMENT,
                        {COL_AI_AID} INTEGER  NOT NULL,
                        {COL_AI_ORDER} INTEGER NOT NULL,
                        {COL_AI_PATH} TEXT NOT NULL,
                    FOREIGN KEY ({COL_AI_AID}) REFERENCES {TABLE_ATTRACTIONS}({COL_A_ID})
                        ON DELETE CASCADE
                        ON UPDATE CASCADE
                    );
                   ''')
    conn.commit()
    conn.close()


# ==========================================
# 1. Attractions (老街主要資料) CRUD
# ==========================================

def insert_attraction(name, location, latitude, longitude):
    """新增老街景點，回傳新產生的 id"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute(
        f'''INSERT INTO {TABLE_ATTRACTIONS} 
            ({COL_A_NAME}, {COL_A_LOCATION}, {COL_A_LATITUDE}, {COL_A_LONGTITUDE}) 
            VALUES (?, ?, ?, ?)''',
        (name, location, latitude, longitude)
    )
    new_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return new_id

def update_attraction(attraction_id, name, location, latitude, longitude):
    """更新老街景點基本資料"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute(
        f'''UPDATE {TABLE_ATTRACTIONS} 
            SET {COL_A_NAME} = ?, {COL_A_LOCATION} = ?, {COL_A_LATITUDE} = ?, {COL_A_LONGTITUDE} = ? 
            WHERE {COL_A_ID} = ?''',
        (name, location, latitude, longitude, attraction_id)
    )
    conn.commit()
    conn.close()

def delete_attraction(attraction_id):
    """刪除老街景點（因外鍵 CASCADE，相關熱門度、內容與圖片會自動一併刪除）"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("PRAGMA foreign_keys = ON;")
    cursor.execute(
        f'''DELETE FROM {TABLE_ATTRACTIONS} WHERE {COL_A_ID} = ?''',
        (attraction_id,)
    )
    conn.commit()
    conn.close()

def get_attractions_by_keyword(keyword):
    keyword = f"%{keyword}%"

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute(
        f'''SELECT * FROM {TABLE_ATTRACTIONS} WHERE {COL_A_NAME} LIKE ? OR {COL_A_LOCATION} LIKE ?''',
        (keyword, keyword)
    )
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_attractions_by_name(name):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute(
        f'''SELECT * FROM {TABLE_ATTRACTIONS} WHERE {COL_A_NAME} = ?''',
        (name,)
    )
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_attractions_id(name):
    rows = get_attractions_by_name(name)

    if len(rows) > 0:
        return rows[0][0]
    else:
        return None

def get_all_attractions():
    """取得所有老街景點（預設依緯度由北到南排序：DESC）"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute(
        f'''SELECT * FROM {TABLE_ATTRACTIONS} ORDER BY {COL_A_LATITUDE} DESC'''
    )
    rows = cursor.fetchall()
    conn.close()
    return rows


# ==========================================
# 2. Attractions_Popularity (老街人氣資料) CRUD
# ==========================================

def insert_attraction_popularity_by_name(attraction_name, indicator, popularity, ref_time, ref_src):
    attraction_id = get_attractions_id(attraction_name)
    insert_attraction_popularity(attraction_id, indicator, popularity, ref_time, ref_src)

def insert_attraction_popularity(attraction_id, indicator, popularity, ref_time, ref_src):
    """新增老街人氣資料 (attraction_id 作為 PK & FK)"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("PRAGMA foreign_keys = ON;")
    cursor.execute(
        f'''INSERT INTO {TABLE_ATTRACTIONS_POPULARITY} 
            ({COL_AP_ID}, {COL_AP_INDICATOR}, {COL_AP_POPULARITY}, {COL_AP_REF_TIME}, {COL_AP_REF_SRC}) 
            VALUES (?, ?, ?, ?, ?)''',
        (attraction_id, indicator, popularity, ref_time, ref_src)
    )
    conn.commit()
    conn.close()

def update_attraction_popularity_by_name(attraction_name, indicator, popularity, ref_time, ref_src):
    attraction_id = get_attractions_id(attraction_name)
    update_attraction_popularity(attraction_id, indicator, popularity, ref_time, ref_src)

def update_attraction_popularity(attraction_id, indicator, popularity, ref_time, ref_src):
    """更新老街人氣資料"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute(
        f'''UPDATE {TABLE_ATTRACTIONS_POPULARITY} 
            SET {COL_AP_INDICATOR} = ?, {COL_AP_POPULARITY} = ?, {COL_AP_REF_TIME} = ?, {COL_AP_REF_SRC} = ? 
            WHERE {COL_AP_ID} = ?''',
        (indicator, popularity, ref_time, ref_src, attraction_id)
    )
    conn.commit()
    conn.close()

def delete_attraction_popularity_by_name(attraction_name):
    attraction_id = get_attractions_id(attraction_name)
    delete_attraction_popularity(attraction_id)

def delete_attraction_popularity(attraction_id):
    """刪除特定景點的人氣資料"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute(
        f'''DELETE FROM {TABLE_ATTRACTIONS_POPULARITY} WHERE {COL_AP_ID} = ?''',
        (attraction_id,)
    )
    conn.commit()
    conn.close()

def get_all_attraction_popularities():
    """取得所有景點人氣資料"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute(f'''SELECT * FROM {TABLE_ATTRACTIONS_POPULARITY}''')
    rows = cursor.fetchall()
    conn.close()
    return rows


# ==========================================
# 3. Attractions_Content (老街介紹資訊) CRUD
# ==========================================

def insert_attraction_content_by_name(attraction_name, description):
    attraction_id = get_attractions_id(attraction_name)
    insert_attraction_content(attraction_id, description)

def insert_attraction_content(attraction_id, description):
    """新增老街詳細介紹文 (attraction_id 作為 PK & FK)"""
    update_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("PRAGMA foreign_keys = ON;")
    cursor.execute(
        f'''INSERT INTO {TABLE_ATTRACTIONS_CONTENT} 
            ({COL_AC_ID}, {COL_AC_DESC}, {COL_AC_UPDATE_TIME}) 
            VALUES (?, ?, ?)''',
        (attraction_id, description, update_time)
    )
    conn.commit()
    conn.close()

def update_attraction_content_by_name(attraction_name, description):
    attraction_id = get_attractions_id(attraction_name)
    update_attraction_content(attraction_id, description)

def update_attraction_content(attraction_id, description):
    """更新老街詳細介紹文與更新時間"""
    update_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute(
        f'''UPDATE {TABLE_ATTRACTIONS_CONTENT} 
            SET {COL_AC_DESC} = ?, {COL_AC_UPDATE_TIME} = ? 
            WHERE {COL_AC_ID} = ?''',
        (description, update_time, attraction_id)
    )
    conn.commit()
    conn.close()

def delete_attraction_content_by_name(attraction_name):
    attraction_id = get_attractions_id(attraction_name)
    delete_attraction_content(attraction_id)

def delete_attraction_content(attraction_id):
    """刪除特定景點的介紹文"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute(
        f'''DELETE FROM {TABLE_ATTRACTIONS_CONTENT} WHERE {COL_AC_ID} = ?''',
        (attraction_id,)
    )
    conn.commit()
    conn.close()

def get_all_attraction_contents():
    """取得所有景點介紹文資料"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute(f'''SELECT * FROM {TABLE_ATTRACTIONS_CONTENT}''')
    rows = cursor.fetchall()
    conn.close()
    return rows


# ==========================================
# 4. Attractions_Images (圖片集) CRUD
# ==========================================

def insert_attraction_image(attraction_id, display_order, image_path):
    """新增景點圖片，回傳圖片的流水號 id"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("PRAGMA foreign_keys = ON;")
    cursor.execute(
        f'''INSERT INTO {TABLE_ATTRACTIONS_IMAGES} 
            ({COL_AI_AID}, {COL_AI_ORDER}, {COL_AI_PATH}) 
            VALUES (?, ?, ?)''',
        (attraction_id, display_order, image_path)
    )
    new_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return new_id

def update_attraction_image(image_id, display_order, image_path):
    """根據圖片流水號 id 更新顯示順序或路徑"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute(
        f'''UPDATE {TABLE_ATTRACTIONS_IMAGES} 
            SET {COL_AI_ORDER} = ?, {COL_AI_PATH} = ? 
            WHERE {COL_AI_ID} = ?''',
        (display_order, image_path, image_id)
    )
    conn.commit()
    conn.close()

def delete_attraction_image(image_id):
    """根據圖片流水號 id 刪除單張圖片"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute(
        f'''DELETE FROM {TABLE_ATTRACTIONS_IMAGES} WHERE {COL_AI_ID} = ?''',
        (image_id,)
    )
    conn.commit()
    conn.close()

def get_all_attraction_images():
    """取得所有圖片資料（預設依景點 ID 與顯示順序排序）"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute(
        f'''SELECT * FROM {TABLE_ATTRACTIONS_IMAGES} 
            ORDER BY {COL_AI_AID} ASC, {COL_AI_ORDER} ASC'''
    )
    rows = cursor.fetchall()
    conn.close()
    return rows

def initial_datas():
    # Attractions
    if (len(get_all_attractions()) == 0):
        insert_attraction("金山老街（金包里老街）", "新北市金山區", 25.2218, 121.6383)
        insert_attraction("淡水老街（金色水岸）", "新北市淡水區", 25.1713, 121.4412)
        insert_attraction("崁仔頂老街", "基隆市仁愛區", 25.1312, 121.7408)
        insert_attraction("九份老街", "新北市瑞芳區", 25.1098, 121.8434)
        insert_attraction("大稻埕迪化街", "臺北市大同區", 25.0666, 121.51)
        insert_attraction("十分老街", "新北市平溪區", 25.0427, 121.7766)
        insert_attraction("剝皮寮老街", "臺北市萬華區", 25.0369, 121.502)
        insert_attraction("雙溪老街", "新北市雙溪區", 25.0345, 121.8652)
        insert_attraction("平溪老街", "新北市平溪區", 25.0258, 121.7385)
        insert_attraction("菁桐老街", "新北市平溪區", 25.0255, 121.7383)
        insert_attraction("深坑老街", "新北市深坑區", 25.0014, 121.6142)
        insert_attraction("石碇老街", "新北市石碇區", 24.9912, 121.6612)
        insert_attraction("鶯歌老街", "新北市鶯歌區", 24.9529, 121.3533)
        insert_attraction("富岡老街", "桃園市楊梅區", 24.9366, 121.0825)
        insert_attraction("坪林老街", "新北市坪林區", 24.9362, 121.7112)
        insert_attraction("三峽老街", "新北市三峽區", 24.9333, 121.3694)
        insert_attraction("大溪老街", "桃園市大溪區", 24.8851, 121.2878)
        insert_attraction("湖口老街", "新竹縣湖口鄉", 24.877, 121.0551)
        insert_attraction("烏來老街", "新北市烏來區", 24.8643, 121.5511)
        insert_attraction("頭城老街", "宜蘭縣頭城鎮", 24.8569, 121.8227)
        insert_attraction("三坑老街", "桃園市龍潭區", 24.8436, 121.2435)
        insert_attraction("內灣老街", "新竹縣橫山鄉", 24.7049, 121.1821)
        insert_attraction("北埔老街", "新竹縣北埔鄉", 24.6999, 121.0573)
        insert_attraction("利澤簡老街", "宜蘭縣五結鄉", 24.6756, 121.8032)
        insert_attraction("南庄老街", "苗栗縣南庄鄉", 24.5994, 121.0001)
        insert_attraction("汶水老街", "苗栗縣獅潭鄉", 24.4485, 120.8752)
        insert_attraction("洗水坑豆腐街", "苗栗縣泰安鄉", 24.4428, 120.9105)
        insert_attraction("金門模範街", "金門縣金城鎮", 24.4326, 118.3182)
        insert_attraction("梧棲老街", "臺中市梧棲區", 24.2562, 120.5312)
        insert_attraction("南屯老街", "臺中市南屯區", 24.1378, 120.6387)
        insert_attraction("鹿港老街", "彰化縣鹿港鎮", 24.0572, 120.4309)
        insert_attraction("集集老街", "南投縣集集鎮", 23.8291, 120.7818)
        insert_attraction("延平老街（西螺）", "雲林縣西螺鎮", 23.8015, 120.4632)
        insert_attraction("太平老街（斗六）", "雲林縣斗六市", 23.7088, 120.5441)
        insert_attraction("北港老街", "雲林縣北港鎮", 23.5678, 120.3023)
        insert_attraction("馬公中央老街", "澎湖縣馬公市", 23.5645, 119.5643)
        insert_attraction("奮起湖老街", "嘉義縣竹崎鄉", 23.5053, 120.6953)
        insert_attraction("菁寮老街", "臺南市後壁區", 23.3768, 120.3421)
        insert_attraction("鹽水老街", "臺南市鹽水區", 23.3188, 120.2662)
        insert_attraction("關山老街", "臺東縣關山鎮", 23.0456, 121.163)
        insert_attraction("新化老街", "臺南市新化區", 23.0345, 120.3051)
        insert_attraction("安平老街", "臺南市安平區", 23.0011, 120.1624)
        insert_attraction("神農街", "臺南市中西區", 22.9972, 120.1969)
        insert_attraction("美濃老街", "高雄市美濃區", 22.8989, 120.5284)
        insert_attraction("旗山老街", "高雄市旗山區", 22.8879, 120.4842)
        insert_attraction("潮州老街", "屏東縣潮州鎮", 22.5515, 120.5422)
        insert_attraction("恆春老街", "屏東縣恆春鎮", 22.0022, 120.7428)

    # Attractions_Popularity
    if (len(get_all_attraction_popularities()) == 0):
        """ 熱門度評分由 Gemini 產生，標準：
        5 分：超人氣地標與重量級信仰中心，年流量達 400 萬人次以上。  
        4 分：高知名度熱門商圈，年流量 100 萬至 400 萬人次。  
        3 分：中度熱門特色景區，年流量 30 萬至 100 萬人次。  
        2 分：區域型或低密度探訪點，年流量 10 萬至 30 萬人次。  
        1 分：寧靜街區、地方傳統市集或小眾小鎮，年流量 10 萬人次以下。
        """
        insert_attraction_popularity_by_name("金山老街（金包里老街）", 4, "約 100萬 ~ 150萬人次", "2024全年", "新北市政府觀光旅遊局區域電信定位估算，以金山遊客中心及周邊流量加權折算")
        insert_attraction_popularity_by_name("淡水老街（金色水岸）", 5, "4,168,590人次", "2024全年", "交通部觀光署「淡水金色水岸」單一觀光遊憩據點統計數據")
        insert_attraction_popularity_by_name("崁仔頂老街", 1, "每日清晨約數千人", "2025-2026年", "無官方觀光據點統計；以深夜至清晨之傳統漁市交易與批發人潮為主")
        insert_attraction_popularity_by_name("九份老街", 5, "4,051,406人次", "2024全年", "交通部觀光署「瑞芳風景特定區」核心流量統計數據")
        insert_attraction_popularity_by_name("大稻埕迪化街", 5, "9,765,756人次", "2026年1-5月", "臺北市觀光傳播局「大稻埕迪化街商圈」單一據點統計數據，含年貨大街人潮")
        insert_attraction_popularity_by_name("十分老街", 4, "2,631,686人次", "2024全年", "交通部觀光署「十分遊客中心」據點統計數據")
        insert_attraction_popularity_by_name("剝皮寮老街", 3, "約 50萬人次", "2024全年", "臺北市文化局歷史街區參觀實名制及現場流量抽樣估算")
        insert_attraction_popularity_by_name("雙溪老街", 1, "約 5萬 ~ 10萬人次", "2024全年", "地方文化工作所與公所提供之低密度觀光流量與低度開發街區估算值")
        insert_attraction_popularity_by_name("平溪老街", 3, "約 80萬 ~ 100萬人次", "2024全年", "新北市觀光旅遊局針對平溪老街區與平溪天燈節活動期間之綜合估計")
        insert_attraction_popularity_by_name("菁桐老街", 2, "約 20萬 ~ 30萬人次", "2024全年", "平溪鐵路支線終點站進出站人數與周邊街廓綜合估算")
        insert_attraction_popularity_by_name("深坑老街", 4, "約 150萬 ~ 200萬人次", "2024全年", "新北市觀光旅遊局依據特定美食商圈消費回饋與電信人流估計")
        insert_attraction_popularity_by_name("石碇老街", 2, "約 20萬 ~ 30萬人次", "2024全年", "依據雙溪與石碇山區旅遊動線車流量及特定吊腳樓景點抽樣折算")
        insert_attraction_popularity_by_name("鶯歌老街", 4, "1,263,376人次", "2025年1-11月", "交通部觀光署「鶯歌老街」獨立遊憩據點人流量數據")
        insert_attraction_popularity_by_name("富岡老街", 1, "約 5萬 ~ 10萬人次", "2024全年", "富岡火車站進出站人數與客家歷史老街周邊商圈綜合估算")
        insert_attraction_popularity_by_name("坪林老街", 2, "約 15萬 ~ 20萬人次", "2024全年", "坪林茶業博物館與老街商圈整合之遊客流量估計值")
        insert_attraction_popularity_by_name("三峽老街", 4, "1,121,059人次", "2025年1-11月", "交通部觀光署「三峽老街」獨立遊憩據點人流量數據")
        insert_attraction_popularity_by_name("大溪老街", 5, "5,230,012人次", "2024全年", "交通部觀光署「大溪老城區」主要遊憩據點統計數據")
        insert_attraction_popularity_by_name("湖口老街", 3, "約 30萬 ~ 50萬人次", "2024全年", "新竹縣政府公所依據老街後山步道與特定節慶之綜合車流估算")
        insert_attraction_popularity_by_name("烏來老街", 4, "2,257,771人次", "2024全年", "交通部觀光署「烏來風景特定區」遊客量統計數據")
        insert_attraction_popularity_by_name("頭城老街", 2, "約 15萬 ~ 25萬人次", "2024全年", "宜蘭縣政府文化局登記參觀導覽人次與開蘭第一街街廓抽樣")
        insert_attraction_popularity_by_name("三坑老街", 2, "約 20萬 ~ 30萬人次", "2024全年", "桃園市政府依據自行車道串連動線與石門水庫順遊人潮估計")
        insert_attraction_popularity_by_name("內灣老街", 4, "1,449,986人次", "2025年1-11月", "交通部觀光署「內灣老街」主要遊憩據點統計數據")
        insert_attraction_popularity_by_name("北埔老街", 3, "864,477人次", "2025年1-11月", "交通部觀光署「北埔老街」主要遊憩據點統計數據")
        insert_attraction_popularity_by_name("利澤簡老街", 1, "約 5萬 ~ 8萬人次", "2024全年", "地方文化資產保存處與傳統走尪民俗活動登記人流量")
        insert_attraction_popularity_by_name("南庄老街", 4, "2,100,865人次", "2024全年", "交通部觀光署「獅頭山風景區(苗栗地區)」核心遊憩據點統計")
        insert_attraction_popularity_by_name("汶水老街", 2, "約 15萬 ~ 20萬人次", "2024全年", "苗栗縣政府觀光局依據大湖草莓季聯外道路車流與順遊率估算")
        insert_attraction_popularity_by_name("洗水坑豆腐街", 3, "約 30萬 ~ 45萬人次", "2024全年", "泰安溫泉區進出車流量與清安豆腐街周邊商圈綜合折算")
        insert_attraction_popularity_by_name("金門模範街", 3, "約 80萬 ~ 100萬人次", "2024全年", "金門縣政府整體入境觀光人數折算（約 95% 旅客皆造訪模範街）")
        insert_attraction_popularity_by_name("梧棲老街", 1, "約 5萬 ~ 10萬人次", "2024全年", "台中市政府海線觀光廊道車流與傳統鹹蛋糕商舖消費人潮折算")
        insert_attraction_popularity_by_name("南屯老街", 2, "243,843人次", "2025年1-11月", "交通部觀光署「萬和宮（含南屯老街）」遊憩據點統計數據")
        insert_attraction_popularity_by_name("鹿港老街", 5, "22,324,939人次", "2025年1-11月", "交通部觀光署「鹿港老街及周邊地區」歷史街區主要據點統計")
        insert_attraction_popularity_by_name("集集老街", 4, "約 100萬 ~ 120萬人次", "2024全年", "南投縣政府依據集集火車站乘客人數與綠色隧道自行車租借量估算")
        insert_attraction_popularity_by_name("延平老街（西螺）", 3, "約 50萬 ~ 80萬人次", "2024全年", "雲林縣政府依據西螺東市場文創園區與特定大橋車流交叉估計")
        insert_attraction_popularity_by_name("太平老街（斗六）", 3, "約 30萬 ~ 40萬人次", "2024全年", "斗六市公所針對市區巴洛克老街商圈特定消費行為所做之估算")
        insert_attraction_popularity_by_name("北港老街", 5, "9,430,000人次", "2024年1-11月", "雲林縣政府「北港朝天宮」據點統計（老街與朝天宮高度重合）")
        insert_attraction_popularity_by_name("馬公中央老街", 3, "約 80萬 ~ 100萬人次", "2024全年", "澎湖縣政府整體赴澎遊客入境人數與四眼井景點抽樣交叉折算")
        insert_attraction_popularity_by_name("奮起湖老街", 4, "約 80萬 ~ 120萬人次", "2024全年", "阿里山國家風景區管理處依據森林鐵路車票與聯外停車場估算")
        insert_attraction_popularity_by_name("菁寮老街", 3, "約 30萬 ~ 50萬人次", "2024全年", "臺南市政府「無米樂社區」歷史街區電信人流與特定節慶推估")
        insert_attraction_popularity_by_name("鹽水老街", 4, "1,030,633人次", "2025年1-11月", "交通部觀光署「鹽水老街」遊憩據點統計（含蜂炮及月津港燈節）")
        insert_attraction_popularity_by_name("關山老街", 2, "約 10萬 ~ 20萬人次", "2024全年", "臺東縣政府依據關山鎮自行車環鎮車流與特定日治古蹟參觀數")
        insert_attraction_popularity_by_name("新化老街", 4, "1,741,011人次", "2025年1-11月", "交通部觀光署「新化老街」主要遊憩據點人流數據")
        insert_attraction_popularity_by_name("安平老街", 5, "12,850,355人次", "2024全年", "交通部觀光署「安平小鎮」核心街廓與特定景區綜合流量")
        insert_attraction_popularity_by_name("神農街", 4, "約 120萬 ~ 180萬人次", "2024全年", "臺南市政府針對海安商圈與五條港文化園區之電信綜合定位分析")
        insert_attraction_popularity_by_name("美濃老街", 3, "約 50萬 ~ 80萬人次", "2024全年", "高雄市政府依據美濃客家文物館與永安路老街遊客抽樣計數")
        insert_attraction_popularity_by_name("旗山老街", 5, "6,744,149人次", "2025年1-11月", "交通部觀光署「旗山老街」歷史街廓主要遊憩據點數據")
        insert_attraction_popularity_by_name("潮州老街", 3, "約 60萬 ~ 90萬人次", "2024全年", "屏東縣政府依據潮州日式歷史建築文化園區與消費人潮估計")
        insert_attraction_popularity_by_name("恆春老街", 4, "約 150萬 ~ 200萬人次", "2024全年", "屏東縣政府依據進入恆春半島特定觀光流量折算之老街造訪率")

    # Attractions_Content
    # 經查詢後由 Gemini 產生再存入資料庫，不在初始化階段建立基本資料
    # 預設資料1：九份老街
    # 預設資料2：大稻埕迪化街
    # 預設資料3：鹿港老街
    # 預設資料4：安平老街

    # Attractions_Images
    # 人工查詢圖片再補充，不在初始化階段建立基本資料

if __name__ == "__main__":
    initial_database()
    print("資料庫與表格初始化完成！")

    if (len(get_all_attractions()) == 0):
        print("資料庫為空，建立基本資料中")
        initial_datas()
        print("新增基本資料完成！")