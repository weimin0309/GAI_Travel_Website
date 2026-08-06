import sqlite3
import initial_datas as init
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


PUBLIC_SORT_ORDERS = {
    "name": f"a.{COL_A_NAME} COLLATE NOCASE, a.{COL_A_ID}",
    "location": f"a.{COL_A_LOCATION} COLLATE NOCASE, a.{COL_A_NAME} COLLATE NOCASE, a.{COL_A_ID}",
    "popularity": f"COALESCE(p.{COL_AP_INDICATOR}, 0) DESC, a.{COL_A_NAME} COLLATE NOCASE, a.{COL_A_ID}",
    "north_to_south": f"a.{COL_A_LATITUDE} IS NULL, a.{COL_A_LATITUDE} DESC, a.{COL_A_NAME} COLLATE NOCASE, a.{COL_A_ID}",
    "south_to_north": f"a.{COL_A_LATITUDE} IS NULL, a.{COL_A_LATITUDE} ASC, a.{COL_A_NAME} COLLATE NOCASE, a.{COL_A_ID}",
}


def _public_attraction_rows(keyword=None, sort_by="name"):
    """Return presentation-ready attraction data for the public site."""
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    try:
        clauses, params = [], []
        if keyword:
            pattern = f"%{keyword.strip()}%"
            clauses.append(
                f"(a.{COL_A_NAME} LIKE ? OR a.{COL_A_LOCATION} LIKE ? OR "
                f"COALESCE(c.{COL_AC_INTRO}, '') LIKE ? OR COALESCE(c.{COL_AC_DESC}, '') LIKE ?)"
            )
            params.extend([pattern] * 4)
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        order_by = PUBLIC_SORT_ORDERS.get(sort_by, PUBLIC_SORT_ORDERS["name"])
        rows = conn.execute(
            f"""SELECT a.{COL_A_ID}, a.{COL_A_NAME}, a.{COL_A_LOCATION},
                       a.{COL_A_LATITUDE}, a.{COL_A_LONGTITUDE},
                       c.{COL_AC_INTRO}, c.{COL_AC_DESC}, c.{COL_AC_UPDATE_TIME},
                       p.{COL_AP_INDICATOR}, p.{COL_AP_POPULARITY},
                       p.{COL_AP_REF_TIME}, p.{COL_AP_REF_SRC}
                FROM {TABLE_ATTRACTIONS} a
                LEFT JOIN {TABLE_ATTRACTIONS_CONTENT} c ON c.{COL_AC_ID} = a.{COL_A_ID}
                LEFT JOIN {TABLE_ATTRACTIONS_POPULARITY} p ON p.{COL_AP_ID} = a.{COL_A_ID}
                {where} ORDER BY {order_by}""",
            params,
        ).fetchall()
        images = conn.execute(
            f"SELECT {COL_AI_AID}, {COL_AI_PATH} FROM {TABLE_ATTRACTIONS_IMAGES} "
            f"ORDER BY {COL_AI_AID}, {COL_AI_ORDER}, {COL_AI_ID}"
        ).fetchall()
    finally:
        conn.close()
    image_map = {}
    for image in images:
        image_map.setdefault(image[COL_AI_AID], []).append(image[COL_AI_PATH])
    result = []
    for row in rows:
        item = dict(row)
        item["images"] = image_map.get(item[COL_A_ID], [])
        item["cover_image"] = item["images"][0] if item["images"] else None
        result.append(item)
    return result


def get_public_attractions(keyword=None, sort_by="name"):
    return _public_attraction_rows(keyword, sort_by)


def get_public_attraction(attraction_id):
    return next((item for item in _public_attraction_rows() if item[COL_A_ID] == attraction_id), None)


