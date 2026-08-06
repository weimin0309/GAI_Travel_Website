import os
from math import ceil

import googlemaps
from dotenv import load_dotenv
from google import genai
from flask import Flask, abort, jsonify, render_template, request, url_for
# from flask_cors import CORS

import database
from validator import validate_admin_data

load_dotenv()

app = Flask(__name__, static_folder="public", static_url_path="/public")
# CORS(app)

database.ensure_database()

# Configure Gemini API
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
client = None

if GEMINI_API_KEY:
    client = genai.Client(api_key=GEMINI_API_KEY)

# Configure Google Maps API
GOOGLE_MAPS_API_KEY = os.getenv("GOOGLE_MAPS_API_KEY")
gmaps = None

if GOOGLE_MAPS_API_KEY:
    gmaps = googlemaps.Client(key=GOOGLE_MAPS_API_KEY)

# 前台頁面

@app.route("/")
def index():
    return render_template("landing_page.html")

@app.route("/home")
def home():
    # TODO 地圖索引或連結功能，暫時放棄，時間不夠
    return render_template("home.html", active_page="home")

# MEMO:
# 「老街故事」（active_page="introduction"）會直接 get_list 列出完整列表
# 「搜尋景點」（active_page="search"）則會先出現搜尋框，透過 query_attraction 取得結果再渲染到頁面上的列表，所以兩者是共用列表元件的
# （各景點的詳細介紹文章傳入 navbar 的也是 active_page="introduction"）

SORT_OPTIONS = {
    "name": "景點名稱",
    "location": "縣市名稱",
    "popularity": "熱門度",
    "north_to_south": "從北到南",
    "south_to_north": "從南到北",
}
PER_PAGE_OPTIONS = (6, 9, 12, 24)


def _list_context(keyword, active_page, has_searched=True):
    """Build the shared list page context while preserving list controls in the URL."""
    sort_by = request.args.get("sort", "north_to_south")
    if sort_by not in SORT_OPTIONS:
        sort_by = "north_to_south"

    per_page = request.args.get("per_page", 9, type=int)
    if per_page not in PER_PAGE_OPTIONS:
        per_page = 9

    attractions = database.get_public_attractions(keyword, sort_by) if has_searched else []
    total = len(attractions)
    total_pages = ceil(total / per_page) if total else 0
    page = request.args.get("page", 1, type=int) or 1
    page = max(1, min(page, total_pages)) if total_pages else 1
    start = (page - 1) * per_page

    return {
        "attractions": attractions[start:start + per_page],
        "total_attractions": total,
        "keyword": keyword,
        "has_searched": has_searched,
        "active_page": active_page,
        "sort_by": sort_by,
        "sort_options": SORT_OPTIONS,
        "per_page": per_page,
        "per_page_options": PER_PAGE_OPTIONS,
        "page": page,
        "total_pages": total_pages,
    }


def pagination_url(page):
    """Return a URL for another page without dropping search and control values."""
    arguments = request.args.to_dict()
    arguments["page"] = page
    return url_for(request.endpoint, **arguments)


app.jinja_env.globals["pagination_url"] = pagination_url

@app.route("/attractions/list", methods=["GET"])
def attractions_list():
    return render_template("attractions_list.html", **_list_context("", "introduction"))

@app.route("/api/attractions/list", methods=["GET"])
def get_list():
    return jsonify({"status": "success", "data": database.get_public_attractions()})

@app.route("/attractions/query", methods=["GET"])
def query_attraction():
    keyword = (request.args.get("keyword", type=str) or "").strip()

    return render_template(
        "attractions_list.html",
        **_list_context(keyword, "search", has_searched="keyword" in request.args),
    )

@app.route("/stats", methods=["GET"])
def stats():
    """熱門度統計分析頁面"""
    top_attractions = database.get_top_popular_attractions(10)
    city_stats = database.get_city_popularity_stats()
    summary = database.get_popularity_summary()
    return render_template(
        "stats.html",
        active_page="stats",
        top_attractions=top_attractions,
        city_stats=city_stats,
        summary=summary,
    )

@app.route("/api/stats/popularity", methods=["GET"])
def api_stats_popularity():
    """熱門度統計分析 API Endpoint"""
    return jsonify({
        "status": "success",
        "top_attractions": database.get_top_popular_attractions(10),
        "city_stats": database.get_city_popularity_stats(),
        "summary": database.get_popularity_summary(),
    })


@app.route("/api/attractions/query", methods=["GET"])
def api_query_attraction():
    # 依照傳入的關鍵字搜尋所有資料庫，搜尋範圍包括景點名稱（COL_A_NAME）、地區名稱（COL_A_LOCATION）、介紹短文（COL_AC_INTRO）、介紹長文（COL_AC_DESC），然後回傳給前端
    keyword = (request.args.get("keyword", type=str) or "").strip()

    return jsonify({
        "status": "success",
        "keyword": keyword,
        "data": database.get_public_attractions(keyword) if keyword else [],
    })

