
import re
from urllib.parse import urlparse

from .models import Document
from .web_search import search_web


# ==========================================
# 1. IDENTIFY REQUIRED TOOLS
# ==========================================

def identify_tools(question):

    question_lower = question.lower()

    tools = []

    knowledge_keywords = [
        "technova", "policy", "leave", "salary",
        "attendance", "working hours", "benefits",
        "rules", "documents", "according to", "internal",
    ]

    web_keywords = [
        "latest", "current", "recent", "today",
        "news", "trends", "industry", "market",
        "outside", "internet", "web", "standard",
        "standards", "practices", "benchmark",
    ]

    if any(word in question_lower for word in knowledge_keywords):
        tools.append("knowledge_base")

    if any(word in question_lower for word in web_keywords):
        tools.append("web_search")

    # Calculator detection
    calculator_intent = [
        "calculate", "compute", "what is the sum",
        "add", "subtract", "multiply", "divide",
        "find the average", "calculate the average",
        "percentage of",
    ]

    has_calculator_intent = any(
        phrase in question_lower
        for phrase in calculator_intent
    )

    has_math_expression = bool(
        re.search(
            r"\d+(?:\.\d+)?\s*[\+\*/×÷]\s*\d+(?:\.\d+)?"
            r"|\d+(?:\.\d+)?\s*-\s*\d+(?:\.\d+)?",
            question
        )
    )

    if has_calculator_intent or has_math_expression:
        tools.append("calculator")

    # Avoid unnecessary knowledge-base searches
    # when the question is a self-contained calculation.
    if "calculator" in tools:

        knowledge_specific_words = [
            "technova", "policy", "leave", "salary",
            "attendance", "working hours", "benefits",
            "according to", "internal", "document",
            "documents",
        ]

        needs_knowledge = any(
            word in question_lower
            for word in knowledge_specific_words
        )

        if not needs_knowledge:
            tools = [
                tool for tool in tools
                if tool != "knowledge_base"
            ]

    # Comparison detection
    comparison_words = ["compare", "comparison", "versus", "vs"]

    is_comparison = any(
        re.search(
            r"\b" + re.escape(word) + r"\b",
            question_lower
        )
        for word in comparison_words
    )

    if is_comparison:

        if "knowledge_base" not in tools:
            tools.append("knowledge_base")

        if "web_search" not in tools:
            tools.append("web_search")

    if not tools:
        tools.append("knowledge_base")

    return tools


# ==========================================
# 2. EXTRACT KEYWORDS
# ==========================================

def extract_keywords(text):

    stop_words = {
        "the", "and", "for", "are", "was", "were",
        "what", "when", "where", "which", "who",
        "how", "does", "did", "can", "could",
        "would", "should", "will", "with", "from",
        "that", "this", "have", "has", "had",
        "about", "into", "their", "there", "them",
        "then", "than", "also", "give", "show",
        "tell", "please", "explain", "describe",
        "according", "information", "document",
        "documents", "using", "used", "its", "our",
        "your", "they", "these", "those", "such",
        "some", "any", "all", "compare",
        "comparison", "versus", "current",
        "industry", "practices", "standard",
        "standards", "benchmark", "technova",
        "clearly", "identify", "similarities",
        "differences", "areas", "insufficient",
        "analyze", "analysis", "source", "sources",
    }

    words = re.findall(
        r"\b[a-zA-Z0-9]+\b",
        text.lower().replace("-", " ")
    )

    return {
        word
        for word in words
        if len(word) > 2 and word not in stop_words
    }


# ==========================================
# 3. FIND RELEVANT DOCUMENT PARAGRAPHS
# ==========================================

def find_relevant_paragraphs(question, content):

    question_keywords = extract_keywords(question)

    paragraphs = re.split(r"\n+", content)

    relevant_indices = set()

    for index, paragraph in enumerate(paragraphs):

        paragraph_words = set(
            re.findall(
                r"\b[a-zA-Z0-9]+\b",
                paragraph.lower()
            )
        )

        matched_words = question_keywords.intersection(
            paragraph_words
        )

        if matched_words:

            relevant_indices.add(index)

            for next_index in range(
                index + 1,
                min(index + 7, len(paragraphs))
            ):

                next_paragraph = paragraphs[next_index].strip()

                if re.match(r"^\d+\.", next_paragraph):
                    break

                if next_paragraph:
                    relevant_indices.add(next_index)

    return [
        paragraphs[index].strip()
        for index in sorted(relevant_indices)
        if paragraphs[index].strip()
    ]


