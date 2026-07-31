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
COL_AC_INTRO        = "introduction"        # TEXT          簡介
COL_AC_DESC         = "description"         # TEXT          詳細介紹文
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
                        {COL_AC_INTRO} TEXT NOT NULL,
                        {COL_AC_DESC} TEXT,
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


def ensure_database():
    """Create the schema and migrate coordinates to nullable fields."""
    initial_database()
    conn = sqlite3.connect(DB_NAME)
    try:
        columns = {row[1]: row for row in conn.execute(f"PRAGMA table_info({TABLE_ATTRACTIONS})")}
        if columns and (columns[COL_A_LATITUDE][3] or columns[COL_A_LONGTITUDE][3]):
            conn.execute("PRAGMA foreign_keys = OFF")
            conn.execute("BEGIN")
            conn.execute(f"""CREATE TABLE {TABLE_ATTRACTIONS}_new (
                {COL_A_ID} INTEGER PRIMARY KEY AUTOINCREMENT,
                {COL_A_NAME} TEXT NOT NULL,
                {COL_A_LOCATION} TEXT NOT NULL,
                {COL_A_LATITUDE} REAL,
                {COL_A_LONGTITUDE} REAL
            )""")
            conn.execute(f"INSERT INTO {TABLE_ATTRACTIONS}_new SELECT * FROM {TABLE_ATTRACTIONS}")
            conn.execute(f"DROP TABLE {TABLE_ATTRACTIONS}")
            conn.execute(f"ALTER TABLE {TABLE_ATTRACTIONS}_new RENAME TO {TABLE_ATTRACTIONS}")
            conn.commit()
            conn.execute("PRAGMA foreign_keys = ON")
    finally:
        conn.close()


def _admin_record_query(conn, attraction_id):
    conn.row_factory = sqlite3.Row
    attraction = conn.execute(
        f"SELECT * FROM {TABLE_ATTRACTIONS} WHERE {COL_A_ID} = ?", (attraction_id,)
    ).fetchone()
    if attraction is None:
        return None
    content = conn.execute(
        f"SELECT * FROM {TABLE_ATTRACTIONS_CONTENT} WHERE {COL_AC_ID} = ?", (attraction_id,)
    ).fetchone()
    popularity = conn.execute(
        f"SELECT * FROM {TABLE_ATTRACTIONS_POPULARITY} WHERE {COL_AP_ID} = ?", (attraction_id,)
    ).fetchone()
    images = conn.execute(
        f"SELECT * FROM {TABLE_ATTRACTIONS_IMAGES} WHERE {COL_AI_AID} = ? ORDER BY {COL_AI_ORDER}, {COL_AI_ID}",
        (attraction_id,),
    ).fetchall()
    return {"attraction": dict(attraction), "content": dict(content) if content else None,
            "popularity": dict(popularity) if popularity else None,
            "images": [dict(image) for image in images]}


def get_admin_record(attraction_id):
    conn = sqlite3.connect(DB_NAME)
    try:
        return _admin_record_query(conn, attraction_id)
    finally:
        conn.close()


def get_admin_records():
    conn = sqlite3.connect(DB_NAME)
    try:
        return [_admin_record_query(conn, row[0]) for row in get_all_attractions()]
    finally:
        conn.close()


def _save_admin_details(conn, attraction_id, data):
    introduction = data["introduction"]
    description = data.get("description")
    content_exists = conn.execute(
        f"SELECT 1 FROM {TABLE_ATTRACTIONS_CONTENT} WHERE {COL_AC_ID} = ?", (attraction_id,)
    ).fetchone()
    if content_exists:
        conn.execute(
            f"UPDATE {TABLE_ATTRACTIONS_CONTENT} SET {COL_AC_INTRO} = ?, {COL_AC_DESC} = ?, {COL_AC_UPDATE_TIME} = datetime('now','localtime') WHERE {COL_AC_ID} = ?",
            (introduction, description, attraction_id),
        )
    else:
        conn.execute(
            f"INSERT INTO {TABLE_ATTRACTIONS_CONTENT} ({COL_AC_ID}, {COL_AC_INTRO}, {COL_AC_DESC}, {COL_AC_UPDATE_TIME}) VALUES (?, ?, ?, datetime('now','localtime'))",
            (attraction_id, introduction, description),
        )

    popularity_fields = ("indicator", "popularity", "reference_time", "reference_source")
    if all(data.get(field) is not None for field in popularity_fields):
        popularity_exists = conn.execute(
            f"SELECT 1 FROM {TABLE_ATTRACTIONS_POPULARITY} WHERE {COL_AP_ID} = ?", (attraction_id,)
        ).fetchone()
        values = tuple(data[field] for field in popularity_fields) + (attraction_id,)
        if popularity_exists:
            conn.execute(
                f"UPDATE {TABLE_ATTRACTIONS_POPULARITY} SET {COL_AP_INDICATOR} = ?, {COL_AP_POPULARITY} = ?, {COL_AP_REF_TIME} = ?, {COL_AP_REF_SRC} = ? WHERE {COL_AP_ID} = ?",
                values,
            )
        else:
            conn.execute(
                f"INSERT INTO {TABLE_ATTRACTIONS_POPULARITY} ({COL_AP_ID}, {COL_AP_INDICATOR}, {COL_AP_POPULARITY}, {COL_AP_REF_TIME}, {COL_AP_REF_SRC}) VALUES (?, ?, ?, ?, ?)",
                (attraction_id, *values[:-1]),
            )


