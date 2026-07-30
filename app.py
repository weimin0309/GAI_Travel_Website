import os
import sqlite3

from flask import Flask, abort, jsonify, render_template, request
from dotenv import load_dotenv
import google.generativeai as genai

import database

load_dotenv()

app = Flask(__name__, static_folder="public", static_url_path="/public")

# Configure Gemini API
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
if not GEMINI_API_KEY:
    raise ValueError("GEMINI_API_KEY is not set in .env file")

genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel("gemini-3.5-flash")

# 前台頁面

@app.route("/")
def index():
    # DONE
    return render_template("landing_page.html")

@app.route("/home")
def home():
    # TODO 地圖索引或連結功能，暫時放棄，時間不夠
    return render_template("home.html", active_page="home")

# MEMO:
# 「老街故事」（active_page="intro"）會直接 get_list 列出完整列表
# 「搜尋景點」（active_page="search"）則會先出現搜尋框，透過 query_attraction 取得結果再渲染到頁面上的列表，所以兩者是共用列表元件的
# （各景點的詳細介紹文章傳入 navbar 的也是 active_page="intro"）

@app.route("/attractions/list", methods=["GET"])
def attractions_list():
    # TODO 從 query_list 取得列表，將列表內容依序填入 templates/components/card.html，顯示在頁面上
    # TODO 頁面需要能選擇依照緯度（從北到南）、熱門度、景點名稱、縣市名稱進行排序，且會進行列表分頁，可以選擇每個分頁的顯示數量
    # TODO 搜尋功能
    return abort(501)

@app.route("/api/attractions/list", methods=["GET"])
def get_list():
    # TODO 回傳完整的景點列表，包含景點名稱、城市或地區、分類（固定為老街）、圖片（可能為空）、簡短介紹、緯度、熱門度
    return abort(501) # jsonify({"status": "success", "data": []})

@app.route("/attractions/query", methods=["GET"])
def query_attraction():
    # TODO 依照傳入的關鍵字搜尋所有資料庫，回傳到 attractions
    keyword = request.args.get('keyword', type=str)
    return abort(501)

@app.route("/api/attractions/query", methods=["GET"])
def api_query_attraction():
    # TODO 依照傳入的關鍵字搜尋所有資料庫，回傳到 attractions
    keyword = request.args.get('keyword', type=str)
    return abort(501) # jsonify({"status": "success", "data": []})

@app.route("/attractions/<int:attraction_id>", methods=["GET"])
def attraction_detail(attraction_id):
    # TODO 將資料庫的內文填充到 intro.html 中，目前只有佔位樣板
    # TODO intro.html 改名為 attractions_description.html
    return render_template("intro.html")

@app.route("/api/attractions/new", methods=["POST"])
def write_introduction():
    # TODO 如果要進入的頁面沒有介紹文，透過 gemini API 產生一個內文，寫入 DB，再回傳給前端
    # prompt: 請產生一段安平老街的旅遊介紹文章，約一千字左右，以 markdown 格式寫作。只回覆文章內容，不包含其他文字（問候、詢問意見等等）
    return abort(501)

# 後臺系統

def _admin_record(attraction_id):
    conn = sqlite3.connect(database.DB_NAME)
    conn.row_factory = sqlite3.Row
    try:
        attraction = conn.execute("SELECT * FROM Attractions WHERE id = ?", (attraction_id,)).fetchone()
        if attraction is None:
            return None
        content = conn.execute("SELECT * FROM Attractions_Content WHERE id = ?", (attraction_id,)).fetchone()
        popularity = conn.execute("SELECT * FROM Attractions_Popularity WHERE id = ?", (attraction_id,)).fetchone()
        images = conn.execute(
            "SELECT * FROM Attractions_Images WHERE attraction_id = ? ORDER BY display_order, id",
            (attraction_id,),
        ).fetchall()
        return {
            "attraction": dict(attraction),
            "content": dict(content) if content else None,
            "popularity": dict(popularity) if popularity else None,
            "images": [dict(image) for image in images],
        }
    finally:
        conn.close()


def _payload():
    return request.get_json(silent=True) or request.form.to_dict()


def _required(payload, key):
    value = str(payload.get(key, "")).strip()
    if not value:
        raise ValueError(f"{key} is required")
    return value


def _attraction_values(payload):
    name, location = _required(payload, "name"), _required(payload, "location")
    try:
        latitude, longitude = float(payload.get("latitude")), float(payload.get("longitude"))
    except (TypeError, ValueError):
        raise ValueError("latitude and longitude must be numbers")
    if not -90 <= latitude <= 90 or not -180 <= longitude <= 180:
        raise ValueError("latitude or longitude is out of range")
    return name, location, latitude, longitude


