
from flask import Flask, render_template, request, jsonify
from nltk.stem import PorterStemmer
from collections import Counter
import math
import json
import re

app = Flask(__name__)

stemmer = PorterStemmer()

# Stop words
STOP_WORDS = {
    "a", "an", "the", "is", "are", "am", "was", "were", "what", "which",
    "who", "whom", "where", "when", "why", "how", "do", "does", "did",
    "can", "could", "would", "should", "i", "you", "we", "they", "he",
    "she", "it", "my", "your", "our", "their", "to", "of", "in", "on",
    "for", "with", "and", "or", "please", "tell", "me", "about"
}


# 1. Text preprocessing
def preprocess(text):

    tokens = re.findall(r"[a-zA-Z0-9]+", text.lower())

    cleaned = [
        stemmer.stem(token)
        for token in tokens
        if token not in STOP_WORDS
    ]

    return " ".join(cleaned)


# 2. Load FAQ dataset
def load_faqs():

    with open("faq_data.json", "r", encoding="utf-8") as file:
        return json.load(file)


faqs = load_faqs()

questions = [item["question"] for item in faqs]

processed_questions = [
    preprocess(question)
    for question in questions
]


# 3. Generate unigrams and bigrams
def terms(text):

    words = text.split()

    unigrams = words

    bigrams = [
        words[i] + " " + words[i + 1]
        for i in range(len(words) - 1)
    ]

    return unigrams + bigrams


# 4. Calculate TF-IDF
faq_terms = [
    Counter(terms(question))
    for question in processed_questions
]

document_frequency = Counter(
    term
    for document in faq_terms
    for term in document
)

total_documents = len(faq_terms)

idf = {
    term: math.log(
        (1 + total_documents) / (1 + frequency)
    ) + 1

    for term, frequency in document_frequency.items()
}


# 5. Create normalized TF-IDF vectors
def tfidf_vector(term_counts):

    vector = {
        term: count * idf[term]
        for term, count in term_counts.items()
        if term in idf
    }

    magnitude = math.sqrt(
        sum(weight ** 2 for weight in vector.values())
    )

    if magnitude > 0:

        vector = {
            term: weight / magnitude
            for term, weight in vector.items()
        }

    return vector


faq_vectors = [
    tfidf_vector(document)
    for document in faq_terms
]


# 6. Home page
@app.route("/")
def home():

    return render_template("index.html")


# 7. Match user question with FAQs
@app.route("/ask", methods=["POST"])
def ask():

    payload = request.get_json(silent=True) or {}

    user_question = (
        payload.get("question") or ""
    ).strip()

    if not user_question:

        return jsonify({
            "answer": "Please type a question first.",
            "confidence": 0
        })

    # Preprocess user question
    processed_input = preprocess(user_question)

    if not processed_input:

        return jsonify({
            "answer": "Please enter a meaningful question.",
            "confidence": 0
        })

    # Convert user question into TF-IDF vector
    user_vector = tfidf_vector(
        Counter(terms(processed_input))
    )

    # Calculate cosine similarity
    scores = [
        sum(
            weight * document.get(term, 0)
            for term, weight in user_vector.items()
        )
        for document in faq_vectors
    ]

    # FIX: Find index of maximum similarity score
    best_index = max(
        range(len(scores)),
        key=lambda i: scores[i]
    )

    best_score = float(scores[best_index])

    # 8. Apply similarity threshold
    if best_score < 0.12:

        answer = (
            "Sorry, I couldn't find a relevant FAQ. "
            "Try asking about Python, programming, Git, "
            "databases, or web development."
        )

        matched_question = None

    else:

        answer = faqs[best_index]["answer"]

        matched_question = faqs[best_index]["question"]

    # 9. Return chatbot response
    return jsonify({

        "answer": answer,

        "matched_question": matched_question,

        "confidence": round(best_score * 100, 1)

    })


# 10. FAQ suggestions
@app.route("/suggestions")
def suggestions():

    return jsonify([
        item["question"]
        for item in faqs[:5]
    ])


# 11. Run Flask application
if __name__ == "__main__":

    app.run(debug=True)
