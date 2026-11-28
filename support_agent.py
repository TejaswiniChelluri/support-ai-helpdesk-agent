"""
Task 4: Complete Support Agent
---------------------------------
This module ties Tasks 1-3 together into a single conversational agent:

    - Uses hybrid_search() (Task 3, which itself reuses Task 1) to find
      the best matching FAQ for a user's message.
    - Uses LLMClient.generate_faq_response() (Task 2) to turn that FAQ
      into a natural, grounded reply.
    - Tracks conversation history, confidence scores, and low-confidence
      streaks.
    - Handles escalation to a mock human-support ticket.
"""

import random
from dataclasses import dataclass

from faq_matcher import hybrid_search


FALLBACK_MESSAGE = (
    "I don't have information about that in my knowledge base. "
    "Would you like me to connect you with a human support agent?"
)

LOW_CONFIDENCE_STREAK_LIMIT = 3
ESCALATION_SUGGESTION_MESSAGE = (
    "It looks like I may not have enough information to help. "
    "Would you like to contact human support?"
)


@dataclass
class ConversationTurn:
    """A single turn in the conversation (either the user or SupportAI)."""

    role: str  # "user" or "assistant"
    content: str
    faq_id: str = None
    confidence: float = None


class SupportAgent:
    """
    Orchestrates FAQ retrieval, LLM response generation, conversation
    history, confidence tracking, and human escalation.
    """

    def __init__(self, faqs, llm_client, confidence_threshold=0.15):
        """
        Args:
            faqs (list[dict]): the FAQ knowledge base (Task 1).
            llm_client (LLMClient): a configured LLM client (Task 2).
            confidence_threshold (float): minimum hybrid-search score
                required to treat a match as "confident".
        """
        self.faqs = faqs
        self.llm_client = llm_client
        self.confidence_threshold = confidence_threshold

        self.conversation_history = []  # list[ConversationTurn]
        self.is_escalated = False
        self.low_confidence_streak = 0

    def handle_message(self, user_message):
        """
        Process a single user message end-to-end.

        Workflow:
            1. Record the user's message in history.
            2. Run hybrid_search() to retrieve candidate FAQs.
            3. Select the best (highest-scoring) FAQ.
            4. If confident enough, ask the LLM to generate a grounded
               response and record it.
            5. If not confident enough, return the fallback message with
               confidence 0.0.
            6. Track consecutive low-confidence turns for escalation
               suggestions.

        Args:
            user_message (str): the raw text the user typed.

        Returns:
            dict: {
                "response": str,
                "faq_id": str | None,
                "confidence": float,
                "suggest_escalation": bool,
            }
        """
        # STEP 1: record the user message.
        self.conversation_history.append(
            ConversationTurn(role="user", content=user_message)
        )

        if not user_message or not user_message.strip():
            fallback_turn = ConversationTurn(
                role="assistant", content=FALLBACK_MESSAGE, faq_id=None, confidence=0.0
            )
            self.conversation_history.append(fallback_turn)
            return {
                "response": FALLBACK_MESSAGE,
                "faq_id": None,
                "confidence": 0.0,
                "suggest_escalation": False,
            }

        # STEP 2: retrieve candidate FAQs via hybrid search (Task 3).
        results = hybrid_search(self.faqs, user_message, top_k=1)

        # STEP 3: select the best FAQ (if any).
        best_faq, best_score = (None, 0.0)
        if results:
            best_faq, best_score = results[0]

        # STEP 4: confident match -> ask the LLM for a grounded response.
        if best_faq is not None and best_score >= self.confidence_threshold:
            try:
                assistant_response = self.llm_client.generate_faq_response(
                    user_message, best_faq
                )
            except RuntimeError as exc:
                # Never crash the app if the LLM call fails; degrade
                # gracefully with a clear, user-friendly message.
                assistant_response = (
                    "Sorry, I found a relevant FAQ but couldn't generate a "
                    f"response right now ({exc}). Here is the official "
                    f"answer instead: {best_faq['answer']}"
                )

            confidence = round(float(best_score), 4)
            self.conversation_history.append(
                ConversationTurn(
                    role="assistant",
                    content=assistant_response,
                    faq_id=best_faq["id"],
                    confidence=confidence,
                )
            )

            # A confident response resets the low-confidence streak.
            self.low_confidence_streak = 0

            return {
                "response": assistant_response,
                "faq_id": best_faq["id"],
                "confidence": confidence,
                "suggest_escalation": False,
            }

        # STEP 5: not confident enough -> fallback response.
        self.conversation_history.append(
            ConversationTurn(
                role="assistant", content=FALLBACK_MESSAGE, faq_id=None, confidence=0.0
            )
        )

        # STEP 6: track consecutive low-confidence responses.
        self.low_confidence_streak += 1
        suggest_escalation = self.low_confidence_streak >= LOW_CONFIDENCE_STREAK_LIMIT

        response_text = FALLBACK_MESSAGE
        if suggest_escalation:
            response_text = f"{FALLBACK_MESSAGE} {ESCALATION_SUGGESTION_MESSAGE}"

        return {
            "response": response_text,
            "faq_id": None,
            "confidence": 0.0,
            "suggest_escalation": suggest_escalation,
        }

    def escalate(self, reason="User requested human support"):
        """
        Escalate the conversation to a (mock) human support ticket.

        Args:
            reason (str): why the escalation happened.

        Returns:
            dict: {
                "response": str,
                "ticket_id": str,
            }
        """
        self.is_escalated = True

        ticket_id = f"TICKET-{random.randint(10000, 99999)}"

        response_text = (
            "Your request has been escalated to our support team.\n\n"
            f"Ticket ID: {ticket_id}\n"
            "Estimated response time: within 4 business hours.\n\n"
            "(This is a mock/demo ticket for demonstration purposes.)"
        )

        self.conversation_history.append(
            ConversationTurn(
                role="assistant",
                content=f"{response_text} Reason: {reason}",
                faq_id=None,
                confidence=None,
            )
        )

        return {
            "response": response_text,
            "ticket_id": ticket_id,
        }

    def get_conversation_summary(self):
        """
        Build a readable summary of the full conversation so far.

        Returns:
            list[dict]: one dict per turn, containing role, content,
            faq_id, and confidence.
        """
        return [
            {
                "role": turn.role,
                "content": turn.content,
                "faq_id": turn.faq_id,
                "confidence": turn.confidence,
            }
            for turn in self.conversation_history
        ]

    def reset(self):
        """Clear conversation history, escalation status, and streak."""
        self.conversation_history = []
        self.is_escalated = False
        self.low_confidence_streak = 0