def create_admin_record(data):
    conn = sqlite3.connect(DB_NAME)
    try:
        conn.execute("PRAGMA foreign_keys = ON")
        cursor = conn.execute(
            f"INSERT INTO {TABLE_ATTRACTIONS} ({COL_A_NAME}, {COL_A_LOCATION}, {COL_A_LATITUDE}, {COL_A_LONGTITUDE}) VALUES (?, ?, ?, ?)",
            (data["name"], data["location"], data.get("latitude"), data.get("longitude")),
        )
        attraction_id = cursor.lastrowid
        _save_admin_details(conn, attraction_id, data)
        conn.commit()
        return attraction_id
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def update_admin_record(attraction_id, data):
    conn = sqlite3.connect(DB_NAME)
    try:
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute(
            f"UPDATE {TABLE_ATTRACTIONS} SET {COL_A_NAME} = ?, {COL_A_LOCATION} = ?, {COL_A_LATITUDE} = ?, {COL_A_LONGTITUDE} = ? WHERE {COL_A_ID} = ?",
            (data["name"], data["location"], data.get("latitude"), data.get("longitude"), attraction_id),
        )
        _save_admin_details(conn, attraction_id, data)
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def delete_admin_record(attraction_id):
    conn = sqlite3.connect(DB_NAME)
    try:
        conn.execute("PRAGMA foreign_keys = ON")
        cursor = conn.execute(f"DELETE FROM {TABLE_ATTRACTIONS} WHERE {COL_A_ID} = ?", (attraction_id,))
        conn.commit()
        return cursor.rowcount > 0
    finally:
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

def insert_attraction_content_by_name(attraction_name, introduction, description=''):
    attraction_id = get_attractions_id(attraction_name)
    insert_attraction_content(attraction_id, introduction, description)

def insert_attraction_content(attraction_id, introduction, description):
    """新增老街詳細介紹文 (attraction_id 作為 PK & FK)"""
    update_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("PRAGMA foreign_keys = ON;")
    cursor.execute(
        f'''INSERT INTO {TABLE_ATTRACTIONS_CONTENT} 
            ({COL_AC_ID}, {COL_AC_INTRO}, {COL_AC_DESC}, {COL_AC_UPDATE_TIME}) 
            VALUES (?, ?, ?, ?)''',
        (attraction_id, introduction, description, update_time)
    )
    conn.commit()
    conn.close()

def update_attraction_content_by_name(attraction_name, description):
    attraction_id = get_attractions_id(attraction_name)
    update_attraction_content(attraction_id, description)

