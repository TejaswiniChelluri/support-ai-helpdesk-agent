# SupportAI — AI-Powered Helpdesk Agent

## 1. Project Title

**SupportAI – AI Helpdesk Agent**

Live project demo:  https://support-ai-helpdesk-agent.onrender.com
Note: Free-tier hosting may put applications to sleep after inactivity. Please allow some time for the initial startup.
## 2. Project Description

SupportAI is a conversational customer-support application that answers
user questions by retrieving the most relevant entry from a structured
FAQ knowledge base and then using a large language model (LLM) to turn
that FAQ into a natural, friendly reply — **without letting the LLM
invent information**. If no FAQ confidently matches the question, the
system offers to escalate the user to a mock human-support ticket.

## 3. Objective

Demonstrate, in a single small project, how classical information
retrieval (keyword search), NLP-based similarity search (TF-IDF +
cosine similarity), and an LLM can be combined into a retrieval-augmented
support agent that is grounded, explainable, and resistant to
hallucination.

## 4. Features

- Structured FAQ knowledge base (7 entries) stored in plain Python.
- Keyword-based FAQ search.
- TF-IDF vectorization + cosine similarity FAQ search.
- Hybrid search that merges keyword and TF-IDF scores.
- Confidence scoring for every match.
- LLM-generated natural-language responses, grounded strictly in the
  matched FAQ (via OpenRouter, model `openai/gpt-4o-mini`).
- Fallback response when no FAQ confidently matches.
- Escalation to a mock human-support ticket after repeated low-confidence
  questions or on request.
- Full conversation history tracking.
- Conversation reset.
- Responsive, professional chat-based web UI.

## 5. Technology Stack

**Backend:** Python 3, Flask
**NLP / ML:** scikit-learn (`TfidfVectorizer`, `cosine_similarity`)
**LLM:** OpenRouter API, model `openai/gpt-4o-mini`
**API access:** `requests`, `python-dotenv`
**Frontend:** HTML5, CSS3, Vanilla JavaScript (no frameworks)

## 6. Architecture

```
User
  ↓
Web UI
  ↓
Flask API
  ↓
SupportAgent
  ↓
Hybrid FAQ Search
  ├── Keyword Search
  └── TF-IDF + Cosine Similarity
  ↓
Best FAQ + Confidence
  ↓
Confidence Check
  ├── Confident      → OpenRouter LLM → Natural Response
  └── Not Confident   → Fallback + Human Escalation
  ↓
Web UI
```

## 7. Project Structure

```
support-ai/
│
├── app.py               # Flask app: routes + integration of Tasks 1-4
├── faq.py                # Task 1: FAQ knowledge base + keyword search
├── llm_client.py          # Task 2: OpenRouter LLM client
├── faq_matcher.py         # Task 3: TF-IDF, cosine similarity, hybrid search
├── support_agent.py       # Task 4: conversation + confidence + escalation
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
│
├── templates/
│   └── index.html
│
└── static/
    ├── style.css
    └── script.js
```

## 8. Task 1 Implementation — `faq.py`

- `FAQS`: a list of 7 dictionaries, each with `id`, `category`,
  `question`, `answer`, and `keywords`.
- `search_by_keyword(faqs, query)`: splits the query into lowercase
  words and scores each FAQ by how many words match its keywords,
  question text, or category. Returns FAQs ranked by match count.
- `get_faq_by_id(faqs, faq_id)`: direct lookup by id.
- `get_faqs_by_category(faqs, category)`: case-insensitive category
  filter.

## 9. Task 2 Implementation — `llm_client.py`

- `LLMClient(api_key, model)`: thin wrapper around the OpenRouter
  `/chat/completions` endpoint.
- `generate(prompt, system_message, max_tokens)`: sends the request with
  proper headers (`Authorization: Bearer <key>`, JSON content type),
  handles HTTP errors, connection errors, timeouts, and malformed
  responses, and returns only the assistant's text.
- `generate_faq_response(user_question, faq_entry)`: builds a strict
  system prompt ("You are SupportAI...") that forces the model to answer
  **only** from the supplied FAQ, never invent details, and say clearly
  when the FAQ is insufficient.

## 10. Task 3 Implementation — `faq_matcher.py`

