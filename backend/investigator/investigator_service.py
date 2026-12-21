
import re

from .models import Document
from .calculator import calculate
from .web_search import search_web


def identify_tools(question):
    question = question.lower()
    tools = []

    knowledge_keywords = [
        "policy", "leave", "employee",
        "company", "document", "allowance",
        "internal", "technova", "terms",
        "conditions"
    ]

    calculation_keywords = [
        "calculate", "how much", "total",
        "multiply", "divide", "plus",
        "calc", "mul", "sub", "add",
        "sum", "how many", "minus", "compare"
    ]

    web_keywords = [
        "latest", "current", "recent",
        "trends", "news", "today",
        "internet", "web"
    ]

    if any(word in question for word in knowledge_keywords):
        tools.append("knowledge_base")

    math_pattern = r'\d+(?:\.\d+)?\s*[\+\-\*/%]\s*\d+(?:\.\d+)?'

    if (
        any(word in question for word in calculation_keywords)
        or re.search(math_pattern, question)
    ):
        tools.append("calculator")

    if any(word in question for word in web_keywords):
        tools.append("web_search")

    return tools


def find_relevant_paragraphs(question, content):
    # Remove common words that do not help identify the topic
    stop_words = {
        "what", "is", "are", "the", "a", "an",
        "of", "in", "on", "to", "for", "and",
        "how", "does", "do", "can", "i", "me",
        "my", "about", "tell", "explain", "please",
        "which", "who", "when", "where", "this",
        "that", "with", "from", "it","technova"
    }

    question_words = set(re.findall(r'\b\w+\b', question.lower()))

    keywords = {
        word for word in question_words
        if word not in stop_words and len(word) > 2
    }

    if not keywords:
        return []

 # Split document content using newline characters
    paragraphs = re.split(r'\n+', content)

    matched_paragraphs = []

    for paragraph in paragraphs:
        paragraph = paragraph.strip()

        if not paragraph:
            continue

        paragraph_words = set(
            re.findall(r'\b\w+\b', paragraph.lower())
        )

        matched_words = keywords.intersection(paragraph_words)

        if len(matched_words) >= 2:
            matched_paragraphs.append({
        "content": paragraph,
        "score": len(matched_words)
    })

    # Show the most relevant paragraphs first
    matched_paragraphs.sort(
        key=lambda item: item["score"],
        reverse=True
    )

    return matched_paragraphs[:5]


def execute_tools(question):
    selected_tools = identify_tools(question)
    results = {}

    # Knowledge Base
    if "knowledge_base" in selected_tools:
        documents = Document.objects.all()
        matched_documents = []

        for document in documents:
            content = document.extracted_text or ""

            relevant_paragraphs = find_relevant_paragraphs(
                question,
                content
            )

            if relevant_paragraphs:
                matched_documents.append({
                    "title": document.title,
                    "matched_content": [
                        item["content"]
                        for item in relevant_paragraphs
                    ]
                })

        results["knowledge_base"] = matched_documents

    # Calculator
    if "calculator" in selected_tools:
        expression = re.search(
            r'\d+(?:\.\d+)?\s*[\+\-\*/%]\s*\d+(?:\.\d+)?',
            question
        )

        if expression:
            results["calculator"] = calculate(expression.group())
        else:
            results["calculator"] = "No mathematical expression found."

    # Web Search
    if "web_search" in selected_tools:
        results["web_search"] = search_web(question)

    return {
        "question": question,
        "selected_tools": selected_tools,
        "results": results
    }
