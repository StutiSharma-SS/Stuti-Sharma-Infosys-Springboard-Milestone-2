import os
import uuid
import bcrypt
from flask import Flask, request, jsonify, send_from_directory, session
from flask_cors import CORS
from dotenv import load_dotenv
from database import init_db, create_user, get_user_by_email, get_user_by_id, save_analysis, get_analysis_by_id, get_analyses_by_user
from ai_analyzer import extract_resume_text, analyze_resume_with_ai

load_dotenv()

app = Flask(__name__, static_folder="frontend")
app.secret_key = os.getenv("SECRET_KEY", "fallback_dev_secret_key_change_in_prod")
CORS(app, supports_credentials=True)

UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

ALLOWED_EXTENSIONS = {"pdf", "docx"}


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


# ─── Serve Frontend HTML Files ────────────────────────────────────────────────

@app.route("/")
def index():
    return send_from_directory("frontend", "login.html")


@app.route("/<path:filename>")
def serve_frontend(filename):
    return send_from_directory("frontend", filename)


# ─── Auth Routes ──────────────────────────────────────────────────────────────

@app.route("/register", methods=["POST"])
def register():
    try:
        data = request.get_json()
        if not data:
            return jsonify({"success": False, "message": "No data provided."}), 400

        full_name = data.get("full_name", "").strip()
        email = data.get("email", "").strip().lower()
        password = data.get("password", "")
        confirm_password = data.get("confirm_password", "")

        # Validation
        if not full_name or not email or not password or not confirm_password:
            return jsonify({"success": False, "message": "All fields are required."}), 400

        if password != confirm_password:
            return jsonify({"success": False, "message": "Passwords do not match."}), 400

        if len(password) < 6:
            return jsonify({"success": False, "message": "Password must be at least 6 characters."}), 400

        # Hash the password
        password_hash = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

        user_id = create_user(full_name, email, password_hash)
        if user_id is None:
            return jsonify({"success": False, "message": "Email already registered."}), 409

        return jsonify({"success": True, "message": "Registration successful! Please log in."}), 201

    except Exception as e:
        return jsonify({"success": False, "message": "Server error during registration."}), 500


@app.route("/login", methods=["POST"])
def login():
    try:
        data = request.get_json()
        if not data:
            return jsonify({"success": False, "message": "No data provided."}), 400

        email = data.get("email", "").strip().lower()
        password = data.get("password", "")

        if not email or not password:
            return jsonify({"success": False, "message": "Email and password are required."}), 400

        user = get_user_by_email(email)
        if not user:
            return jsonify({"success": False, "message": "Invalid email or password."}), 401

        if not bcrypt.checkpw(password.encode("utf-8"), user["password_hash"].encode("utf-8")):
            return jsonify({"success": False, "message": "Invalid email or password."}), 401

        session["user_id"] = user["id"]
        session["user_name"] = user["full_name"]

        return jsonify({
            "success": True,
            "message": "Login successful.",
            "user": {
                "id": user["id"],
                "full_name": user["full_name"],
                "email": user["email"]
            }
        }), 200

    except Exception as e:
        return jsonify({"success": False, "message": "Server error during login."}), 500


@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return jsonify({"success": True, "message": "Logged out successfully."}), 200


@app.route("/me", methods=["GET"])
def me():
    user_id = session.get("user_id")
    if not user_id:
        return jsonify({"success": False, "message": "Not authenticated."}), 401
    user = get_user_by_id(user_id)
    if not user:
        return jsonify({"success": False, "message": "User not found."}), 404
    return jsonify({
        "success": True,
        "user": {
            "id": user["id"],
            "full_name": user["full_name"],
            "email": user["email"]
        }
    }), 200


# ─── Resume Upload & Analysis ─────────────────────────────────────────────────

@app.route("/upload", methods=["POST"])
def upload():
    try:
        user_id = session.get("user_id")
        if not user_id:
            return jsonify({"success": False, "message": "You must be logged in to upload a resume."}), 401

        if "resume" not in request.files:
            return jsonify({"success": False, "message": "No file provided."}), 400

        file = request.files["resume"]
        if file.filename == "":
            return jsonify({"success": False, "message": "No file selected."}), 400

        if not allowed_file(file.filename):
            return jsonify({"success": False, "message": "Only PDF and DOCX files are allowed."}), 400

        # Save file securely
        ext = file.filename.rsplit(".", 1)[1].lower()
        unique_filename = f"{uuid.uuid4().hex}.{ext}"
        file_path = os.path.join(UPLOAD_FOLDER, unique_filename)
        file.save(file_path)

        # Extract text
        try:
            resume_text = extract_resume_text(file_path, file.filename)
        except ValueError as e:
            os.remove(file_path)
            return jsonify({"success": False, "message": str(e)}), 422

        if not resume_text or len(resume_text) < 50:
            os.remove(file_path)
            return jsonify({"success": False, "message": "Could not extract readable text from the file."}), 422

        # Analyze with AI
        try:
            analysis_data = analyze_resume_with_ai(resume_text)
        except ValueError as e:
            os.remove(file_path)
            return jsonify({"success": False, "message": str(e)}), 500

        # Save to database
        analysis_id = save_analysis(user_id, file.filename, analysis_data)

        # Clean up uploaded file
        os.remove(file_path)

        return jsonify({
            "success": True,
            "message": "Resume analyzed successfully.",
            "analysis_id": analysis_id
        }), 201

    except Exception as e:
        return jsonify({"success": False, "message": "An unexpected error occurred during upload."}), 500


@app.route("/analysis/<int:analysis_id>", methods=["GET"])
def get_analysis(analysis_id):
    try:
        user_id = session.get("user_id")
        if not user_id:
            return jsonify({"success": False, "message": "Not authenticated."}), 401

        analysis = get_analysis_by_id(analysis_id)
        if not analysis:
            return jsonify({"success": False, "message": "Analysis not found."}), 404

        if analysis["user_id"] != user_id:
            return jsonify({"success": False, "message": "Access denied."}), 403

        return jsonify({"success": True, "analysis": analysis}), 200

    except Exception as e:
        return jsonify({"success": False, "message": "Server error retrieving analysis."}), 500


@app.route("/my-analyses", methods=["GET"])
def my_analyses():
    try:
        user_id = session.get("user_id")
        if not user_id:
            return jsonify({"success": False, "message": "Not authenticated."}), 401

        analyses = get_analyses_by_user(user_id)
        return jsonify({"success": True, "analyses": analyses}), 200

    except Exception as e:
        return jsonify({"success": False, "message": "Server error."}), 500


# ─── Main ──────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    init_db()
    print("=" * 50)
    print(" AI Resume Analyzer - Flask Backend")
    print(" Running on: http://127.0.0.1:5000")
    print("=" * 50)
    app.run(debug=True, use_reloader=False, port=5000)
