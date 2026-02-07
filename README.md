# Hardcover Book Search

A command-line tool to search for books using the [Hardcover.app](https://hardcover.app) GraphQL API. Search by title or ISBN.

## Setup

1. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

2. Get an API token from [hardcover.app/account/api](https://hardcover.app/account/api).

3. Create a `.env` file (see `.env.example`):

   ```
   HARDCOVER_API_TOKEN=your-token-here
   ```

## Usage

```bash
python book_search.py
```

Enter a book title (e.g. "Dune") or an ISBN (e.g. "9780441013593") when prompted.

### Title search

Returns up to 5 matching books with title, author, description, rating, genres, and a link to the Hardcover page.

### ISBN search

Looks up the exact edition by ISBN-10 or ISBN-13 and returns edition details (format, pages, publisher) along with the book info.
