# Ideas

- Year in review ("wrapped"): books read, films watched, hours of TV, top genres, best-rated. The backend's `/api/dashboard` already computes this-year counts but no page shows them since the home page was removed.
- "New season available" badge on series, from TMDB.
- Ordered to-read / to-watch queue (drag to rank) so "what next?" is already answered.
- Tags and custom shelves ("Comfort rewatch", "Christmas"…), and loan tracking (lent to whom, since when) on owned items.
- "What should I watch tonight?" picker: filter by runtime, genre and owned, then pick at random from the watchlist.
- Where to watch: streaming availability per country from TMDB (JustWatch data, must be credited).
- Watch-together log: who you watched something with.
- Per-session rating/notes on re-reads (for now rating and notes are per entry).
- ISBN barcode scan on mobile (PWA).
- Import from Goodreads / Letterboxd / TV Time CSV exports.
- Collections and sagas: book series and film franchises in reading/watching order.
- Google Books as a fallback when Open Library has no result or cover (needs an API key).
- Public share links for a list (under `/api/public/`).
- Bring `auth-service`, `pokemon_cards` and `workout` up to Angular 22 so the frontends share one version again.
- More bilingual catalog data: French genre names (TMDB `fr-FR` genres), French posters for French viewers, a "French title" field on the manual add form, and French book descriptions where a source has them (Google Books would).