# ==========================================
# 4. EXTRACT LEAVE NUMBERS FROM TEXT
# ==========================================

def extract_leave_figures(text):

    figures = {}

    # Annual / earned leave
    annual_patterns = [
        r"(\d+)\s+days?\s+of\s+(?:earned|annual|privilege)\s+leave",
        r"(?:earned|annual|privilege)\s+leave"
        r"\s*[:\-]?\s*(\d+)\s+days?",
    ]

    for pattern in annual_patterns:

        match = re.search(pattern, text, re.IGNORECASE)

        if match:
            figures["annual"] = int(match.group(1))
            break

    # Casual leave
    casual_patterns = [
        r"(\d+)\s+days?\s+of\s+casual\s+leave",
        r"casual\s+leave\s*[:\-]?\s*"
        r"(?:up\s+to\s+)?(\d+)\s+days?",
    ]

    for pattern in casual_patterns:

        match = re.search(pattern, text, re.IGNORECASE)

        if match:
            figures["casual"] = int(match.group(1))
            break

    # Sick leave
    sick_patterns = [
        r"(\d+)\s+days?\s+of\s+(?:paid\s+)?sick\s+leave",
        r"sick\s+leave\s*[:\-]?\s*"
        r"(?:up\s+to\s+)?(\d+)\s+days?",
    ]

    for pattern in sick_patterns:

        match = re.search(pattern, text, re.IGNORECASE)

        if match:
            figures["sick"] = int(match.group(1))
            break

    # Carry-forward
    carry_patterns = [
        r"(?:maximum|max\.?)\s+of\s+(\d+)\s+"
        r"(?:unused\s+)?(?:annual\s+)?leave\s+days?"
        r"\s+(?:may\s+be\s+)?carried\s+forward",

        r"(\d+)\s+(?:unused\s+)?(?:annual\s+)?leave\s+days?"
        r"\s+(?:may\s+be\s+)?carried\s+forward",

        r"(?:carry\s+forward|carried\s+forward)"
        r"\s+(?:limit\s+of\s+)?(\d+)\s+days?",
    ]

    for pattern in carry_patterns:

        match = re.search(pattern, text, re.IGNORECASE)

        if match:
            figures["carry_forward"] = int(match.group(1))
            break

    return figures


# ==========================================
# 5. DETECT OFFICIAL SOURCES
# ==========================================

def is_official_source(url):

    hostname = urlparse(url).hostname or ""

    hostname = hostname.lower().removeprefix("www.")

    official_domains = [
        "labour.gov.in",
        "indiacode.nic.in",
        "egazette.nic.in",
        "kerala.gov.in",
    ]

    return any(
        hostname == domain
        or hostname.endswith("." + domain)
        for domain in official_domains
    )


# ==========================================
# 6. FORMAT NUMERICAL COMPARISON
# ==========================================

def compare_leave_values(
    leave_name,
    company_value,
    external_value,
    external_source_type
):

    if external_value is None:

        return (
            f"TechNova provides {company_value} days of "
            f"{leave_name}. The retrieved external information "
            f"does not provide a usable numerical figure "
            f"for comparison."
        )

    difference = company_value - external_value

    if external_source_type == "official":

        source_note = (
            "The figure appears in an official government-domain "
            "result, but the applicable legal provision still "
            "needs to be checked."
        )

    else:

        source_note = (
            "The figure appears in a non-government search result "
            "and requires verification against the applicable legislation."
        )

    if difference > 0:

        comparison = (
            f"TechNova provides {difference} more days than "
            f"the retrieved external figure."
        )

    elif difference < 0:

        comparison = (
            f"TechNova provides {abs(difference)} fewer days than "
            f"the retrieved external figure."
        )

    else:

        comparison = (
            "TechNova and the retrieved external figure have "
            "the same number of days."
        )

    return (
        f"TechNova provides {company_value} days of {leave_name}. "
        f"The retrieved external figure is {external_value} days. "
        f"{comparison} {source_note}"
    )


# ==========================================
# 7. NATURAL-LANGUAGE CALCULATOR
# ==========================================

