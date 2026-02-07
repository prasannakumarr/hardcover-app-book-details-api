#!/usr/bin/env python3
"""Search for books via the Hardcover.app GraphQL API by title or ISBN."""

import os
import re
import sys
import textwrap

import requests
from dotenv import load_dotenv

API_URL = "https://api.hardcover.app/v1/graphql"

SEARCH_QUERY = """
query SearchBooks($term: String!) {
  search(query: $term, query_type: "books", per_page: 5, page: 1) {
    results
  }
}
"""

ISBN_QUERY_13 = """
query SearchByISBN($isbn: String!) {
  editions(where: {isbn_13: {_eq: $isbn}}) {
    id
    title
    edition_format
    pages
    release_date
    isbn_10
    isbn_13
    book {
      title
      subtitle
      description
      release_date
      slug
      cached_contributors
    }
  }
}
"""

ISBN_QUERY_10 = """
query SearchByISBN($isbn: String!) {
  editions(where: {isbn_10: {_eq: $isbn}}) {
    id
    title
    edition_format
    pages
    release_date
    isbn_10
    isbn_13
    book {
      title
      subtitle
      description
      release_date
      slug
      cached_contributors
    }
  }
}
"""


def get_headers(token: str) -> dict:
    return {
        "Content-Type": "application/json",
        "authorization": token,
    }


def run_query(token: str, query: str, variables: dict) -> dict:
    resp = requests.post(
        API_URL,
        json={"query": query, "variables": variables},
        headers=get_headers(token),
        timeout=30,
    )
    resp.raise_for_status()
    data = resp.json()
    if "errors" in data:
        raise RuntimeError(f"GraphQL errors: {data['errors']}")
    return data["data"]


def is_isbn(term: str) -> bool:
    stripped = term.replace("-", "").replace(" ", "")
    return bool(re.fullmatch(r"\d{10}|\d{13}", stripped))


def normalize_isbn(term: str) -> str:
    return term.replace("-", "").replace(" ", "")


def search_by_title(token: str, term: str):
    data = run_query(token, SEARCH_QUERY, {"term": term})
    results = data.get("search", {}).get("results", {})
    hits = results.get("hits", []) if isinstance(results, dict) else []
    if not hits:
        print("No results found.")
        return

    for i, hit in enumerate(hits):
        if i > 0:
            print("-" * 60)
        doc = hit.get("document", {})
        print_search_result(doc)


def search_by_isbn(token: str, isbn: str):
    query = ISBN_QUERY_13 if len(isbn) == 13 else ISBN_QUERY_10
    data = run_query(token, query, {"isbn": isbn})
    editions = data.get("editions", [])
    if not editions:
        print("No editions found for that ISBN.")
        return

    for i, edition in enumerate(editions):
        if i > 0:
            print("-" * 60)
        print_edition(edition)


def print_search_result(doc: dict):
    title = doc.get("title", "Unknown")
    subtitle = doc.get("subtitle")
    if subtitle:
        title += f" — {subtitle}"
    print(f"\n  Title:       {title}")

    authors = doc.get("author_names") or []
    if authors:
        print(f"  Author(s):   {', '.join(authors)}")

    desc = doc.get("description", "")
    if desc:
        desc = re.sub(r"<[^>]+>", "", desc)
        if len(desc) > 300:
            desc = desc[:297] + "..."
        wrapped = textwrap.fill(desc, width=70, initial_indent="               ", subsequent_indent="               ").lstrip()
        print(f"  Description: {wrapped}")

    if doc.get("release_year"):
        print(f"  Released:    {doc.get('release_date') or doc['release_year']}")
    if doc.get("pages"):
        print(f"  Pages:       {doc['pages']}")
    if doc.get("rating"):
        count = doc.get("ratings_count", 0)
        print(f"  Rating:      {doc['rating']:.2f} ({count} ratings)")

    isbns = doc.get("isbns") or []
    if isbns:
        print(f"  ISBN(s):     {', '.join(isbns[:3])}")

    genres = doc.get("genres") or []
    if genres:
        print(f"  Genres:      {', '.join(genres[:10])}")

    tags = doc.get("tags") or []
    if tags:
        print(f"  Tags:        {', '.join(tags[:10])}")

    if doc.get("slug"):
        print(f"  URL:         https://hardcover.app/books/{doc['slug']}")
    print()


def print_edition(edition: dict):
    book = edition.get("book") or {}
    title = book.get("title") or edition.get("title", "Unknown")
    subtitle = book.get("subtitle")
    if subtitle:
        title += f" — {subtitle}"
    print(f"\n  Title:       {title}")

    contributors = book.get("cached_contributors") or []
    if contributors:
        authors = [c.get("author", {}).get("name", "") for c in contributors if isinstance(c, dict)]
        authors = [a for a in authors if a]
        if authors:
            print(f"  Author(s):   {', '.join(authors)}")

    desc = book.get("description", "")
    if desc:
        desc = re.sub(r"<[^>]+>", "", desc)
        if len(desc) > 300:
            desc = desc[:297] + "..."
        wrapped = textwrap.fill(desc, width=70, initial_indent="               ", subsequent_indent="               ").lstrip()
        print(f"  Description: {wrapped}")

    if book.get("release_date"):
        print(f"  Released:    {book['release_date']}")
    if edition.get("pages"):
        print(f"  Pages:       {edition['pages']}")
    if edition.get("edition_format"):
        print(f"  Format:      {edition['edition_format']}")

    isbn13 = edition.get("isbn_13")
    isbn10 = edition.get("isbn_10")
    if isbn13:
        print(f"  ISBN-13:     {isbn13}")
    if isbn10:
        print(f"  ISBN-10:     {isbn10}")

    if book.get("slug"):
        print(f"  URL:         https://hardcover.app/books/{book['slug']}")
    print()


def main():
    load_dotenv()
    token = os.environ.get("HARDCOVER_API_TOKEN")
    if not token:
        print("Error: Set the HARDCOVER_API_TOKEN environment variable.", file=sys.stderr)
        sys.exit(1)

    try:
        term = input("Enter a book title or ISBN: ").strip()
    except (EOFError, KeyboardInterrupt):
        print()
        sys.exit(0)

    if not term:
        print("No search term provided.")
        sys.exit(1)

    isbn = normalize_isbn(term)
    if is_isbn(term):
        print(f"\nSearching by ISBN: {isbn} ...")
        search_by_isbn(token, isbn)
    else:
        print(f"\nSearching by title: {term} ...")
        search_by_title(token, term)


if __name__ == "__main__":
    main()