def save_attraction_description(attraction_id, description):
    """Save an AI-generated description without putting SQL in a route."""
    conn = sqlite3.connect(DB_NAME)
    try:
        cursor = conn.execute(
            f"UPDATE {TABLE_ATTRACTIONS_CONTENT} SET {COL_AC_DESC} = ?, "
            f"{COL_AC_UPDATE_TIME} = datetime('now', 'localtime') WHERE {COL_AC_ID} = ?",
            (description, attraction_id),
        )
        conn.commit()
        return cursor.rowcount > 0
    finally:
        conn.close()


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


# ==========================================
# 5. Attractions Popularity Statistics (熱門度統計分析)
# ==========================================

def get_top_popular_attractions(limit=10):
    """取得前十大熱門景點（使用 COL_AP_INDICATOR 重新評估指標進行排序）"""
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(
            f"""SELECT a.{COL_A_ID}, a.{COL_A_NAME}, a.{COL_A_LOCATION},
                       SUBSTR(a.{COL_A_LOCATION}, 1, 3) AS city,
                       p.{COL_AP_INDICATOR}, p.{COL_AP_POPULARITY},
                       p.{COL_AP_REF_TIME}, p.{COL_AP_REF_SRC}
                FROM {TABLE_ATTRACTIONS} a
                JOIN {TABLE_ATTRACTIONS_POPULARITY} p ON a.{COL_A_ID} = p.{COL_AP_ID}
                ORDER BY p.{COL_AP_INDICATOR} DESC, a.{COL_A_NAME} ASC
                LIMIT ?""",
            (limit,),
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def get_city_popularity_stats():
    """取得各縣市熱門度分析資料（使用 COL_AP_INDICATOR 指標，計算景點數量、平均熱門度與加總熱門度）"""
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(
            f"""SELECT SUBSTR(a.{COL_A_LOCATION}, 1, 3) AS city,
                       COUNT(a.{COL_A_ID}) AS attraction_count,
                       ROUND(AVG(p.{COL_AP_INDICATOR}), 2) AS avg_indicator,
                       SUM(p.{COL_AP_INDICATOR}) AS total_indicator
                FROM {TABLE_ATTRACTIONS} a
                JOIN {TABLE_ATTRACTIONS_POPULARITY} p ON a.{COL_A_ID} = p.{COL_AP_ID}
                GROUP BY SUBSTR(a.{COL_A_LOCATION}, 1, 3)
                ORDER BY total_indicator DESC, avg_indicator DESC"""
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def get_popularity_summary():
    """取得熱門度統計的整體摘要數據"""
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    try:
        summary = conn.execute(
            f"""SELECT COUNT(a.{COL_A_ID}) AS total_attractions,
                       ROUND(AVG(p.{COL_AP_INDICATOR}), 2) AS overall_avg_indicator,
                       SUM(p.{COL_AP_INDICATOR}) AS overall_sum_indicator
                FROM {TABLE_ATTRACTIONS} a
                JOIN {TABLE_ATTRACTIONS_POPULARITY} p ON a.{COL_A_ID} = p.{COL_AP_ID}"""
        ).fetchone()
        city_stats = get_city_popularity_stats()
        top_total_city = city_stats[0]["city"] if city_stats else ""
        top_avg_city = max(city_stats, key=lambda x: x["avg_indicator"])["city"] if city_stats else ""
        return {
            "total_attractions": summary["total_attractions"] if summary else 0,
            "overall_avg_indicator": summary["overall_avg_indicator"] if summary else 0,
            "overall_sum_indicator": summary["overall_sum_indicator"] if summary else 0,
            "total_cities": len(city_stats),
            "top_total_city": top_total_city,
            "top_avg_city": top_avg_city,
        }
    finally:
        conn.close()



if __name__ == "__main__":
    # 檢查表格是否存在，不存在就建立表格
    initial_database()
    print("資料庫與表格初始化完成！")

    if (len(get_all_attractions()) == 0):
        print("資料庫為空，建立基本資料中")
        init.datas()
        print("新增基本資料完成！")