def format_indian_number(number):

    number = str(number)

    if "." in number:
        integer_part, decimal_part = number.split(".")
    else:
        integer_part = number
        decimal_part = ""

    if len(integer_part) > 3:

        last_three = integer_part[-3:]
        remaining = integer_part[:-3]

        groups = []

        while len(remaining) > 2:
            groups.insert(0, remaining[-2:])
            remaining = remaining[:-2]

        if remaining:
            groups.insert(0, remaining)

        integer_part = ",".join(groups) + "," + last_three

    if decimal_part:
        return integer_part + "." + decimal_part

    return integer_part


def calculate_question(question):

    question_lower = question.lower()

    # First check for a direct mathematical expression.
    expression_match = re.search(
        r"(-?\d[\d,]*(?:\.\d+)?)\s*"
        r"([\+\-\*/×÷])\s*"
        r"(-?\d[\d,]*(?:\.\d+)?)",
        question
    )

    if expression_match:

        num1 = float(expression_match.group(1).replace(",", ""))
        operator = expression_match.group(2)
        num2 = float(expression_match.group(3).replace(",", ""))

    else:

        # Extract numbers from natural-language questions.
        number_matches = re.findall(
            r"(?<![A-Za-z])(?:₹\s*)?(\d[\d,]*(?:\.\d+)?)",
            question
        )

        numbers = [
            float(number.replace(",", ""))
            for number in number_matches
        ]

        if len(numbers) < 2:
            return None

        num1 = numbers[0]
        num2 = numbers[1]

        # Identify the requested operation.
        if any(word in question_lower for word in [
            "subtract", "difference", "less than"
        ]):
            operator = "-"

        elif any(word in question_lower for word in [
            "divide", "divided by"
        ]):
            operator = "/"

        elif any(word in question_lower for word in [
            "average", "mean"
        ]):
            operator = "average"

        elif any(word in question_lower for word in [
            "add", "sum", "plus", "combined"
        ]):
            operator = "+"

        elif any(word in question_lower for word in [
            "multiply", "times", "each", "every",
            "per", "expenditure", "total cost"
        ]):
            operator = "*"

        else:
            return None

    # Perform calculation.
    if operator == "+":
        result = num1 + num2

    elif operator == "-":
        result = num1 - num2

    elif operator in ["*", "×"]:
        result = num1 * num2

    elif operator == "/":
        if num2 == 0:
            return "Cannot divide by zero"

        result = num1 / num2

    elif operator == "÷":
        if num2 == 0:
            return "Cannot divide by zero"

        result = num1 / num2

    elif operator == "average":
        result = (num1 + num2) / 2

    else:
        return None

    if isinstance(result, float) and result.is_integer():
        result = int(result)

    return result


# ==========================================
# 8. GENERATE FINAL ANSWER
# ==========================================

