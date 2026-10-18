# Features

Every page is behind the login guard (skipped on localhost, where `requireAuth` is false).

Visual style: the same light look as the sibling `pokemon_cards` app: white surfaces with thin borders and soft shadows on a pale grey ground, Inter text, and one brand colour (indigo `#4f46e5`, where `pokemon_cards` uses red). Posters and progress rings keep a per-item hue. Shared tokens and building blocks (`.poster`, `.ring`, `.chip`, `.btn`, `.field`) live in `frontend/src/styles.scss`. The header is fixed at the top like `pokemon_cards`': brand on the left, then Library / Add links with an underline on the active one, then an apps grid icon that goes back to auth-service's app list. On phones the links fold behind a menu button and the apps icon stays visible. Icons are inline SVGs (no emoji). The browser tab shows the Media icon (a book with a filmstrip on indigo, `public/favicon.svg`). Every screen has the TMDB credit ("This product uses the TMDB API but is not endorsed or certified by TMDB") and an Open Library credit in the footer. Tables and rules are in `data-model.md`.

## Language (English / French)
- The whole UI (labels, statuses, buttons, messages, dates, page titles, the TMDB credit) follows your account's language preference from `auth-service`, like `pokemon_cards`. It's read once at startup from `GET /api/users/me`. There's no language setting in this app.
- French for `fr` / `fr-*` accounts; English otherwise, including accounts with no preference. In dev the account language is `DEV_USER_LANGUAGE` (default `fr`).
- **Titles and synopses** show in your language: French viewers see the French title and synopsis when one is known, otherwise the default (English) one. The detail page lists the other-language and original titles under the title when they differ.
- Library text search matches both the English and the French title, and "sort by title" uses the title you see.
- Search results on the Add page are in your language: TMDB returns localized titles, and for books Open Library's edition in your language is used when there is one.
- Genres, creators and error messages coming from the server stay as the source gives them (genres are English).

## Library of books, films and series
One personal library holding all three types. Every entry has a status (**Want**, **In progress**, **Done**, **Dropped**) and zero or more owned formats (paperback, hardcover, ebook, audiobook, DVD, Blu-ray, 4K Blu-ray, digital). No formats = not owned. The format chips offered depend on the type: books get paperback / hardcover / ebook / audiobook; films and series get DVD / Blu-ray / 4K Blu-ray / digital. Books don't track page counts or page progress. Status wording follows the type: "Want to read / Reading / Read" for books and "Want to watch / Watching / Watched" for films and series.

## Add (`/add`)
- Pick a type (Book / Film / Series) and search a title. Results come from **TMDB** (films, series; first 10 results) or **Open Library** (books; first 20) and show a thumbnail, title, year and creator (author, director or series creator).
- Tapping a result opens a confirm panel: initial status (**Want** by default, **Reading/Watching** or **Read/Watched**) and owned formats, then **Add to library**. Adding fills in the title in English and French (when the source has a French one), original title, year, creators, genres, synopsis (English and French for films and series), runtime (films), ISBN (books) and episode counts per season (series), caches the cover, and opens the new entry's page.
- Results already in your library carry an "In library →" badge and open the existing entry. Adding the same item twice (e.g. from two tabs) also returns the existing entry.
- **Add it by hand** (manual fallback, pre-filled with the search text): type, title (required), creators, year, comma-separated genres, plus the same status and format choices. The cover is the generated hue placeholder.
- If TMDB or Open Library fails, the error is shown and nothing is added.

## Library (`/library`)
The app's landing page: `/` redirects here.
Poster grid, with each poster's status (or "S1 · E3" for series in progress), rating, an owned dot and a quick action. Controls:
- type chips (All / Books / Films / Series), plus status, owned / not owned, genre (from the genres in your library) and sort selects;
- a text search on the English and French titles, original title and creators (applied as you type);
- sorting: date added (default, newest first), title (A–Z, on the title shown in your language), year (newest first), rating (highest first), last finished (most recent first). Unset values sort last.

Filters live in the URL query (`?type=book&status=done`), so back/forward and shared links keep them.

## Item detail (`/library/:id`)
Cover (or placeholder), title in your language, the other-language and original titles when they differ, year, creators, runtime / number of seasons / ISBN, genre pills (linking to the library filtered by that genre) and synopsis (in your language when known), plus:
- status buttons by status: Want → **Start**, **Already read/watched** (finish directly), **Not for me** (drop); In progress → (**+1 episode** for series), **Finish**, **Drop**; Done → **Read again / Watch again**; Dropped → **Resume**, **Finish**. Refused transitions show the server's message;
- a 0.5–5 star rating with half stars. Tapping the current value or **Clear** unrates it;
- free-text notes, saved when the field loses focus;
- toggleable owned-format chips (saved immediately);
- for series: the current season and last episode watched, editable directly (saved on change). On the last known episode a hint suggests finishing, or moving to a new season by hand;
- **Reads / Watches** history: every session with editable start and finish dates (saved on change, delete with confirmation), newest first with the open one on top, and a form to add a past session. A finish date before the start date (checked in the page, so the message is in your language), or a second open session, is refused with a message;
- **Remove from library** (with confirmation): deletes the entry, its sessions, rating and notes.

## Quick progress updates
One tap on library cards:
- Want → **Start** (books: "Start reading"); Dropped → **Resume**;
- books and films in progress → **Finish**;
- series in progress → **+1 episode** (rolls to the next season's E1). After the last known episode it shows **Finish** instead;
- nothing for Done items.
