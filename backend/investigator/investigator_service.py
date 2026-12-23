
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
        "technova",
        "company",
        "employee",
        "employees",
        "policy",
        "leave",
        "salary",
        "attendance",
        "working hours",
        "benefits",
        "rules",
        "documents",
        "according to",
        "internal",
    ]

    web_keywords = [
        "latest",
        "current",
        "recent",
        "today",
        "news",
        "trends",
        "industry",
        "market",
        "outside",
        "internet",
        "web",
        "standard",
        "standards",
        "practices",
        "benchmark",
    ]

    if any(word in question_lower for word in knowledge_keywords):
        tools.append("knowledge_base")

    if any(word in question_lower for word in web_keywords):
        tools.append("web_search")

    # Calculator detection
    calculator_intent = [
        "calculate",
        "compute",
        "what is the sum",
        "add",
        "subtract",
        "multiply",
        "divide",
        "find the average",
        "calculate the average",
        "percentage of",
    ]

    has_calculator_intent = any(
        phrase in question_lower
        for phrase in calculator_intent
    )

    has_math_expression = bool(
        re.search(
            r"\d+(?:\.\d+)?\s*[\+\*/]\s*\d+(?:\.\d+)?"
            r"|\d+(?:\.\d+)?\s*-\s*\d+(?:\.\d+)?",
            question
        )
    )

    if has_calculator_intent or has_math_expression:
        tools.append("calculator")

    # Comparison detection
    comparison_words = [
        "compare",
        "comparison",
        "versus",
        "vs",
    ]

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

    keywords = {
        word
        for word in words
        if len(word) > 2 and word not in stop_words
    }

    return keywords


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

    # --------------------------------------
    # Annual / earned leave
    # --------------------------------------

    annual_patterns = [
        r"(\d+)\s+days?\s+of\s+(?:earned|annual|privilege)\s+leave",

        r"(?:earned|annual|privilege)\s+leave"
        r"\s*[:\-]?\s*(\d+)\s+days?",
    ]

    for pattern in annual_patterns:

        match = re.search(
            pattern,
            text,
            re.IGNORECASE
        )

        if match:
            figures["annual"] = int(match.group(1))
            break

    # --------------------------------------
    # Casual leave
    # --------------------------------------

    casual_patterns = [
        r"(\d+)\s+days?\s+of\s+casual\s+leave",

        r"casual\s+leave\s*[:\-]?\s*"
        r"(?:up\s+to\s+)?(\d+)\s+days?",
    ]

    for pattern in casual_patterns:

        match = re.search(
            pattern,
            text,
            re.IGNORECASE
        )

        if match:
            figures["casual"] = int(match.group(1))
            break

    # --------------------------------------
    # Sick leave
    # --------------------------------------

    sick_patterns = [
        r"(\d+)\s+days?\s+of\s+(?:paid\s+)?sick\s+leave",

        r"sick\s+leave\s*[:\-]?\s*"
        r"(?:up\s+to\s+)?(\d+)\s+days?",
    ]

    for pattern in sick_patterns:

        match = re.search(
            pattern,
            text,
            re.IGNORECASE
        )

        if match:
            figures["sick"] = int(match.group(1))
            break

    # --------------------------------------
    # Carry-forward
    # --------------------------------------
    # Important:
    # Match the number directly associated with
    # the carry-forward statement.
    #
    # This prevents the number from the next
    # numbered paragraph being extracted.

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

        match = re.search(
            pattern,
            text,
            re.IGNORECASE
        )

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
# 7. GENERATE FINAL ANSWER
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

        # ----------------------------------
        # 1. COMPANY POLICY
        # ----------------------------------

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

        # ----------------------------------
        # 2. EXTERNAL INDUSTRY FINDINGS
        # ----------------------------------

        answer_parts.append(
            "\n## 2. External Industry Findings"
        )

        if isinstance(web_results, list) and web_results:

            for item in web_results:

                title = item.get(
                    "title",
                    "Untitled source"
                )

                snippet = item.get("snippet", "")

                answer_parts.append(
                    f"\n**{title}**"
                )

                if snippet:
                    answer_parts.append(snippet)

                url = item.get("url", "")

                if url:
                    answer_parts.append(
                        f"Source: {url}"
                    )

        else:

            answer_parts.append(
                "No external information was retrieved."
            )

        # ----------------------------------
        # 3. EXTRACT COMPANY FIGURES
        # ----------------------------------

        company_figures = extract_leave_figures(
            policy_text
        )

        print("\nCompany leave figures:", company_figures)

        # ----------------------------------
        # 4. EXTRACT EXTERNAL FIGURES
        # ----------------------------------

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

            source_figures = extract_leave_figures(
                source_text
            )

            source_type = (
                "official"
                if is_official_source(item.get("url", ""))
                else "non-official"
            )

            for leave_type, value in source_figures.items():

                existing_type = external_figure_sources.get(
                    leave_type
                )

                # Do not replace an official figure
                # with a non-official figure.

                if existing_type == "official":
                    continue

                if (
                    leave_type not in external_figures
                    or source_type == "official"
                ):

                    external_figures[leave_type] = value

                    external_figure_sources[leave_type] = source_type

        print("\nExternal leave figures:", external_figures)

        # ----------------------------------
        # 5. GENERATE COMPARISON
        # ----------------------------------

        answer_parts.append("\n## 3. Comparison")

        leave_topics = [
            ("annual", "annual leave"),
            ("casual", "casual leave"),
            ("sick", "sick leave"),
            ("carry_forward", "annual leave carry-forward"),
        ]

        for leave_type, leave_name in leave_topics:

            company_value = company_figures.get(
                leave_type
            )

            external_value = external_figures.get(
                leave_type
            )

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

        # ----------------------------------
        # 6. ENCASHMENT AND MANAGEMENT
        # ----------------------------------

        answer_parts.append("\n**Leave encashment**")

        answer_parts.append(
            "The retrieved TechNova policy does not specify "
            "whether unused leave can be encashed. The external "
            "results must be checked against the applicable "
            "legislation before determining the legal entitlement."
        )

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

        # ----------------------------------
        # 7. LEGAL COMPLIANCE
        # ----------------------------------

        answer_parts.append("\n**Legal compliance**")

        answer_parts.append(
            f"The comparison uses external search results relating "
            f"to {comparison_location}. A numerical difference alone "
            f"does not establish legal compliance. Applicability depends "
            f"on the relevant legislation, establishment type, employee "
            f"category, service conditions and any more favourable "
            f"contractual entitlement."
        )

        # ----------------------------------
        # 8. CONCLUSION
        # ----------------------------------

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

        if knowledge_results:

            answer_parts.append(
                "I found relevant information in the knowledge base."
            )

        else:

            answer_parts.append(
                "I could not find relevant information in the knowledge base."
            )

    # Calculator
    if "calculator" in selected_tools:

        calculator_result = results.get("calculator")

        if calculator_result is not None:

            answer_parts.append(
                f"Calculation result: {calculator_result}"
            )

    # Web search
    if "web_search" in selected_tools:

        if isinstance(web_results, list) and web_results:

            answer_parts.append(
                "I also found additional information from web search."
            )

        else:

            answer_parts.append(
                "No relevant web results were found."
            )

    return "\n\n".join(answer_parts)


# ==========================================
# 8. EXECUTE SELECTED TOOLS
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

            # Ignore project-description document
            if document.title.strip().lower() == "ai smart investigator":
                continue

            normalized_title = document.title.strip().lower()

            # Prevent duplicate documents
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

            # Require at least two meaningful topic matches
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

            expression_match = re.search(
                r"(-?\d+(?:\.\d+)?)\s*([\+\-\*/])\s*(-?\d+(?:\.\d+)?)",
                question
            )

            if expression_match:

                num1 = float(
                    expression_match.group(1)
                )

                operator = expression_match.group(2)

                num2 = float(
                    expression_match.group(3)
                )

                if operator == "+":

                    result = num1 + num2

                elif operator == "-":

                    result = num1 - num2

                elif operator == "*":

                    result = num1 * num2

                elif operator == "/":

                    if num2 == 0:

                        result = "Cannot divide by zero"

                    else:

                        result = num1 / num2

                if isinstance(result, float) and result.is_integer():

                    result = int(result)

                results["calculator"] = result

            else:

                results["calculator"] = (
                    "No valid mathematical expression found."
                )

        except Exception as error:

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
