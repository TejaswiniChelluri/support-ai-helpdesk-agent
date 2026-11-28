"""
Task 2: OpenRouter LLM Integration
------------------------------------
This module wraps calls to the OpenRouter chat completions API
(https://openrouter.ai/api/v1/chat/completions) so the rest of the
application never has to deal with HTTP details directly.

Key design goal: the LLM must be *grounded* in the retrieved FAQ answer.
It is explicitly instructed not to invent information, so the system
demonstrates retrieval-augmented generation rather than free-form chat.
"""

import requests


OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"

# System prompt enforced for every FAQ-grounded response.
SUPPORT_SYSTEM_PROMPT = """You are SupportAI, a friendly and professional customer support assistant.

Follow these rules strictly:
1. Answer ONLY using the supplied FAQ information below.
2. Do not invent information that is not present in the FAQ.
3. Do not assume missing information.
4. Keep your response under 150 words.
5. Rephrase the official FAQ answer naturally and warmly, do not just copy it word-for-word.
6. If the FAQ does not contain enough information to fully answer the user's question,
   clearly state that the available FAQ information is insufficient.
7. Do not create policies, prices, dates, instructions, or details that are not in the FAQ.
"""


class LLMClient:
    """
    A small client for calling the OpenRouter chat completions endpoint.
    """

    def __init__(self, api_key, model="openai/gpt-4o-mini"):
        """
        Args:
            api_key (str): OpenRouter API key. Must be loaded from an
                environment variable by the caller -- never hardcode it.
            model (str): the OpenRouter model identifier to use.
        """
        self.api_key = api_key
        self.model = model

    def generate(self, prompt, system_message=None, max_tokens=512):
        """
        Send a prompt to the OpenRouter chat completions API and return
        the assistant's text response.

        Args:
            prompt (str): the user-role message content.
            system_message (str | None): optional system-role instruction.
            max_tokens (int): maximum tokens for the completion.

        Returns:
            str: the assistant's text reply.

        Raises:
            RuntimeError: if the API key is missing, the request fails,
                or the response is malformed. The message is safe to show
                to a user (no sensitive details are leaked).
        """
        if not self.api_key:
            raise RuntimeError(
                "OpenRouter API key is missing. Please set OPENROUTER_API_KEY "
                "in your application environment."
            )

        messages = []
        if system_message:
            messages.append({"role": "system", "content": system_message})
        messages.append({"role": "user", "content": prompt})

        payload = {
            "model": self.model,
            "messages": messages,
            "max_tokens": max_tokens,
        }

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        try:
            response = requests.post(
                OPENROUTER_URL, headers=headers, json=payload, timeout=30
            )
        except requests.exceptions.ConnectionError as exc:
            raise RuntimeError(
                "Could not connect to the OpenRouter API. Please check your "
                "internet connection."
            ) from exc
        except requests.exceptions.Timeout as exc:
            raise RuntimeError(
                "The request to the OpenRouter API timed out. Please try again."
            ) from exc
        except requests.exceptions.RequestException as exc:
            raise RuntimeError(f"An unexpected network error occurred. Please try again later.") from exc

        # Handle non-200 HTTP responses clearly.
        if response.status_code != 200:
            raise RuntimeError(
                f"OpenRouter API returned an error (status {response.status_code}). "
                "Please verify your API key and try again."
            )

        try:
            data = response.json()
            assistant_text = data["choices"][0]["message"]["content"]
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise RuntimeError(
                "Received an unexpected response format from the OpenRouter API."
            ) from exc

        return assistant_text.strip()

    def generate_faq_response(self, user_question, faq_entry):
        """
        Generate a natural-language support response grounded strictly in
        a single retrieved FAQ entry.

        Args:
            user_question (str): the raw question the user asked.
            faq_entry (dict): the matched FAQ dictionary (must contain
                'question' and 'answer' keys).

        Returns:
            str: a friendly, FAQ-grounded response from the LLM.
        """
        user_prompt = (
            f"FAQ Question: {faq_entry['question']}\n"
            f"Official FAQ Answer: {faq_entry['answer']}\n\n"
            f"User Question: {user_question}\n\n"
            "Using ONLY the official FAQ answer above, write a natural, "
            "friendly support response to the user's question."
        )

        return self.generate(
            prompt=user_prompt,
            system_message=SUPPORT_SYSTEM_PROMPT,
            max_tokens=250,
        )