def generate_answer(question, results, selected_tools):

    question_lower = question.lower()

    is_comparison = any(
        re.search(
            r"\b" + re.escape(word) + r"\b",
            question_lower
        )
        for word in ["compare", "comparison", "versus", "vs"]
    )

    comparison_location = (
        "Kerala"
        if re.search(r"\bkerala\b", question_lower)
        else "India"
    )

    knowledge_results = results.get("knowledge_base", [])
    web_results = results.get("web_search", [])

    # ======================================
    # COMPARISON RESPONSE
    # ======================================

    if is_comparison:

        answer_parts = []

        policy_text = " ".join(
            paragraph
            for document in knowledge_results
            for paragraph in document.get("matched_content", [])
        )

        # 1. Company policy
        answer_parts.append("## 1. TechNova Company Policy")

        if knowledge_results:

            for document in knowledge_results:

                answer_parts.append(
                    f"\n**Source: {document.get('title', 'Unknown document')}**"
                )

                for paragraph in document.get("matched_content", []):

                    answer_parts.append(f"- {paragraph}")

        else:

            answer_parts.append(
                "No matching company policy was found."
            )

        # 2. External findings
        answer_parts.append(
            "\n## 2. External Industry Findings"
        )

        if isinstance(web_results, list) and web_results:

            for item in web_results:

                title = item.get("title", "Untitled source")
                snippet = item.get("snippet", "")

                answer_parts.append(f"\n**{title}**")

                if snippet:
                    answer_parts.append(snippet)

                url = item.get("url", "")

                if url:
                    answer_parts.append(f"Source: {url}")

        else:

            answer_parts.append(
                "No external information was retrieved."
            )

        # 3. Company figures
        company_figures = extract_leave_figures(policy_text)

        print("\nCompany leave figures:", company_figures)

        # 4. External figures
        external_figures = {}
        external_figure_sources = {}

        for item in web_results:

            if not isinstance(item, dict):
                continue

            source_text = (
                item.get("title", "")
                + " "
                + item.get("snippet", "")
            )

            source_figures = extract_leave_figures(source_text)

            source_type = (
                "official"
                if is_official_source(item.get("url", ""))
                else "non-official"
            )

            for leave_type, value in source_figures.items():

                existing_type = external_figure_sources.get(
                    leave_type
                )

                if existing_type == "official":
                    continue

                if (
                    leave_type not in external_figures
                    or source_type == "official"
                ):

                    external_figures[leave_type] = value

                    external_figure_sources[leave_type] = source_type

        print("\nExternal leave figures:", external_figures)

        # 5. Generate comparison
        answer_parts.append("\n## 3. Comparison")

        leave_topics = [
            ("annual", "annual leave"),
            ("casual", "casual leave"),
            ("sick", "sick leave"),
            ("carry_forward", "annual leave carry-forward"),
        ]

        for leave_type, leave_name in leave_topics:

            company_value = company_figures.get(leave_type)
            external_value = external_figures.get(leave_type)

            answer_parts.append(
                f"\n**{leave_name.title()}**"
            )

            if company_value is None:

                answer_parts.append(
                    "The company policy does not provide a clearly "
                    "extractable numerical figure for this topic."
                )

                continue

            if external_value is None:

                answer_parts.append(
                    f"TechNova provides {company_value} days of "
                    f"{leave_name}. The retrieved external results "
                    f"do not provide a sufficiently clear numerical "
                    f"figure for comparison."
                )

                continue

            source_type = external_figure_sources.get(
                leave_type,
                "non-official"
            )

            answer_parts.append(
                compare_leave_values(
                    leave_name,
                    company_value,
                    external_value,
                    source_type
                )
            )

        # 6. Leave encashment
        answer_parts.append("\n**Leave encashment**")

        answer_parts.append(
            "The retrieved TechNova policy does not specify "
            "whether unused leave can be encashed. The external "
            "results must be checked against the applicable "
            "legislation before determining the legal entitlement."
        )

        # Leave management
        answer_parts.append("\n**Leave management**")

        if "attendance portal" in policy_text.lower():

            answer_parts.append(
                "TechNova requires employees to record attendance "
                "through its attendance portal and submit planned "
                "leave to their reporting manager in advance."
            )

        else:

            answer_parts.append(
                "The retrieved company policy does not provide "
                "enough detail about leave management."
            )

        # 7. Legal compliance
        answer_parts.append("\n**Legal compliance**")

        answer_parts.append(
            f"The comparison uses external search results relating "
            f"to {comparison_location}. A numerical difference alone "
            f"does not establish legal compliance. Applicability depends "
            f"on the relevant legislation, establishment type, employee "
            f"category, service conditions and any more favourable "
            f"contractual entitlement."
        )

        # 8. Conclusion
        answer_parts.append("\n## 4. Conclusion")

        if web_results:

            answer_parts.append(
                f"TechNova's leave policy has been compared with "
                f"the numerical information extracted from the "
                f"retrieved external sources for {comparison_location}. "
                f"Figures from non-government sources should be "
                f"verified against the original legislation. The "
                f"comparison is an initial research result and not "
                f"a legal compliance determination."
            )

        else:

            answer_parts.append(
                "The uploaded documents provide information about "
                "TechNova's policy, but no external information was "
                "retrieved. A reliable industry comparison cannot "
                "be completed."
            )

        answer_parts.append(
            "\n**Important:** TechNova is a fictional training "
            "company. This comparison is for software testing "
            "and is not a legal compliance determination."
        )

        return "\n\n".join(answer_parts)

    # ======================================
    # NORMAL INVESTIGATION RESPONSE
    # ======================================

    answer_parts = []

    # Knowledge base
    if "knowledge_base" in selected_tools:

        answer_parts.append("## Knowledge Base Results")

        if knowledge_results:

            for document in knowledge_results:

                title = document.get(
                    "title",
                    "Unknown document"
                )

                answer_parts.append(
                    f"\n**Source: {title}**"
                )

                matched_content = document.get(
                    "matched_content",
                    []
                )

                if not matched_content:

                    matched_content = document.get(
                        "content",
                        []
                    )

                if matched_content:

                    for paragraph in matched_content:

                        paragraph = paragraph.strip()

                        if paragraph:
                            answer_parts.append(paragraph)

                else:

                    answer_parts.append(
                        "No relevant content was extracted from this document."
                    )

        else:

            answer_parts.append(
                "I could not find relevant information in the knowledge base."
            )

    # Calculator
    if "calculator" in selected_tools:

        calculator_result = results.get("calculator")

        answer_parts.append("\n## Calculator Result")

        if (
            isinstance(calculator_result, (int, float))
            and any(word in question_lower for word in [
                "₹", "rupees", "rs.", "expenditure",
                "allowance", "cost"
            ])
        ):
            formatted_result = (
                "₹" + format_indian_number(calculator_result)
            )
        else:
            formatted_result = calculator_result

        if calculator_result is not None:

            answer_parts.append(
                f"**Result: {formatted_result}**"
            )

        else:

            answer_parts.append(
                "No calculation result is available."
            )

    # Web search
    if "web_search" in selected_tools:

        answer_parts.append("\n## Web Search Results")

        if isinstance(web_results, list) and web_results:

            for item in web_results:

                title = item.get(
                    "title",
                    "Untitled"
                )

                snippet = item.get(
                    "snippet",
                    ""
                )

                url = item.get(
                    "url",
                    ""
                )

                answer_parts.append(f"\n**{title}**")

                if snippet:
                    answer_parts.append(snippet)

                if url:
                    answer_parts.append(f"Source: {url}")

        else:

            answer_parts.append(
                "No relevant web results were found."
            )

    return "\n\n".join(answer_parts)


