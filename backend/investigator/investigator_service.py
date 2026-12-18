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
        "internal", "technova","terms","conditions"
    ]
    calculation_keywords = [
        "calculate", "how much", "total",
        "multiply", "divide", "plus","calc","mul","sub","add","sum","how many",
        "minus", "compare"
    ]
    web_keywords = [
        "latest", "current", "recent",
        "trends", "news", "today",
        "internet", "web"
    ]
    if any(word in question for word in knowledge_keywords):
        tools.append("knowledge_base")
    math_pattern = r'\d+(?:\.\d+)?\s*[\+\-\*/%]\s*\d+(?:\.\d+)?'

    if (any(word in question for word in calculation_keywords)
    or re.search(math_pattern, question)):
        tools.append("calculator")
    # if any(word in question for word in calculation_keywords):
    #     tools.append("calculator")
    if any(word in question for word in web_keywords):
        tools.append("web_search")
    return tools
def execute_tools(question):
    selected_tools = identify_tools(question)
    results = {}
    # Knowledge Base
    if "knowledge_base" in selected_tools:
        keywords = question.lower().split()
        documents = Document.objects.all()
        matched_documents = []
        for document in documents:
            content = document.extracted_text or ""
            if any(word in content.lower() for word in keywords):
                matched_documents.append({
                    "title": document.title,
                    "content": content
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