def _save_details(attraction_id, payload):
    conn = sqlite3.connect(database.DB_NAME)
    try:
        if "introduction" in payload or "description" in payload:
            introduction = _required(payload, "introduction")
            description = str(payload.get("description", "")).strip()
            exists = conn.execute("SELECT 1 FROM Attractions_Content WHERE id = ?", (attraction_id,)).fetchone()
            if exists:
                conn.execute(
                    "UPDATE Attractions_Content SET introduction = ?, description = ?, update_time = datetime('now','localtime') WHERE id = ?",
                    (introduction, description, attraction_id),
                )
            else:
                conn.execute(
                    "INSERT INTO Attractions_Content (id, introduction, description, update_time) VALUES (?, ?, ?, datetime('now','localtime'))",
                    (attraction_id, introduction, description),
                )
        if {"indicator", "popularity", "reference_time", "reference_source"} & set(payload):
            try:
                indicator = int(payload.get("indicator"))
            except (TypeError, ValueError):
                raise ValueError("indicator must be an integer from 1 to 5")
            if not 1 <= indicator <= 5:
                raise ValueError("indicator must be an integer from 1 to 5")
            values = (indicator, _required(payload, "popularity"), _required(payload, "reference_time"), _required(payload, "reference_source"), attraction_id)
            exists = conn.execute("SELECT 1 FROM Attractions_Popularity WHERE id = ?", (attraction_id,)).fetchone()
            if exists:
                conn.execute(
                    "UPDATE Attractions_Popularity SET indicator = ?, popularity = ?, reference_time = ?, reference_source = ? WHERE id = ?",
                    values,
                )
            else:
                conn.execute(
                    "INSERT INTO Attractions_Popularity (id, indicator, popularity, reference_time, reference_source) VALUES (?, ?, ?, ?, ?)",
                    (attraction_id, *values[:-1]),
                )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


@app.route("/admin")
def admin_list():
    # 景點資料一覽，直接以表格列出景點基本資料
    # 沒時間了先不做批量刪除
    records = [_admin_record(row[0]) for row in database.get_all_attractions()]
    return render_template("admin.html", records=records)


@app.route("/admin/create")
def admin_create_new():
    return render_template("admin_form.html", record=None, mode="create")


@app.route("/admin/create/<int:attraction_id>", methods=["GET"])
def admin_create(attraction_id):
    # 新增景點詳細內容
	# TODO 上傳圖片（這個先不做）
	# TODO 要做資料驗證才能上傳，資料驗證另外寫個驗證器模組，不要寫在這裡
    record = _admin_record(attraction_id)
    if record is None:
        abort(404)
    return render_template("admin_form.html", record=record, mode="create-details")


@app.route("/api/admin/create", methods=["POST"])
def admin_api_create_attraction():
    try:
        attraction_id = database.insert_attraction(*_attraction_values(_payload()))
    except (ValueError, sqlite3.IntegrityError) as exc:
        return jsonify({"status": "error", "message": str(exc)}), 400
    return jsonify({"status": "success", "data": _admin_record(attraction_id)}), 201


@app.route("/api/admin/create/<int:attraction_id>", methods=["POST"])
def admin_api_create(attraction_id):
    if _admin_record(attraction_id) is None:
        abort(404)
    try:
        _save_details(attraction_id, _payload())
    except (ValueError, sqlite3.IntegrityError) as exc:
        return jsonify({"status": "error", "message": str(exc)}), 400
    return jsonify({"status": "success", "data": _admin_record(attraction_id)})


@app.route("/admin/update/<int:attraction_id>", methods=["GET"])
def admin_update(attraction_id):
    # 編輯景點詳細內容
	# TODO 上傳圖片（這個先不做）
	# TODO 要做資料驗證才能上傳，資料驗證另外寫個驗證器模組，不要寫在這裡
    record = _admin_record(attraction_id)
    if record is None:
        abort(404)
    return render_template("admin_form.html", record=record, mode="update")


@app.route("/api/admin/update/<int:attraction_id>", methods=["PUT"])
def admin_api_update(attraction_id):
    # 上傳資料
    if _admin_record(attraction_id) is None:
        abort(404)
    payload = _payload()
    try:
        if {"name", "location", "latitude", "longitude"} <= set(payload):
            database.update_attraction(attraction_id, *_attraction_values(payload))
        _save_details(attraction_id, payload)
    except (ValueError, sqlite3.IntegrityError) as exc:
        return jsonify({"status": "error", "message": str(exc)}), 400
    return jsonify({"status": "success", "data": _admin_record(attraction_id)})


@app.route("/api/admin/delete/<int:attraction_id>", methods=["DELETE"])
def admin_api_delete(attraction_id):
    if _admin_record(attraction_id) is None:
        abort(404)
    database.delete_attraction(attraction_id)
    return jsonify({"status": "success", "message": "attraction deleted"})

# TODO：以下內容如果之後有空的話再做，先把基本功能和評審要點完成
# 1. 新增圖片、設定圖片在文章中的位置，此功能目前還沒有規劃，所以 Attractions_Images table 其實會是空的
# 2. 依據熱門度或者頁面點擊量（另外統計）來建立統計圖表（對應到目前放棄的要點 B3，不在原本規劃中）

# Test Page
@app.route("/gemini/test", methods=["GET"])
def gemini_test():
    return render_template("gemini_test.html")

@app.route("/gemini/chat", methods=["POST"])
def gemini_chat():
    data = request.get_json(silent=True) or {}
    user_message = data.get("message", "").strip()

    if not user_message:
        return jsonify({"error": "訊息不能為空"}), 400

    try:
        response = model.generate_content(user_message)
        reply = response.text
        return jsonify({"reply": reply})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    app.run(port=5000, debug=True)
