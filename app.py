"""
Flask Web Application
------------------------
Integrates Task 1 (faq.py), Task 2 (llm_client.py), Task 3
(faq_matcher.py), and Task 4 (support_agent.py) behind a small REST API,
and serves the chat UI.

Routes:
    GET  /              -> renders templates/index.html
    POST /api/chat       -> handles a user chat message
    POST /api/escalate   -> escalates to a mock human support ticket
    POST /api/reset      -> resets the conversation
    GET  /api/history    -> returns conversation history
    GET  /api/status     -> returns escalation status + low-confidence streak
"""

import os

from flask import Flask, jsonify, render_template, request
from dotenv import load_dotenv

from faq import FAQS
from llm_client import LLMClient
from support_agent import SupportAgent

# Load environment variables from .env (never commit the real .env file).
load_dotenv()

app = Flask(__name__)

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
MODEL_NAME = "openai/gpt-4o-mini"
CONFIDENCE_THRESHOLD = 0.15

if not OPENROUTER_API_KEY:
    print(
        "WARNING: OPENROUTER_API_KEY is not set. Create a .env file based on "
        ".env.example, or the /api/chat route will return an error when a "
        "confident FAQ match requires an LLM response."
    )

# A single shared LLM client and SupportAgent instance for this simple
# demo app. In a production app, you'd likely manage a SupportAgent per
# user session instead of a single global instance.
llm_client = LLMClient(api_key=OPENROUTER_API_KEY, model=MODEL_NAME)
agent = SupportAgent(
    faqs=FAQS, llm_client=llm_client, confidence_threshold=CONFIDENCE_THRESHOLD
)


@app.route("/")
def index():
    """Render the main chat UI."""
    return render_template("index.html")


@app.route("/api/chat", methods=["POST"])
def chat():
    """
    Handle an incoming chat message.

    Expects JSON: {"message": "How do I reset my password?"}
    Returns JSON: {
        "response": str,
        "faq_id": str | None,
        "confidence": float,
        "escalated": bool,
        "suggest_escalation": bool
    }
    """
    try:
        data = request.get_json(silent=True)
        if not data or "message" not in data:
            return jsonify({"error": "Request must include a 'message' field."}), 400

        user_message = str(data["message"]).strip()
        if not user_message:
            return jsonify({"error": "Message cannot be empty."}), 400

        result = agent.handle_message(user_message)

        return jsonify(
            {
                "response": result["response"],
                "faq_id": result["faq_id"],
                "confidence": result["confidence"],
                "escalated": agent.is_escalated,
                "suggest_escalation": result["suggest_escalation"],
            }
        )
    except Exception as exc:  # noqa: BLE001 - guard route from crashing
        return jsonify({"error": f"Something went wrong: {exc}"}), 500


@app.route("/api/escalate", methods=["POST"])
def escalate():
    """
    Escalate the current conversation to a mock human support ticket.

    Accepts optional JSON: {"reason": "..."}
    Returns JSON: {"response": str, "ticket_id": str, "escalated": true}
    """
    try:
        data = request.get_json(silent=True) or {}
        reason = data.get("reason", "User requested human support")

        result = agent.escalate(reason=reason)

        return jsonify(
            {
                "response": result["response"],
                "ticket_id": result["ticket_id"],
                "escalated": True,
            }
        )
    except Exception as exc:  # noqa: BLE001
        return jsonify({"error": f"Something went wrong: {exc}"}), 500


@app.route("/api/reset", methods=["POST"])
def reset():
    """Reset the SupportAgent's conversation state."""
    try:
        agent.reset()
        return jsonify({"success": True, "message": "Conversation has been reset."})
    except Exception as exc:  # noqa: BLE001
        return jsonify({"error": f"Something went wrong: {exc}"}), 500


@app.route("/api/history", methods=["GET"])
def history():
    """Return the full conversation history."""
    try:
        return jsonify({"history": agent.get_conversation_summary()})
    except Exception as exc:  # noqa: BLE001
        return jsonify({"error": f"Something went wrong: {exc}"}), 500


@app.route("/api/status", methods=["GET"])
def status():
    """Return escalation status and low-confidence streak."""
    try:
        return jsonify(
            {
                "escalated": agent.is_escalated,
                "low_confidence_streak": agent.low_confidence_streak,
            }
        )
    except Exception as exc:  # noqa: BLE001
        return jsonify({"error": f"Something went wrong: {exc}"}), 500


if __name__ == "__main__":
    app.run(debug=False)