def update_attraction_content(attraction_id, introduction, description):
    """更新老街詳細介紹文與更新時間"""
    update_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute(
        f'''UPDATE {TABLE_ATTRACTIONS_CONTENT} 
            SET {COL_AC_INTRO} = ?, {COL_AC_DESC} = ?, {COL_AC_UPDATE_TIME} = ? 
            WHERE {COL_AC_ID} = ?''',
        (introduction, description, update_time, attraction_id)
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
    if (len(get_all_attraction_contents()) == 0):
        # 預設資料1：大稻埕迪化街
        insert_attraction_content_by_name("大稻埕迪化街", "台北保存最完整的歷史街區，融合閩南、仿巴洛克與洋樓建築風格。這裡曾是茶葉與南北貨樞紐，如今結合文創小店與中藥香氣，展現新舊交融的美感。",
                                          '''## 漫步大稻埕：迪化街的時光交錯與歲月拾光

漫步在台北的迪化街，彷彿踏入了一條連結過去與未來的時光隧道。作為大稻埕最具代表性的歷史街區，迪化街不僅見證了台北自十九世紀以來的商貿繁榮，更是全台灣最具保存價值與人文特色的老街之一。這裡沒有高樓大廈的冰冷屏障，只有歲月沉澱出的紅磚溫潤，以及繁華落盡後依然活絡的人情采風。

---

### 🏛️ 經典建築與歷史底蘊

迪化街的建築風貌豐富多樣，走在紅磚鋪設的街區中，抬頭便能欣賞到橫跨不同時代的四種建築風格：

* **閩南式店屋**：斜屋頂與紅瓦磚牆，呈現樸實寧靜的早期聚落型態，帶領人們窺見大稻埕最初的模樣。
* **洋樓式樣**：融合西式拱門與古典裝飾，展現清末開港通商後，東西文化在此激盪出的異國風情。
* **仿巴洛克風格**：繁複華麗的花草雕飾與洗石子立面，象徵著日治時期日漸興旺的商業實力與家族榮光。
* **現代主義**：簡潔俐落的幾何線條與實用導向，紀錄了戰後簡約實用的建築思潮演變。

除了令人目不暇給的建築外，老街上的**台北霞海城隍廟**更是香火鼎盛。這座香火綿延百年的古剎，除了守護在地居民，廟裡供奉的月下老人更是名聞遐邇，每天都吸引無數國內外遊客前來虔誠膜拜、求取良緣與平安，為這條以商業起家的老街增添了濃厚的信仰文化與溫暖的人情味。

---

### 🍵 傳統商貿與文青新思潮

昔日以南北貨、中藥材及布匹交易聞名遐邇的迪化街，如今在保留傳統產業基底的同時，也成功注入了豐富的現代文創活力，展現出「老街新生」的獨特魅力：

* **傳統老字號與歲月香氣**：穿梭在街巷間，陣陣鋪鼻而來的乾貨香氣與中藥鋪古樸的木質櫃檯，依然保留著最道地、最真實的大稻埕日常生活氣息。
* **永樂市場的布藝傳承**：作為台灣最大的布料批發零售中心，永樂市場聚集了無數布藝職人與手作愛好者，是尋找各式布料與訂製服飾的寶庫。
* **文青選品與藝文空間**：許多獨立咖啡館、工藝手作店與特色展演空間，紛紛選擇隱身於擁有「天井」與「長條型進深」的古厝之中。讓人在細品咖啡香與茶韻的同時，能近距離感受閩南與日式古厝的空間韻味與光影變化。

---

### 💡 旅遊建議資訊與推薦路線

為了讓您的迪化街之行更加順暢且深度，以下提供實用的旅遊規劃參考：

* **所在縣市**：台北市大同區
* **交通方式**：可搭乘台北捷運至「北門站」（3號出口）或「大橋頭站」，步行約 8～10 分鐘即可抵達。
* **推薦漫遊路線**：
1. **午前巡禮**：從捷運北門站出發，沿迪化街一段向北漫步，欣賞沿途歷史建築。
2. **午後體驗**：參拜霞海城隍廟祈福，隨後深入永樂市場探索布藝，或找間天井咖啡館享受下午茶時光。
3. **傍晚夕陽**：一路漫步至「大稻埕碼頭」，在河岸貨櫃市集享用美食，欣賞淡水河畔絕美的夕陽落日與夜晚霓虹燈火。


* **適合族群**：攝影愛好者、歷史文化探索者、文青慢活漫遊者以及喜愛古早味的美食饕客。

迪化街不單單是一條販售乾貨的老街，它是一本活生生的台北發展史。無論你是想尋找一道古早味美食、求得一段好姻緣，還是只想在午後獨自來一趟時光漫遊，迪化街都能以它獨有的包容力與溫暖，帶給你一次難忘的旅程。''')

        # 預設資料2：九份老街
        insert_attraction_content_by_name("九份老街", "穿梭於蜿蜒山城陡峭的石階與紅燈籠巷弄間，俯瞰深澳灣壯麗海景。九份保有豐富的採金歷史韻味，香濃芋圓與草仔粿更是不可錯過的經典美味。",
                                          '''# 霧隱金山：九份老街的歲月繁華與燈火拾光

座落於新北市瑞芳區山腰上的九份，是一座被太平洋海風與漫天雲霧溫柔包圍的璀璨山城。從清領時期的小漁村、日治時期的「黃金山城」，到如今名揚國際的旅遊勝地，九份以其獨特的階梯巷弄、濃厚的歷史底蘊與迷人的晝夜風華，持續向世人訴說著一段段跨越世紀的採金傳奇。這裡沒有繁華都市的嘈雜喧囂，只有歲月沉澱出的紅磚青石，以及山海交會處獨有的浪漫情懷。

---

## 🏮 山城地貌與階梯歲月

九份老街最吸引人之處，莫過於其依山而建、層次分明的獨特空間結構。窄巷與石階交織成如迷宮般的街道網絡，穿梭其中，隨處可見歷史留下的刻痕：

* **豎崎路**：九份最具代表性的豎向石階路，也是整座山城的骨幹。兩側高掛著象徵吉祥歡慶的緋紅燈籠，階梯陡峭而延綿。每當傍晚夕陽西下、燈火初上，緋紅的光影映照在濕潤的石階與古樸木造建築上，漫步其間宛如置身於夢幻的時光隧道。
* **阿妹茶樓**：位於豎崎路上的地標性建築，古色古香的外觀與木造雕欄，加上掛滿整面的紅燈籠，無論是白天抑或夜晚，都是全球攝影愛好者與觀光客爭相朝聖的視覺焦點。
* **昇平戲院**：建於日治時期，曾是北台灣第一座戲院，更是昔日礦業鼎盛時期山城居民的娛樂中心。館內至今仍保存著復古售票口、木造座椅、老式放映機與懷舊電影海報，靜靜記錄著當年「夜夜笙歌、不夜城」的繁華榮景。

---

## 🍵 舌尖上的懷舊滋味與茶藝體驗

漫步於熱鬧的基山街與豎崎路，空氣中瀰漫著古早味小吃的誘人香氣，每一道美食都承載著在地人的生活記憶：

1. **手工傳統芋圓**：嚴選優質地瓜與芋頭手工揉製而成，口感香 Q 飽滿。坐在臨海的店家窗前，無論是夏季的一碗黑糖芋圓冰，還是冬季的一碗熱騰騰薑汁芋圓，都能讓你一邊享受甜品，一邊遠眺基隆嶼與海天一色的景致。
2. **古早味草仔粿與芋粿巧**：外皮軟嫩帶勁，包覆著香濃菜脯米、紅豆或綠豆餡，鹹甜交織的復古滋味讓人回味無窮，是造訪九份不可錯過的伴手禮。
3. **山城茶藝館漫遊**：九份設有許多極具質感的茶藝館，選一家視野開闊的茶樓坐下，品勻一壺在地好茶、嘗幾盤精緻茶點，靜靜觀察海面上的光影變化，體驗極致的慢活氛圍。

---

## 🌌 晝夜交替的千姿百態

九份的魅力，在於它隨著時間與天氣轉變的千姿百態。清晨時分，山城常被一層薄薄的晨霧籠罩，宛如仙境般寧靜祥和；正午時分，陽光灑落海面，遠方的港灣與陰陽海清澈可見；而最令人陶醉的，莫過於黃昏至夜晚的華麗轉身。

當夕陽餘暉染紅淡水河口與太平洋海面，隨著夜幕低垂，街巷間的紅燈籠逐一點亮，整座山城彷彿化身為一顆閃耀在夜空下的黃金明珠。遠處海面上點點漁火與山城燈火相互輝映，勾勒出一幅動人心魄的夜景畫卷。

---

## 💡 旅遊規劃與實用資訊

為了讓您的九份山城之行更加順暢深度，以下提供實用的旅遊資訊參考：

* **所在縣市**：新北市瑞芳區
* **交通方式**：
* **大眾運輸**：可於台北捷運「忠孝復興站」搭乘 1062 客運直達九份；或搭乘台鐵至「瑞芳火車站」，轉乘 788、827 或 965 號公車上山。
* **自行開車**：沿國道 1 號接萬瑞快速道路（62線），下瑞芳交流道後接台 2 丁線與北 34 鄉道即可抵達（假日山區實施交通管制，建議多利用公共運輸）。


* **推薦漫遊路線**：
* **午後巡禮**：抵達九份老街，從基山街出發品嚐古早味美食，參觀昇平戲院，感受懷舊歷史。
* **傍晚品茗**：前往豎崎路挑選一家景觀茶館，品茶觀賞黃昏日落與山海美景。
* **夜間拾光**：待燈籠點亮後，沿豎崎路石階漫步拍照，體驗燈火輝煌的神祕山城氛圍。


* **適合族群**：歷史文化探索者、攝影愛好者、美食饕客以及喜愛山海景緻的慢活旅人。

無論是尋訪昔日金礦產業的歷史軌跡、細細品嚐古早味懷舊美食，還是單純想找個角落遠眺山海風光，九份老街總能以它最溫暖的燈火與獨特的溫情，等待著每一位前來拾光的旅人。''')

        # 預設資料3：鹿港老街
        insert_attraction_content_by_name("鹿港老街", "閩南古厝與紅磚曲巷完整留存，沿途貫穿天后宮與龍山寺等國定古蹟。穿梭於九曲巷、半邊井與摸乳巷之間，古鎮兩百年的歲月沉澱與人文采風歷歷在目。",
                                          '''# 意樓春深與古巷拾光：鹿港老街的千年風華

座落於彰化平原西北側的鹿港，曾是台灣清領時期繁華一時的商貿重鎮。「一府二鹿三艋舺」的盛名，輝煌地記錄了鹿港作為港口采風與商業樞紐的黃金歲月。如今，雖然昔日港口的泥沙淤積讓繁華的海運盛況歸於平靜，但隨處可見的紅磚古厝、傳統廟宇、曲折巷弄與傳統手工藝，依然靜靜地訴說著這座歷史古鎮兩百年來的歲月沉澱與人文采風。

---

## 🏛️ 經典建築與歷史古蹟

鹿港老街（主要指瑤林街與埔頭街一帶）完整保存了清代閩南傳統街屋的空間格局。狹長的店屋構造、精美的木雕門窗以及老舊的紅磚路，交織出極具韻味的古鎮風貌：

* **鹿港天后宮**：創建於明末清初，是台灣唯一奉祀開基湄洲媽祖祖廟神像的國定古蹟。廟宇建築宏偉典雅，木雕、石雕與彩繪皆出自名家之手，不僅是信仰中心，更是台灣民間藝術的瑰寶殿堂。
* **鹿港龍山寺**：被譽為「台灣傳統建築藝術的殿堂」，名列國定古蹟。其格局宏大、氣勢磅礡，特別是藻井與戲台的建築工藝巧奪天工，呈現出極高雅寧靜的宗教美學氛圍。
* **九曲巷與十宜樓**：為了抵禦強烈的「九降風」與防止盜匪入侵，鹿港古巷多設計得彎曲迷離。位於金盛巷內的十宜樓與九曲巷，記錄了昔日文人墨客吟詩作對、琴棋書畫的雅聚歲月。
* **半邊井與摸乳巷**：瑤林街上的「半邊井」展現了昔日大戶人家將井水分享給路人與鄰居的敦親睦鄰美德；而著名的「摸乳巷」則因狹窄僅容一人通過而聞名，成為許多遊客爭相造訪打卡的趣味景點。

---

## 🍵 傳統糕餅與舌尖風味

除了豐富的建築與歷史遺蹟，鹿港的美食文化同樣令人著迷，古早味的庶民小吃與精緻的茶點傳承了數代人的手藝：

1. **傳統漢式糕餅**：鹿港的綠豆糕、鳳眼糕與牛舌餅遠近馳名。口感細緻、入口即化的鳳眼糕，是昔日文人茶席上的精緻茶點；而剛出爐、外酥內軟的牛舌餅則是造訪鹿港最佳的伴手禮。
2. **海味古早味小吃**：臨海的鹿港擁有豐富的海鮮小吃，如酥脆鮮美的蚵仔煎、蝦猴酥、麵線糊以及一口咬下滿是鮮味的麵茶，無一不展現出濃厚的在地風土情貌。
3. **傳統工藝與文創采風**：行走於老街之間，許多傳統燈籠店、木雕工作室與文創空間錯落其中，將傳統工藝賦予現代審美，讓人深刻感受文化傳承的薪火相傳。

---

## 🌅 漫步時光的光影轉折

鹿港的魅力在於其隨時間推移所展現的動靜之美。晨曦初露時，穿梭在清晨安靜的紅磚巷弄中，能聆聽到古鎮最純粹的呼吸聲；正午時分，天后宮周邊人聲鼎沸、香煙繚繞，滿是熱鬧非凡的人情味；而當夕陽斜照，紅磚牆面鍍上一層溫暖的金光，曲折的巷弄間倒映著拉長的陰影，漫步其間宛如徜徉於一幅流動的歷史畫卷。

---

## 💡 旅遊規劃與實用資訊

為了讓您的鹿港慢活之旅更加豐富深度，以下整理相關實用資訊供規劃參考：

* **所在縣市**：彰化縣鹿港鎮
* **交通方式**：
* **大眾運輸**：可搭乘台鐵至「彰化火車站」或搭乘台灣高鐵至「彰化站/台中站」，轉乘台灣好行鹿港祈福線、彰化客運或台中客運直達鹿港老街。
* **自行開車**：沿國道 1 號下彰化交流道，接彰鹿路（縣道 142 線）直行即可抵達鹿港鎮區（建議將車輛停放於周邊公共停車場後徒步漫遊）。


* **推薦漫遊路線**：
* **古蹟與祈福**：從鹿港天后宮出發，沿著瑤林街與埔頭街漫步老街，尋訪半邊井與意樓。
* **人文與匠藝**：午後前往九曲巷、十宜樓與摸乳巷，體驗古巷建築智慧，最後至鹿港龍山寺感受寧靜優雅的建築藝術。
* **美食體驗**：沿途品嚐麵線糊、芋丸與蚵仔煎，並帶上一盒古早味鳳眼糕與牛舌餅作為伴手禮。


* **適合族群**：文史愛好者、攝影玩家、美食饕客、親子家庭與喜愛傳統工藝文化的慢遊旅人。

從巍峨古樸的廟宇建築，到充滿故事的曲折巷弄；從百年傳承的古早糕餅，到濃厚的人情風貌，鹿港老街以其沉穩而溫潤的歷史底蘊，隨時歡迎每一位尋訪歲月軌跡的旅人前來感受台灣老街的獨特魅力。''')

        # 預設資料4：安平老街
        insert_attraction_content_by_name("安平老街", "號稱「台灣第一街」，鄰近熱蘭遮城，保存清代古厝格局與獨特的劍獅辟邪文化。隨處可見蝦餅、牛肉湯與蜜餞等經典府城美食，古蹟與海風交織極具魅力。",
                                          '''## 歷史與海風的交織：安平老街的府城采風與歲月拾光

位於台南安平的安平老街（又稱延平街），被譽為「台灣第一街」。十七世紀初，荷蘭人在此建立熱蘭遮城，隨後漢人聚落逐漸形成，開啟了台灣近現代商業與港口貿易的璀璨序幕。漫步在安平老街的紅磚道上，斑駁的牆面與曲折的巷弄間，依然流淌著跨越近四百年的歷史韻味與濃郁的府城人情采風。

### 🏛️ 經典建築與劍獅民俗文化

安平老街及其周邊巷弄保存了極為豐富的歷史遺跡與獨特的民俗信仰，展現出台灣早期港口聚落的空間特色：

* 荷蘭與清代街區格局 ：老街兩側的古厝多保留著傳統閩南式店屋型態，狹長的進深與紅磚牆面，紀錄了昔日商人前店後鋪、緊鄰港口的繁榮景況。
* 劍獅辟邪文化 ：穿梭於延平街周邊的效忠街、中興街等古巷中，抬頭便能看見古厝門檐或牆上鑲嵌著姿態各異的「劍獅」。作為安平獨一無二的辟邪物與家徽象徵，每座劍獅額頭上的文字、口中咬劍的方向皆有不同意涵，為老街巡禮增添了如尋寶般的探索樂趣。
* 安平古堡與歷史古蹟 ：緊鄰老街的安平古堡（熱蘭遮城遺址），與不遠處的德記洋行、安平樹屋相互輝映，靜靜訴說著大航海時代至今的滄海桑田。

### 🍤 舌尖上的府城：傳統美食與道地小吃

來到安平老街，絕不能錯過這裡傳承數十載甚至上百年的道地府城美食。漫步於街巷間，陣陣美食香氣總令人垂涎三尺：

* 安平蝦捲與蝦餅 ：選用新鮮火燒蝦與在地食材現點現炸，金黃酥翠的蝦捲口感紮實鮮美；而酥脆爽口的鮮蝦餅更是每位蒞臨安平的旅客必買的經典伴手禮。
* 傳統豆花與蜜餞 ：古法製作的安平豆花口感細緻綿密，搭配黑糖水或濃郁豆漿，甜而不膩；老街上的百年蜜餞行，則以甘草、陳皮醃製的古早味蜜餞征服了無數饕客的味蕾。
* 牛肉湯與海鮮小吃 ：結合台南溫體牛肉湯與安平港新鮮直送的海鮮料理，讓人在遊覽古蹟之餘，也能透過舌尖深度體驗台南美食之都的魅力。

### 💡 旅遊建議資訊與推薦路線

為了讓您的安平老街之行更加順暢且深度，以下提供實用的旅遊規劃參考：

* 所在縣市 ：台南市安平區
* 交通方式 ：可搭乘台灣高鐵至台南站，轉乘高鐵快捷公車或台南市區公車（如 2 路、14 路、88 路府城客運）至「安平古堡站」或「安平國小站」下車即可抵達。
* 推薦漫遊路線 ：
1. 午前巡禮 ：造訪安平古堡與德記洋行，感受大航海時代的歷史采風。
2. 午後探索 ：進入延平街與周邊巷弄（中興街、效忠街），進行「尋找安平劍獅」穿巷漫遊，隨後享用安平豆花與蝦捲。
3. 傍晚夕陽 ：一路漫步至安平運河畔或觀夕平台，欣賞夕陽西下染紅海面的絕美落日景致。


* 適合族群 ：歷史文化愛好者、攝影玩家、親子同遊以及喜愛古早味小吃的采風饕客。

安平老街不僅僅是一處熱鬧的觀光商圈，更是台灣歷史起點的縮影。無論是尋覓一座歲月沉澱的劍獅、品嚐一口懷舊的美食，還是單純在午後夕陽下漫步古巷，安平老街都能以它獨有的溫潤與包容，帶給每一位旅人一趟深刻且難忘的時光之旅。''')

        #其他景點的預設資料，僅有卡片用的介紹短文，沒有介紹用的正文
        insert_attraction_content_by_name("金山老街（金包里老街）", "位於新北金山，又稱包里老街。保留清代傳統街屋樣貌，以廟口鴨肉與地瓜特產聞名，是北海岸兼具歷史人文與美食小吃的人氣旅遊熱點。")
        insert_attraction_content_by_name("淡水老街（金色水岸）", "沿著淡水河畔漫步，欣賞金黃落日交織的絕美海景。老街匯聚百年阿給、魚丸與鐵蛋等在地名產，洋溢著清代開港通商留下的異國懷舊風情。")
        insert_attraction_content_by_name("崁仔頂老街", "基隆最具代表性的深夜魚市場，起源於清代崁仔頂街。每當深夜燈火通明，拍賣聲此起彼起，展現北台灣最在地、最熱絡的海鮮交易采風。")
        # insert_attraction_content_by_name("九份老街", "")
        # insert_attraction_content_by_name("大稻埕迪化街", "")
        insert_attraction_content_by_name("十分老街", "全球知名的放天燈勝地，老街與平溪線鐵路相鄰相依，呈現「火車門前過」的獨特景觀，漫步其中能感受濃厚的懷舊鐵道與祈福文化。")
        insert_attraction_content_by_name("剝皮寮老街", "位在台北萬華，保存清代與日治時期的街屋建築與亭仔腳，斑駁紅磚牆交織歷史軌跡，現為融合展覽與文化資產保存的特色文創街區。")
        insert_attraction_content_by_name("雙溪老街", "坐落於雙溪渡口旁，昔日為茶葉與礦產轉運樞紐。老街保留古樸的中藥房與林益和堂等歷史建築，漫步其間能體會山城特有的寧靜與悠閒。")
        insert_attraction_content_by_name("平溪老街", "順山勢而建的懷舊小鎮，傳統石板路沿溪蜿蜒，可近距離感受鐵道穿梭鎮上的獨特風貌，充斥著古早味柑仔店與溫暖的人情味。")
        insert_attraction_content_by_name("菁桐老街", "平溪鐵路支線的終點站，曾是黑金礦業重鎮。保存完好的日式木造車站與石底大坑遺址，瀰漫著濃厚的黑金歲月與日式懷舊風情。")
        insert_attraction_content_by_name("深坑老街", "濃濃紅磚拱廊展現閩南建築風格，以聞名遐邇的深坑豆腐料理吸引無數饕客。走進古香古色的街巷，能品嚐豆腐冰淇淋並體驗悠閒的百年茶鄉風華。")
        insert_attraction_content_by_name("石碇老街", "以獨特的「吊腳樓」與不見天街建築聞名，懸空於溪床上的建造工藝令人稱奇。老街保有原始靜謐的步調，美味的手工豆腐料理更是造訪時的熱門首選。")
        insert_attraction_content_by_name("鶯歌老街", "台灣著名的陶瓷之都，古樸的石板路兩旁林立著各式精美陶藝小店與歷史老窯。遊客不僅能捏陶手作體驗 DIY，還能感受濃厚的工藝文化氛圍。")
        insert_attraction_content_by_name("富岡老街", "因鐵道設站而興起的客家小鎮，老街上留存著日治時期洗石子巴洛克洋樓「呂家聲洋樓」。漫步其中能感受寧靜懷舊的鐵道風情與樸實客家文化。")
        insert_attraction_content_by_name("坪林老街", "位於翡翠水庫水源保護區的文山包種茶鄉，老街保留古樸的石造房屋與傳統茶莊。走進山林沿著北勢溪漫步，品嚐清香茶餐與享受寧靜的慢活時光。")
        insert_attraction_content_by_name("三峽老街", "全台保存極為完整的巴洛克風格紅磚洋樓街區，精美拱廊與雕刻令人驚豔。搭配熱騰騰的在地名產金牛角麵包，交織出兼具視覺與味覺的古蹟之旅。")
        insert_attraction_content_by_name("大溪老街", "擁有一整排雕刻極為華麗的仿巴洛克風格立面建築，紀錄昔日大漢溪航運繁榮歷史。享用名揚全台的大溪豆干與碗粿，是深度體驗桃園人文采風的必訪景點。")
        insert_attraction_content_by_name("湖口老街", "新竹極具代表性的巴洛克式磚造建築群，街道兩側展現對稱精美立面與拱廊，伴隨清香客家美食與古樸街廓，深具客家聚落文化魅力。")
        insert_attraction_content_by_name("烏來老街", "充滿濃郁泰雅族原住民風情的山林老街，街上林立著烤山豬肉香腸與小米酒等在地美食。順遊烏來瀑布與台車，體驗溫泉與自然交織的舒壓小旅行。")
        insert_attraction_content_by_name("頭城老街", "被譽為「開蘭第一街」，街區融合清代閩南紅磚與日治時期昭和現代主義建築。漫步於古色古香的石板路上，能深刻感受宜蘭最早開發小鎮的繁華與滄桑。")
        insert_attraction_content_by_name("三坑老街", "保留最原始客家聚落型態的「龍潭第一街」，街尾的黑黑洗衣衫坑展現早期生活智慧。這裡步調悠閒，古樸紅磚牆與傳統客家麻糬交織出濃濃鄉土情懷。")
        insert_attraction_content_by_name("內灣老街", "位於內灣支線鐵道終點的山城老街，充滿濃厚的客家風情與懷舊漫畫采風。品嚐香噴噴的野薑花粽與客家擂茶，再欣賞懷舊的內灣戲院，十分療癒。")
        insert_attraction_content_by_name("北埔老街", "曾是客家墾拓重鎮，老街短短數百公尺內密度極高地保留了金廣福公館、慈天宮等一級古蹟。造訪此地必喝一碗香濃手工擂茶，細品古樸的客家人文歷史。")
        insert_attraction_content_by_name("利澤簡老街", "昔日宜蘭溪南地區的河港商埠，街上的永安宮為在地信仰中心。充滿懷舊閩南建築與水鄉歷史韻味，適合靜心感受昔日港邊歲月。")
        insert_attraction_content_by_name("南庄老街", "走進充滿客家與原住民文化的山城，桂花巷兩旁小吃林立，桂花冰與手工麵極具特色。順遊洗衫坑與懷舊南庄郵局，體驗幽靜蜿蜒的古巷漫步樂趣。")
        insert_attraction_content_by_name("汶水老街", "進入泰安溫泉的交通樞紐，保留早期客家聚落風貌。街上曬豬膽肝與手工草莓香腸等在地客家特色美食，充滿樸實濃郁的客家風情。")
        insert_attraction_content_by_name("洗水坑豆腐街", "又名清安豆腐街，因優質山泉水造就清甜豆腐而聞名。街上林立各式手工豆腐小吃，是前往泰安泡湯前不可錯過的美食盛宴。")
        insert_attraction_content_by_name("金門模範街", "興建於 1924 年，融合紅磚洋樓與日本大正時期巴洛克拱圈建築風格。街廓排列整齊有序，是金門最具代表性且繁華極具特色的老街。")
        insert_attraction_content_by_name("梧棲老街", "台中沿海古老的港口街區，保存朝元宮與老樟木建築，漫步於紅磚巷弄間可探訪傳統餅店與海線歷史，感受台中港灣風華。")
        insert_attraction_content_by_name("南屯老街", "台中市最早發展的聚落之一，又稱犁頭店街。街區緊鄰三級古蹟萬和宮，充滿傳統打鐵店與麻芛文化，呈現極濃郁的犁頭店采風。")
        # insert_attraction_content_by_name("鹿港老街", "")
        insert_attraction_content_by_name("集集老街", "因鐵路集集支線而興盛，周邊圍繞著綠色隧道與古樸車站。老街融合樟腦林業歷史與古早味小吃，是南投充滿綠意與鐵道記憶的景點。")
        insert_attraction_content_by_name("延平老街（西螺）", "延平路上留存一整排風格獨特的 Art Deco 幾何與巴洛克建築立面，展現昔日濁水溪畔繁華。走訪傳統醬油醬缸廠與品嚐九層疊麻糬，極具懷舊采風。")
        insert_attraction_content_by_name("太平老街（斗六）", "全長約 600 公尺，雲林最具代表性的巴洛克風格建築群。日治時期興建的精美山牆與幾何圖騰立面完好保存，展現華麗優雅的建築美學。")
        insert_attraction_content_by_name("北港老街", "以國定古蹟朝天宮為信仰中心，周邊老街香火鼎盛、人潮絡繹不絕。街上林立著數十年老店，大餅、麻油與花生糖等古早味名產交織出濃厚的台灣傳統人情味。")
        insert_attraction_content_by_name("馬公中央老街", "澎湖歷史最悠久的街區，紅磚踩踏鋪路與四眼井相互輝映。巷弄曲折充滿古樸離島風情，是探訪澎湖開發歷史與文創工藝的核心起點。")
        insert_attraction_content_by_name("奮起湖老街", "阿里山森林鐵路的中繼站，也是全台灣海拔最高的懷舊老街。老街依山而建，著名的高山鐵路便當、香氣濃郁的草仔粿與傳統檜木工藝，吸引無數山林遊客。")
        insert_attraction_content_by_name("菁寮老街", "因紀錄片《無米樂》與台劇熱播而爆紅，保留清代與日治時期的古厝、鐘表店與嫁妝街風貌，展現極為道地且親切的南臺灣農村人文。")
        insert_attraction_content_by_name("鹽水老街", "以蜂炮盛會與月津港節聞名全台，街區保存八角樓等清代木造與磚造建築，蘊含豐厚的鹽水古港歷史與節慶文化采風。")
        insert_attraction_content_by_name("關山老街", "台東最具懷舊氛圍的小鎮街區，保有大量日式木造官舍與舊關山驛。棋盤式的街廓與寧靜的花東縱谷風光交織出恬淡舒心的悠閒節奏。")
        insert_attraction_content_by_name("新化老街", "曾為台南山區農產集散地，整齊劃一的巴洛克風格洗石子山牆令人驚豔。街上雕花細緻多變，融合老餅舖與傳統美食，彰顯昔日商號繁華。")
        # insert_attraction_content_by_name("安平老街", "")
        insert_attraction_content_by_name("神農街", "台南保存最完整的清代清代條仔厝街區，夜晚紅燈籠亮起時別具復古氛圍。老屋改造的文創小店、酒吧與咖啡館錯落其間，是感受府城慢活夜魅力的最佳去處。")
        insert_attraction_content_by_name("美濃老街", "高雄客家文化的精神核心，又稱永安老街。周邊保存完整的客家夥房與敬字亭，漫步其間可品嚐客家粄條、體驗油紙傘工藝與深厚人文。")
        insert_attraction_content_by_name("旗山老街", "曾是香蕉產業重鎮，老街保留了全台獨一無二的拱圈亭仔腳石拱廊與石造洋樓。品嚐著名的香蕉冰沙、香蕉蛋糕與各式在地小吃，展現出高屏平原的熱情采風。")
        insert_attraction_content_by_name("潮州老街", "位於屏東潮州核心地帶，周邊彙聚著名的燒冷冰、戲曲故事館與日式建築園區。老街展現豐富的人文底蘊與在地特色美食采風。")
        insert_attraction_content_by_name("恆春老街", "圍繞著台灣保存最完整的古光復古城牆發展，老街充滿南台灣悠閒步調。綠豆蒜冰品與在地海鮮美食林立，更是電影《海角七號》阿嘉的家所在地，懷舊感十足。")

        # ？？ 勝興老街 圍繞著百年歷史純木造「勝興車站」發展的老街，充滿舊山線鐵道懷舊氣息。沿街能品嚐客家小吃與擂茶，是鐵道迷與文青遊客極為喜愛的休閒勝地。
        # ？？ 水里車埕老街 被譽為「最後的火車站」，山谷間環繞著日式木造建築與貯木池。老街重現昔日林木業繁榮盛況，漫步於環湖步道與老街，感受如隱世桃花源般的寧靜美好。
        # ？？ 三鳳老街 南台灣規模最大的南北貨集中市場，歷史悠久，擁有「北迪化、南中街」之美譽。街區上方加蓋雨棚，年節時期張燈結綵、人潮洶湧，充滿道地的傳統府城采風。
    # end of if (len(get_all_attraction_contents()) == 0)

    # Attractions_Images
    # 人工查詢圖片再補充，不在初始化階段建立基本資料

if __name__ == "__main__":
    initial_database()
    print("資料庫與表格初始化完成！")

    if (len(get_all_attractions()) == 0):
        print("資料庫為空，建立基本資料中")
        initial_datas()
        print("新增基本資料完成！")