@app.route("/api/attractions/geocode", methods=["GET"])
def api_get_geocode():
    """傳入景點名稱與所在地，回傳經緯度。
    Query params:
      - name: 景點名稱，例如「九份老街」
      - location: 所在地（縣市＋區域），例如「新北市瑞芳區」
    """
    if gmaps is None:
        return jsonify({"status": "error", "message": "Google Maps API is not configured"}), 503

    name = (request.args.get("name", type=str) or "").strip()
    location = (request.args.get("location", type=str) or "").strip()

    if not name:
        return jsonify({"status": "error", "message": "name 參數為必填"}), 400

    query = f"{name} {location}".strip()

    try:
        results = gmaps.geocode(query, language="zh-TW")
    except Exception as exc:
        return jsonify({"status": "error", "message": str(exc)}), 502

    if not results:
        return jsonify({"status": "error", "message": "找不到對應的地點"}), 404

    location_data = results[0]["geometry"]["location"]
    lat = round(location_data["lat"], 4)
    lng = round(location_data["lng"], 4)
    return jsonify({
        "status": "success",
        "name": name,
        "location": location,
        "lat": lat,
        "lng": lng,
    })

@app.route("/attractions/<int:attraction_id>", methods=["GET"])
def attraction_detail(attraction_id):
    attraction = database.get_public_attraction(attraction_id)

    if attraction is None:
        abort(404)
    return render_template(
        "attraction_description.html", attraction=attraction, active_page="introduction"
    )

@app.route("/api/attractions/new", methods=["POST"])
def write_introduction():
    if client is None:
        return jsonify({"status": "error", "message": "Gemini API is not configured"}), 503
    payload = _payload()

    try:
        attraction_id = int(payload.get("attraction_id"))
    except (TypeError, ValueError):
        return jsonify({"status": "error", "message": "attraction_id is required"}), 400
    attraction = database.get_public_attraction(attraction_id)

    if attraction is None:
        abort(404)

    # origin prompt: 請產生一段安平老街的旅遊介紹文章，約一千字左右，以 markdown 格式寫作。只回覆文章內容，不包含其他文字（問候、詢問意見等等）
    prompt = (
        f"請以繁體中文為{attraction['attraction_name']}（{attraction['location']}）撰寫約 1000 字的旅遊介紹。\n"
        "使用 Markdown，內容須客觀、避免捏造資訊，包含適合的參訪提醒。\n"
        "只回覆文章內容，不包含其他文字（問候、詢問意見等等）。\n"
    )

    try:
        response = client.models.generate_content(
            model="gemini-3.5-flash",
            contents=prompt,
        )
        description = response.text.strip()
        database.save_attraction_description(attraction_id, description)
    except Exception as exc:
        return jsonify({"status": "error", "message": str(exc)}), 502

    return jsonify({"status": "success", "data": database.get_public_attraction(attraction_id)})
    return abort(501)

# 後臺系統

def _payload():
    return request.get_json(silent=True) or request.form.to_dict()


def _validated_payload():
    errors, data = validate_admin_data(_payload())
    return errors, data


@app.route("/admin")
def admin_list():
    # 景點資料一覽，直接以表格列出景點基本資料
    # 沒時間了先不做批量刪除
    return render_template("admin.html", records=database.get_admin_records())


@app.route("/admin/create")
def admin_create_new():
    return render_template("admin_form.html", record=None, mode="create")


@app.route("/api/admin/create", methods=["POST"])
def admin_api_create():
    errors, data = _validated_payload()
    if errors:
        return jsonify({"status": "error", "errors": errors, "message": "資料驗證失敗"}), 400
    try:
        attraction_id = database.create_admin_record(data)
    except Exception as exc:
        return jsonify({"status": "error", "errors": [str(exc)], "message": "儲存失敗"}), 400
    return jsonify({"status": "success", "message": "新增成功", "data": database.get_admin_record(attraction_id)}), 201


@app.route("/admin/update/<int:attraction_id>", methods=["GET"])
def admin_update(attraction_id):
    # 編輯景點詳細內容
	# TODO 上傳圖片（這個先不做）
    record = database.get_admin_record(attraction_id)
    if record is None:
        abort(404)
    return render_template("admin_form.html", record=record, mode="update")


@app.route("/api/admin/update/<int:attraction_id>", methods=["PUT"])
def admin_api_update(attraction_id):
    # 上傳資料
    if database.get_admin_record(attraction_id) is None:
        abort(404)
    errors, data = _validated_payload()
    if errors:
        return jsonify({"status": "error", "errors": errors, "message": "資料驗證失敗"}), 400
    try:
        database.update_admin_record(attraction_id, data)
    except Exception as exc:
        return jsonify({"status": "error", "errors": [str(exc)], "message": "更新失敗"}), 400
    return jsonify({"status": "success", "message": "更新成功", "data": database.get_admin_record(attraction_id)})


@app.route("/api/admin/delete/<int:attraction_id>", methods=["DELETE"])
def admin_api_delete(attraction_id):
    if not database.delete_admin_record(attraction_id):
        abort(404)
    return jsonify({"status": "success", "message": "刪除成功"})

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

    if client is None:
        return jsonify({"error": "Gemini API is not configured"}), 503

    try:
        response = client.models.generate_content(
            model="gemini-3.5-flash",
            contents=user_message,
        )
        return jsonify({"reply": response.text})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
