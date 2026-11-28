"""
Task 3: Intelligent FAQ Matching (TF-IDF + Cosine Similarity + Hybrid Search)
------------------------------------------------------------------------------
This module builds on Task 1's keyword search by adding a smarter,
similarity-based retrieval method using TF-IDF vectorization and cosine
similarity. It then combines both approaches into a single hybrid search.

Why TF-IDF?
    Keyword search only works if the user's exact words appear in the FAQ.
    TF-IDF represents each FAQ (and the query) as a weighted vector of
    words, so paraphrased questions ("I forgot my login credentials") can
    still be matched to the right FAQ ("How do I reset my password?").

Why cosine similarity?
    Cosine similarity measures how similar the *direction* of two vectors
    is, which works well for comparing TF-IDF vectors of different
    documents regardless of their length.

Why hybrid search?
    Keyword matching is precise but brittle. TF-IDF is fuzzier but can
    miss exact-term boosts. Combining both gives more robust FAQ
    retrieval than either technique alone.
"""

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from faq import search_by_keyword


class FAQMatcher:
    """
    Wraps a TF-IDF vectorizer trained over the FAQ knowledge base, so
    arbitrary user queries can be compared against FAQs using cosine
    similarity.
    """

    def __init__(self, faqs):
        """
        Build the TF-IDF corpus from the FAQ knowledge base.

        The corpus text for each FAQ combines its question text with its
        keyword list, so both the natural phrasing and the curated
        keywords contribute to the vector representation.

        Args:
            faqs (list[dict]): the FAQ knowledge base.
        """
        self.faqs = faqs

        # Build one "document" per FAQ: question text + joined keywords.
        self.corpus = [
            f"{faq['question']} {' '.join(faq['keywords'])}" for faq in faqs
        ]

        # Fit the vectorizer on the FAQ corpus and store the resulting
        # document-term matrix for reuse in every query.
        # English stop words (e.g. "what", "your", "is", "do") are removed
        # so that generic words don't cause unrelated FAQs to appear
        # similar just because they share common filler words.
        self.vectorizer = TfidfVectorizer(stop_words="english")
        self.faq_vectors = self.vectorizer.fit_transform(self.corpus)

    def match(self, query, top_k=3):
        """
        Find the top-k FAQs most similar to the query using TF-IDF +
        cosine similarity.

        Args:
            query (str): the user's raw question.
            top_k (int): number of top results to return.

        Returns:
            list[tuple[dict, float]]: (faq_dict, similarity_score) pairs,
            sorted by descending similarity score, scores rounded to 4
            decimal places.
        """
        if not query or not query.strip():
            return []

        # Transform the query using the SAME fitted vectorizer so it
        # lives in the same vector space as the FAQ corpus.
        query_vector = self.vectorizer.transform([query])

        # Compute cosine similarity between the query and every FAQ.
        similarities = cosine_similarity(query_vector, self.faq_vectors)[0]

        # Pair each FAQ with its similarity score.
        scored = list(zip(self.faqs, similarities))

        # Sort by similarity score, descending.
        scored.sort(key=lambda pair: pair[1], reverse=True)

        # Return the top_k results with rounded scores.
        return [(faq, round(float(score), 4)) for faq, score in scored[:top_k]]

    def best_match(self, query, threshold=0.15):
        """
        Return the single best-matching FAQ, only if its similarity score
        meets the given confidence threshold.

        Args:
            query (str): the user's raw question.
            threshold (float): minimum cosine similarity required.

        Returns:
            tuple[dict, float] | None: (faq, score) if confident enough,
            otherwise None.
        """
        results = self.match(query, top_k=1)
        if not results:
            return None

        faq, score = results[0]
        if score >= threshold:
            return faq, score
        return None

    def explain_match(self, query):
        """
        Produce a human-readable explanation of the top 3 matching FAQs
        for a given query, useful for debugging and demonstrations.

        Args:
            query (str): the user's raw question.

        Returns:
            str: multi-line explanation, e.g.:
                1. [0.8234] How do I reset my password?
                2. [0.2145] How do I change my email?
                3. [0.1034] How do I delete my account?
        """
        results = self.match(query, top_k=3)
        if not results:
            return "No matching FAQs found."

        lines = []
        for rank, (faq, score) in enumerate(results, start=1):
            lines.append(f"{rank}. [{score:.4f}] {faq['question']}")
        return "\n".join(lines)


def hybrid_search(faqs, query, top_k=3):
    """
    Combine Task 1's keyword search with Task 3's TF-IDF matching into a
    single ranked result set.

    Scoring rules:
        - Any FAQ returned by keyword search receives a base score of 0.5.
        - Every FAQ also receives its TF-IDF cosine similarity score.
        - If a FAQ appears in both result sets, the HIGHER of the two
          scores is kept (duplicates are merged, not summed).
        - Results are sorted by score, descending.

    Args:
        faqs (list[dict]): the FAQ knowledge base.
        query (str): the user's raw question.
        top_k (int): number of top results to return.

    Returns:
        list[tuple[dict, float]]: (faq_dict, score) pairs, sorted
        descending by score.
    """
    # This module intentionally reuses Task 1's search_by_keyword() and
    # builds a fresh FAQMatcher for the TF-IDF portion, rather than
    # reimplementing either technique from scratch.
    keyword_results = search_by_keyword(faqs, query)
    matcher = FAQMatcher(faqs)
    tfidf_results = matcher.match(query, top_k=len(faqs))

    # Use FAQ id as the key to merge scores across both result sets.
    combined_scores = {}

    for faq in keyword_results:
        combined_scores[faq["id"]] = (faq, 0.5)

    for faq, score in tfidf_results:
        if faq["id"] in combined_scores:
            existing_faq, existing_score = combined_scores[faq["id"]]
            combined_scores[faq["id"]] = (existing_faq, max(existing_score, score))
        else:
            combined_scores[faq["id"]] = (faq, score)

    # Sort merged results by score, descending.
    merged = list(combined_scores.values())
    merged.sort(key=lambda pair: pair[1], reverse=True)

    return merged[:top_k]
