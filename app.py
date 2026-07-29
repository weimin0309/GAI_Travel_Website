import os
from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv
import google.generativeai as genai

load_dotenv()

app = Flask(__name__, static_folder='public', static_url_path='/public')

# Configure Gemini API
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
if not GEMINI_API_KEY:
    raise ValueError("GEMINI_API_KEY is not set in .env file")

genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel("gemini-3.5-flash")


@app.route("/")
def index():
    return render_template("landing_page.html")

@app.route("/home")
def home():
    return render_template("home.html", active_page="home")

@app.route("/introduction")
def intro():
    return render_template("intro.html")

@app.route("/gemini")
def gemini_test():
    return render_template("gemini_test.html")


@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json()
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