# ==========================================
# 9. EXECUTE SELECTED TOOLS
# ==========================================

def execute_tools(question):

    selected_tools = identify_tools(question)

    results = {}

    # --------------------------------------
    # KNOWLEDGE BASE
    # --------------------------------------

    if "knowledge_base" in selected_tools:

        documents = Document.objects.all()

        question_keywords = extract_keywords(question)

        knowledge_results = []

        seen_titles = set()

        specific_keywords = {
            "annual",
            "casual",
            "sick",
            "leave",
            "salary",
            "attendance",
            "working",
            "hours",
            "allowance",
            "benefits",
            "carry",
            "forward",
            "encashment",
            "approval",
            "medical",
            "employee",
            "employees",
            "policy",
        }

        for document in documents:

            if document.title.strip().lower() == "ai smart investigator":
                continue

            normalized_title = document.title.strip().lower()

            if normalized_title in seen_titles:
                continue

            document_text = document.extracted_text or ""

            if not document_text.strip():
                continue

            relevant_paragraphs = find_relevant_paragraphs(
                question,
                document_text
            )

            if not relevant_paragraphs:
                continue

            document_words = set(
                re.findall(
                    r"\b[a-zA-Z0-9]+\b",
                    document_text.lower()
                )
            )

            matched_keywords = question_keywords.intersection(
                document_words
            )

            specific_matches = matched_keywords.intersection(
                specific_keywords
            )

            if len(specific_matches) < 2:
                continue

            seen_titles.add(normalized_title)

            knowledge_results.append({

                "title": document.title,

                "document": document.title,

                "matched_content": relevant_paragraphs,

                "content": relevant_paragraphs,

            })

        results["knowledge_base"] = knowledge_results

    # --------------------------------------
    # CALCULATOR
    # --------------------------------------

    if "calculator" in selected_tools:

        try:

            result = calculate_question(question)

            if result is None:

                results["calculator"] = (
                    "No valid mathematical expression found."
                )

            else:

                results["calculator"] = result

        except Exception as error:

            print("Calculator error:", error)

            results["calculator"] = str(error)

    # --------------------------------------
    # WEB SEARCH
    # --------------------------------------

    if "web_search" in selected_tools:

        try:

            web_results = search_web(question)

            results["web_search"] = web_results

        except Exception as error:

            print("Web search error:", error)

            results["web_search"] = []

    # --------------------------------------
    # FINAL RESPONSE
    # --------------------------------------

    answer = generate_answer(
        question,
        results,
        selected_tools
    )

    return {

        "question": question,

        "selected_tools": selected_tools,

        "answer": answer,

        "results": results,

    }
