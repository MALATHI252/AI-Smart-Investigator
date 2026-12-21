
import re

from .models import Document
from .calculator import calculate
from .web_search import search_web


# 1. Identify which tools are required
def identify_tools(question):
    question = question.lower()
    tools = []

    knowledge_keywords = [
        "policy", "leave", "employee",
        "company", "document", "allowance",
        "internal", "technova", "terms",
        "conditions", "uploaded", "according to",
        "in the document", "company rules"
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
        "internet", "web", "online",
        "search", "look up", "find",
        "find online", "search online", "updates"
    ]

    if any(word in question for word in knowledge_keywords):
        tools.append("knowledge_base")

    math_pattern = (
        r'\d+(?:\.\d+)?\s*[\+\-\*/%]\s*\d+(?:\.\d+)?'
    )

    if (
        any(word in question for word in calculation_keywords)
        or re.search(math_pattern, question)
    ):
        tools.append("calculator")

    if any(word in question for word in web_keywords):
        tools.append("web_search")

    return tools


# 2. Find relevant paragraphs in uploaded documents
def find_relevant_paragraphs(question, content):

    stop_words = {
        "what", "is", "are", "the", "a", "an",
        "of", "in", "on", "to", "for", "and",
        "how", "does", "do", "can", "i", "me",
        "my", "about", "tell", "explain", "please",
        "which", "who", "when", "where", "this",
        "that", "with", "from", "it", "technova"
    }

    question_words = set(
        re.findall(r'\b\w+\b', question.lower())
    )

    keywords = {
        word for word in question_words
        if word not in stop_words and len(word) > 2
    }

    if not keywords:
        return []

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

        if matched_words:
            matched_paragraphs.append({
                "content": paragraph,
                "score": len(matched_words)
            })

    matched_paragraphs.sort(
        key=lambda item: item["score"],
        reverse=True
    )

    return matched_paragraphs[:5]


# 3. Generate a readable answer from the tool results
def generate_answer(question, selected_tools, results):

    answer_parts = []

    # Knowledge Base answer
    if "knowledge_base" in selected_tools:

        documents = results.get("knowledge_base", [])

        if documents:

            for document in documents:

                title = document["title"]
                paragraphs = document["matched_content"]

                if paragraphs:
                    answer_parts.append(
                        f"According to {title}:\n"
                        + "\n".join(
                            f"- {paragraph}"
                            for paragraph in paragraphs
                        )
                    )

        else:
            answer_parts.append(
                "I could not find relevant information "
                "in the uploaded documents."
            )

    # Calculator answer
    if "calculator" in selected_tools:

        calculation_result = results.get("calculator")

        if isinstance(calculation_result, dict):

            expression = calculation_result.get("expression")
            value = calculation_result.get("result")
            unit = calculation_result.get("unit", "")

            answer_parts.append(
                f"The calculation is {expression} = {value} {unit}."
            )

        elif isinstance(calculation_result, (int, float)):

            answer_parts.append(
                f"The calculation result is {calculation_result}."
            )

        else:
            answer_parts.append(
                str(calculation_result)
            )

    # Web Search answer
    if "web_search" in selected_tools:

        web_results = results.get("web_search", [])

        if isinstance(web_results, list) and web_results:

            answer_parts.append(
                f"I found {len(web_results)} relevant web search results. "
                "You can review their titles and links below."
            )

        else:
            answer_parts.append(
                "No relevant web search results were found."
            )

    if not answer_parts:
        return (
            "I could not identify a suitable tool for your question. "
            "Try asking about uploaded documents, calculations "
            "or current information."
        )

    return "\n\n".join(answer_parts)


# 4. Execute the selected tools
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

        # Case 1: Direct mathematical expression
        expression = re.search(
            r'\d+(?:\.\d+)?\s*[\+\-\*/%]\s*\d+(?:\.\d+)?',
            question
        )

        if expression:

            results["calculator"] = calculate(
                expression.group()
            )

        # Case 2: Calculate leave from Knowledge Base
        elif (
            "knowledge_base" in selected_tools
            and "total" in question.lower()
            and "leave" in question.lower()
        ):

            leave_values = {}

            for document in results.get("knowledge_base", []):

                for paragraph in document["matched_content"]:

                    match = re.search(
                        r'(annual|casual|sick)\s+leave\s*:\s*'
                        r'(\d+(?:\.\d+)?)\s*days?',
                        paragraph,
                        re.IGNORECASE
                    )

                    if match:

                        leave_type = match.group(1).lower()
                        days = float(match.group(2))

                        if days.is_integer():
                            days = int(days)

                        leave_values[leave_type] = days

            required_types = ["annual", "casual", "sick"]

            if all(
                leave_type in leave_values
                for leave_type in required_types
            ):

                expression = " + ".join(
                    str(leave_values[key])
                    for key in required_types
                )

                results["calculator"] = {
                    "expression": expression,
                    "result": calculate(expression),
                    "unit": "days"
                }

            else:

                results["calculator"] = (
                    "Unable to find all three leave entitlements "
                    "in the uploaded documents."
                )

        else:

            results["calculator"] = (
                "No mathematical expression found."
            )

    # Web Search
    if "web_search" in selected_tools:

        web_query = question

        if "and find" in question.lower():

            web_query = re.split(
                r'and find',
                question,
                maxsplit=1,
                flags=re.IGNORECASE
            )[1].strip()

        elif "and search" in question.lower():

            web_query = re.split(
                r'and search',
                question,
                maxsplit=1,
                flags=re.IGNORECASE
            )[1].strip()

        results["web_search"] = search_web(web_query)

    # Generate readable answer
    answer = generate_answer(
        question,
        selected_tools,
        results
    )

    return {
        "question": question,
        "selected_tools": selected_tools,
        "answer": answer,
        "results": results
    }
