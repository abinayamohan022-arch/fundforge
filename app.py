"""
Grant Genius - Flask Backend API
Serves the frontend and provides REST endpoints for proposal generation.
"""

import json
import os
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from generator import generate_proposal, get_all_agencies

app = Flask(__name__, static_folder="static", template_folder="templates")
CORS(app)


# ---------------------------------------------------------------------------
# Static file serving
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    return send_from_directory("templates", "index.html")


@app.route("/static/<path:filename>")
def static_files(filename):
    return send_from_directory("static", filename)


# ---------------------------------------------------------------------------
# API Endpoints
# ---------------------------------------------------------------------------

@app.route("/api/agencies", methods=["GET"])
def api_agencies():
    """Return all available funding agencies."""
    try:
        agencies = get_all_agencies()
        return jsonify({"success": True, "agencies": agencies})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/generate", methods=["POST"])
def api_generate():
    """Generate a grant proposal from submitted form data."""
    try:
        data = request.get_json(force=True)
        if not data:
            return jsonify({"success": False, "error": "No data provided"}), 400

        # Basic validation
        required_fields = ["agency_id", "project_title", "pi_name", "organization"]
        missing = [f for f in required_fields if not data.get(f, "").strip()]
        if missing:
            return jsonify({
                "success": False,
                "error": f"Missing required fields: {', '.join(missing)}"
            }), 400

        proposal = generate_proposal(data)
        return jsonify({"success": True, "proposal": proposal})

    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400
    except Exception as e:
        return jsonify({"success": False, "error": f"Generation failed: {str(e)}"}), 500


@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "service": "Grant Genius API"})


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    print("Grant Genius is starting...")
    print("API available at: http://localhost:5000")
    print("Open your browser to: http://localhost:5000")
    app.run(debug=True, host="0.0.0.0", port=5000)