- `FAQMatcher(faqs)`: builds a TF-IDF corpus from each FAQ's question
  text plus its joined keywords, and fits a `TfidfVectorizer` over it.
- `match(query, top_k=3)`: transforms the query with the same
  vectorizer, computes cosine similarity against every FAQ, and returns
  the top-k `(faq, score)` pairs, rounded to 4 decimals.
- `best_match(query, threshold=0.15)`: returns the top match only if its
  score clears the threshold, otherwise `None`.
- `explain_match(query)`: human-readable ranked explanation of the top 3
  matches, useful for demonstrations.
- `hybrid_search(faqs, query, top_k=3)`: merges Task 1's
  `search_by_keyword()` (base score `0.5`) with Task 3's TF-IDF scores,
  keeping the higher score per FAQ, sorted descending.

## 11. Task 4 Implementation — `support_agent.py`

- `ConversationTurn`: a `@dataclass` recording `role`, `content`,
  `faq_id`, and `confidence` for each turn.
- `SupportAgent(faqs, llm_client, confidence_threshold=0.15)`:
  - `handle_message(user_message)`: records the user turn, runs
    `hybrid_search()`, picks the best FAQ, and either calls
    `llm_client.generate_faq_response()` (confident case) or returns the
    fallback message (low-confidence case). Tracks a consecutive
    low-confidence streak and flags when escalation should be suggested
    (after 3 in a row).
  - `escalate(reason)`: generates a mock `TICKET-XXXXX` id and a
    demo escalation message.
  - `get_conversation_summary()`: returns the full history as plain
    dictionaries.
  - `reset()`: clears history, escalation status, and the streak.

## 12. Installation Instructions

```bash
git clone <your-repo-url>
cd support-ai
python -m venv venv
source venv/bin/activate     # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## 13. Environment Variable Setup

1. Copy the example file:
   ```bash
   cp .env.example .env
   ```
2. Open `.env` and add your OpenRouter API key:
   ```
   OPENROUTER_API_KEY=your_actual_key_here
   ```
3. Never commit `.env` — it is already listed in `.gitignore`.

## 14. How to Run

```bash
python app.py
```

Then open your browser to:

```
http://127.0.0.1:5000
```

## 15. Example Questions

- "How do I reset my password?"
- "I forgot my login credentials." (paraphrase, matched via TF-IDF)
- "Can I get my money back?"
- "How long will my package take to arrive?"
- "What are your office hours in Tokyo?" (outside knowledge base →
  fallback + escalation offer)

## 16. Expected Results

| Input | Matched FAQ | Behavior |
|---|---|---|
| "How do I reset my password?" | faq-001 | High confidence, LLM-grounded response |
| "I forgot my login credentials." | faq-001 | TF-IDF catches the paraphrase |
| "Can I get my money back?" | faq-002 | Refund policy FAQ |
| "How long will my package take to arrive?" | faq-007 | Shipping FAQ |
| "What are your office hours in Tokyo?" | none | Fallback response, no hallucination, escalation offered |
| Click "Escalate to Human" | — | Mock `TICKET-XXXXX`, 4-business-hour estimate |

## 17. Screenshots

_Add screenshots of the chat UI, a confident FAQ response, the fallback
response, and the escalation modal here._

## 18. Limitations

- The FAQ knowledge base is small (7 entries) and stored in-memory —
  restarting the server resets it (not the conversation, which is also
  in-memory per process).
- A single global `SupportAgent` is shared across all browser sessions
  in this demo (no per-user sessions or persistent storage).
- Escalation produces a **mock** ticket only; no real ticketing system
  is integrated.
- TF-IDF is a bag-of-words technique and does not capture deep semantic
  meaning the way modern embedding models can.

## 19. Future Improvements

- Add per-user session support (e.g., Flask sessions) so multiple users
  don't share one conversation.
- Persist FAQs and conversation history in a real database.
- Replace TF-IDF with sentence-embedding similarity for deeper semantic
  matching.
- Integrate a real ticketing system (e.g., Zendesk, Freshdesk) for
  escalation.
- Add authentication and rate limiting for production use.

---

### Note on Escalation

The escalation system in this project (`SupportAgent.escalate()`)
generates a **mock ticket ID** (`TICKET-XXXXX`) purely for demonstration
purposes. No real support ticket is created and no real support team is
notified.
