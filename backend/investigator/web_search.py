
import re
from urllib.parse import urlparse

from ddgs import DDGS


# ==========================================
# 1. PREPARE SEARCH QUERIES
# ==========================================

def prepare_search_queries(query):

    query_lower = query.lower()

    is_comparison = any(
        re.search(
            r"\b" + re.escape(word) + r"\b",
            query_lower
        )
        for word in ["compare", "comparison", "versus", "vs"]
    )

    is_hr_topic = any(
        word in query_lower
        for word in [
            "policy",
            "leave",
            "employee",
            "hr",
            "salary",
            "working hours",
            "attendance",
            "benefits"
        ]
    )

    is_kerala = bool(
        re.search(r"\bkerala\b", query_lower)
    )

    is_india = bool(
        re.search(r"\bindia\b", query_lower)
    )

    # Kerala-specific HR and employment law searches
    if is_comparison and is_hr_topic and is_kerala:

        return [
            "Kerala Shops and Commercial Establishments Act leave annual leave official",

            "Kerala Shops and Commercial Establishments Rules leave holidays official",

            "Kerala Labour Department employee leave entitlement official",

            "Kerala earned leave casual leave sick leave employment legislation",

            "Kerala employee leave carry forward encashment labour law official"
        ]

    # India-wide HR and employment law searches
    if is_comparison and is_hr_topic and is_india:

        return [
            "India employee annual earned leave entitlement labour law official",

            "India casual leave sick leave entitlement state Shops Establishments Act",

            "India earned leave carry forward encashment OSH Code official",

            "India employee leave management approval HR best practices",

            "India leave policy legal compliance Ministry of Labour government"
        ]

    # General HR comparison without a specified location
    if is_comparison and is_hr_topic:

        return [
            "India employee leave policy employment law official",

            "India annual casual sick leave entitlement labour law",

            "India employee leave carry forward encashment rules",

            "Employee leave management HR industry best practices",

            "India workplace leave policy legal compliance"
        ]

    # General search for other topics
    cleaned_query = re.sub(
        r"\btechnova\b",
        "",
        query,
        flags=re.IGNORECASE
    )

    cleaned_query = re.sub(
        r"\s+",
        " ",
        cleaned_query
    ).strip()

    cleaned_query = cleaned_query[:180].strip()

    return [
        cleaned_query,
        cleaned_query + " industry best practices",
        cleaned_query + " official reliable sources"
    ]


# ==========================================
# 2. CHECK OFFICIAL GOVERNMENT SOURCES
# ==========================================

def is_official_source(item):

    hostname = urlparse(
        item["url"]
    ).hostname or ""

    hostname = hostname.lower().removeprefix("www.")

    official_domains = [
        "labour.gov.in",
        "indiacode.nic.in",
        "egazette.nic.in",
        "kerala.gov.in"
    ]

    return any(
        hostname == domain
        or hostname.endswith("." + domain)
        for domain in official_domains
    )


# ==========================================
# 3. SEARCH RELEVANCE
# ==========================================

def get_source_priority(item):

    title = item["title"].lower()
    snippet = item["snippet"].lower()

    relevant_terms = [
        "leave",
        "employment",
        "employee",
        "labour",
        "labor",
        "shops and establishments",
        "earned leave",
        "casual leave",
        "sick leave",
        "carry forward",
        "encashment"
    ]

    relevance_score = sum(
        1
        for term in relevant_terms
        if term in title or term in snippet
    )

    official_score = 1 if is_official_source(item) else 0

    return (
        official_score,
        relevance_score
    )


# ==========================================
# 4. SEARCH THE WEB
# ==========================================

def search_web(query, max_results=5):

    if not query or not query.strip():

        raise ValueError(
            "Search query cannot be empty."
        )

    search_queries = prepare_search_queries(query)

    print("\nGenerated search queries:")

    for search_query in search_queries:
        print("-", search_query)

    search_engines = [
        "bing",
        "brave"
    ]

    formatted_results = []
    seen_urls = set()

    candidate_limit = max_results * 3

    for search_query in search_queries:

        for engine in search_engines:

            try:

                print(
                    f"\nSearching with {engine}: {search_query}"
                )

                with DDGS(timeout=15) as ddgs:

                    results = list(
                        ddgs.text(
                            search_query,
                            max_results=max_results,
                            backend=engine
                        )
                    )

                print(
                    f"{engine} returned {len(results)} results."
                )

                for result in results:

                    url = result.get(
                        "href",
                        ""
                    ).strip()

                    if not url:
                        continue

                    normalized_url = url.lower().rstrip("/")

                    if normalized_url in seen_urls:
                        continue

                    seen_urls.add(normalized_url)

                    formatted_results.append({

                        "title": result.get(
                            "title",
                            ""
                        ),

                        "url": url,

                        "snippet": result.get(
                            "body",
                            ""
                        )

                    })

                    if len(formatted_results) >= candidate_limit:
                        break

                if len(formatted_results) >= candidate_limit:
                    break

            except Exception as error:

                print(
                    f"{engine} search failed: {error}"
                )

                continue

        if len(formatted_results) >= candidate_limit:
            break

    # Prioritize official and relevant sources
    formatted_results.sort(
        key=get_source_priority,
        reverse=True
    )

    final_results = formatted_results[:max_results]

    print(
        f"\nTotal unique results: {len(final_results)}"
    )

    return final_results
