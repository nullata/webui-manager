## [1.3.3] - 2026-12-21

### Added
- **"Show labels on card buttons" setting.** Settings → Dashboard. Puts
  "Edit" / "Delete" text next to the icons on each service card's action
  buttons (icon-only since 1.3.1) and drops the hover tooltips that would
  only repeat it. Off by default. Backed by a new
  `app_setting.show_card_button_labels` column, added by the existing
  startup auto-migration.

### Changed
- **Dependabot** now opens weekly PRs for the Python packages, the GitHub
  Actions and the Docker base image (`.github/dependabot.yml`), each gated
  by CI. Dependabot security alerts and security-fix PRs are enabled for
  the repository.

### Fixed
- **Login no longer redirects off-site through a crafted `?next=` link.**
  The old check only required a leading `/`, so `//evil.com` and
  `/\evil.com` (which browsers read as other sites) got through. Only
  same-site paths are honoured now; anything else goes to the dashboard.
  (PR #4 by josmerod)
- **The health check history popup shows stored error text as plain
  text** instead of inserting it as HTML. (PR #4)
- **Accessibility:** form labels are now tied to their fields on the login,
  setup, service, settings and environments pages, so clicking a label
  focuses its field and screen readers announce it; icon-only buttons and
  the search boxes have accessible names; and the "Last ran" line on
  Settings has readable contrast. (PR #4)
- **Dashboard cards no longer cut the service name and URL short while
  their Edit/Delete buttons are hidden.** The hidden buttons kept their
  width, which the new labelled buttons made obvious; they now take no
  space until they appear.

## [1.3.2] - 2026-12-21

### Added
- **"What's new" popup.** After an update, the first page you open once
  logged in shows that version's release notes, once. Closing it records the
  version in a new `app_setting.release_notes_seen_version` column (added by
  the existing startup auto-migration), so it stays away until the next
  version. The notes come from `RELEASE-NOTES.md`, which now ships in the
  Docker image along with `VERSION`, so it works offline. Logged-out pages
  never show it.
- **GitHub releases are created automatically.** Once the Docker image is
  pushed, the release workflow creates the GitHub release from this file's
  section for that version, plus the image tags and a compare link to the
  previous release. Re-runs and the weekly rebuild leave existing releases
  alone.

### Changed
- **Footer: the GitHub link and a new "What's new" button share one pill.**
  The button reopens the release notes at any time without marking them
  seen. Logged-out pages show just the GitHub link.

## [1.3.1] - 2026-12-20

### Changed
- **Dashboard service cards: icon-only Edit/Delete actions.** The two action
  buttons in a card's top-right corner now show the Font Awesome glyphs the
  Environments page already uses (`fa-pen-to-square` / `fa-trash`) instead of
  text labels. The old labels live on as hover tooltips ("Edit" / "Delete") and
  as aria-labels naming the service ("Edit Plex"), so nothing is lost for
  mouse or screen-reader users. Colors, the hover-reveal behaviour, and the
  delete confirmation wiring are unchanged; the buttons are compact icon
  squares (~37×30px) that stay phone-tappable.

## [1.3.0] - 2026-12-15

### Added
- **Background blur toggle.** The background image now renders as a fixed
  `.bg-layer` element instead of a body background, so it can be blurred
  without touching page content. A new "Blur background" setting in
  Settings applies a static 14px blur (with a 5% scale so the blur doesn't
  pull the edges in). `AppSetting.background_blur_enabled` is picked up by the
  existing startup auto-migration — no migration step needed.
- **Environments page search.** The redesigned page (see Changed) has a
  full-width filter bar (Ctrl+K, like the dashboard) that matches hosts and
  categories by name and description, with per-panel no-match notes.

### Changed
- **Environments page redesigned.** From a plain hosts/categories list to:
  a pinned search bar, sticky Hosts/Categories tabs parked under it
  (hash-synced `#hosts`/`#categories` so saves land in place), one add
  form in a modal with a Host/Category picker, per-row usage counts, and
  delete disabled in the UI for hosts that are still in use (the server's
  409 remains the real guard).
- **Dashboard search rework.** The host and category dropdowns are gone —
  the search term already matches host and category names. Old
  `?host_id=` / `?category_id=` bookmarks keep filtering (the live-search
  helper seeds its state from the URL), and **Escape** in the search field
  clears the term and those URL-seeded filters in place; the Reset button
  was removed. "Add Service" is now "+ New", sized to match the
  Environments page's New button.
- **Mobile pass.**
  - The search bar and environments tabs now pin directly under the header
    at every width: the header height is measured in JS and published as
    `--pin-top` (previously a hardcoded offset only applied at ≥640px, so
    on phones panels scrolled away or pinned mid-air).
  - The dashboard search bar stays on one row on phones (the submit
    button is icon-only under `sm`), matching the Environments bar.
  - Bigger tap targets: nav links 36→40px, settings checkboxes 13→20px,
    dashboard Edit/Delete pills 26→34px.
- **Repo footer** link restyled as a rounded badge pill (GitHub icon +
  repo name), pinned to the page bottom.
- Background blur is a plain static toggle; the blur-in keyframes animation
  from the first iteration was dropped.

### Fixed
- **CI browser gate green again.** `ubuntu-latest` moved to Ubuntu 26.04,
  where Playwright 1.60 refuses to install chromium; the browser job now
  runs on a pinned `ubuntu-24.04` (both CI and the Docker release
  workflow). Several browser tests that had drifted were fixed along the
  way (a wrong dashboard URL, sticky-layout tests that needed a tall
  enough page to scroll, and a layout assertion still pinning the removed
  dropdown era).

## [1.2.1] - 2026-08-30

### Fixed
- **Background images uploaded on a Docker deployment no longer come back to
  a previous image after a rebuild.** Two compounding causes: `.dockerignore`
  used bare `*.jpg` / `*.png`, which under Docker's `filepath.Match` glob
  semantics only match the top level of the build context — so a
  `bg_image.jpg` sitting in `app/static/uploads/` on the build host was
  quietly baked into the image and shipped to every user of that image. And
  `docker-compose.yml` had no volume for `app/static/uploads/`, so any
  background a user uploaded on prod lived in the container's ephemeral
  filesystem and was wiped by the next `docker compose up --build`, leaving
  whatever was baked in as the visible image again. `.dockerignore` now uses
  recursive `**/*.jpg` / `**/*.png` globs and additionally excludes
  `app/static/uploads/` outright, and `docker-compose.yml` mounts a named
  `uploads` volume at `/app/app/static/uploads` so user uploads survive a
  rebuild.
- **A replaced background image no longer serves the previous one from the
  browser cache.** Uploads are always written as `bg_image.<ext>`, so the URL
  never changed when the pixels did and the browser kept showing the cached
  copy after a replace. Two things pinned it down: any leftover `bg_image.*`
  in the uploads directory is now swept on every upload and on clear, so
  uploading `.png` over an old `.jpg` doesn't leave a mismatched file behind
  that a stale DB row could point at (a real hazard when dev and prod share
  a database but keep per-host uploads); and the URL emitted in `base.html` /
  the settings preview now carries a `?v=<mtime>` cache-buster derived from
  the file on disk. The filename stored in the database stays stable, so
  shared-DB setups keep working; each host's browser just refetches the
  image the moment that host's file is replaced.

### Upgrading
- If you are on Docker and have a stale background image that keeps
  reappearing after this upgrade, the image files were baked into a previous
  build of the container. Rebuild locally (`docker compose up --build -d`)
  so the new `.dockerignore` takes effect, then, if you pulled the image
  from Docker Hub, also run `docker volume rm <project>_uploads` before
  bringing the stack up — the empty named volume will otherwise seed itself
  from whatever the old image had at `/app/app/static/uploads`.

## [1.2.0] - 2026-08-28

### Added
- **PostgreSQL backend.** `DB_TYPE=postgres` (or a
  `postgresql+psycopg://…` `DATABASE_URL`) runs the app on PostgreSQL 14+ with
  the same startup auto-migration as the other backends: missing tables and
  columns (with dialect-correct defaults — real booleans on Postgres),
  nullability changes, missing indexes and unique constraints. Column *type*
  changes are detected and logged but not applied automatically, since a wrong
  `ALTER COLUMN TYPE` would corrupt data. A `docker-compose.postgres.yml`
  override adds a managed `postgres:16` service without touching the default
  (MySQL) compose file.
- **Case-insensitive username matching.** PostgreSQL compares strings
  case-sensitively where MySQL's default collation does not, so login and the
  setup/`create-admin` duplicate checks now match usernames case-insensitively
  on every backend. Storage keeps the case you entered.
- **Opt-in PostgreSQL test path.** `pytest -m postgres` with
  `POSTGRES_TEST_URL=postgresql+psycopg://user:pass@host:5432/db` runs the
  schema, bootstrap, auto-migration and case-sensitivity tests against a real
  server; without the variable the tests skip and the default suite stays on
  SQLite.

### Changed
- **The PostgreSQL driver is now a dependency for every install.**
  `psycopg[binary]==3.3.4` is installed unconditionally so the `postgres`
  backend is available out of the box. Existing MySQL/SQLite installs that
  upgrade will pull it in too (a ~15 MB addition to the image) — the
  MySQL/SQLite code paths themselves are unchanged.

## [1.1.1] - 2026-08-22

### Fixed
- **The configured background image now renders on the error pages (404, 403,
  405, 500).** It was previously set only from blueprint-level `before_request`
  hooks, but the error handlers are app-level — a request that 404s never
  passes through a blueprint, so `g.app_settings` was unset and `base.html`
  skipped the background entirely. The settings load moved to a single
  app-level hook covering every request; the redundant per-blueprint hooks
  were removed, which also drops a duplicate settings query from each request.

## [1.1.0] - 2026-08-03

### Added
- **Live search on the dashboard.** A new Settings option (Dashboard → Live
  search, off by default) makes the search box filter the cards already on the
  page as you type, with no form submit, no page reload and no server
  round-trip. Host groups whose services all drop out are hidden along with
  them, the per-host count badges track what's actually visible, and a
  "N of M services" counter appears next to Reset while a filter is active. The
  host and category dropdowns filter live too, and combine with the search term.
  Matching deliberately mirrors the server-side query — a case-insensitive
  substring over name, URL, description, host name and category names — so the
  same term returns the same services whichever mode you're in. Backed by a new
  `app_setting.live_search_enabled` column, added automatically on startup by
  the existing auto-migration.
- **The active dashboard filter is now reflected in the URL** (live search
  only). Reloading the page, bookmarking it or sharing the link reopens the
  same view instead of dropping you back to the unfiltered dashboard.
- **Ctrl+K (Cmd+K on a Mac) jumps to the dashboard search** from anywhere on
  the page, selecting whatever is already typed so you can replace it straight
  away. A `Ctrl K` hint sits in the search box so the shortcut is discoverable;
  it's hidden on small screens. Escape clears the filter, and a second Escape
  leaves the field. Bound whether or not live search is on.
- **Copy a stored password without revealing it.** A copy button sits next to
  the eye toggle in the credentials panel and puts the password straight on the
  clipboard — the field stays masked throughout. Falls back to the legacy copy
  path on plain-HTTP origins, where `navigator.clipboard` doesn't exist, since
  that's how most of these dashboards are actually served.
- **Backup & Restore: export and import the catalog as JSON.** Settings now has
  a section that downloads every service, host and category as a JSON file, and
  imports one back. Stored favicons ride along (they're already self-contained
  `data:` URIs), so a restore looks right immediately. Import accepts either an
  export file or a bare list of services, creates any hosts and categories it
  doesn't find, and skips services whose URL already exists — so re-importing
  the same file changes nothing. Unusable rows are counted and reported rather
  than failing the whole import, and any imported service without a favicon has
  one fetched afterwards on a single background thread.

  Passwords are **excluded by default** and only included via an explicit
  checkbox, which writes them to the file in plain text: the stored ciphertext
  is bound to this install's key and would be unreadable anywhere else, so it's
  plaintext or nothing.
- **A test suite**, under `tests/` — the project previously had none. 103 tests
  covering dashboard search in both modes, the credentials endpoint, JSON
  export/import, startup auto-migration and the favicon backfill, plus browser
  tests driving live search, Ctrl+K and the credentials panel. Run with
  `pytest`, or `pytest -m "not browser"` for the API and database tests alone.
  Test-only dependencies live in `requirements-dev.txt`, so the Docker image is
  unaffected. See `tests/README.md`.

### Fixed
- **A stored password that can't be decrypted now says so.** `decrypt_secret`
  returns `None` on failure, so the credentials panel showed an empty password
  field that was indistinguishable from a service with no password saved. The
  panel now explains that the value couldn't be decrypted, names the usual
  cause (`SECRET_KEY` rotated without `APP_CREDENTIALS_KEY` set) and hides the
  reveal and copy buttons, which had nothing to act on. A service that simply
  has no stored password is still reported as exactly that, not as an error.

### Changed
- **A collapsed host group opens by itself when a search matches something
  inside it**, and goes back to however you left it once the filter is cleared —
  otherwise its matches would be hidden by the collapse. Deliberately collapsing
  a group in the middle of a search sticks, and isn't undone by the next
  keystroke.
- **With live search on, the dashboard route no longer filters server-side** and
  returns every service instead. Without this the browser would only ever hold
  the last server-filtered result set: after reloading a filtered URL, widening
  the search term would quietly return *fewer* services rather than more. The
  dashboard already rendered every service when unfiltered, so this doesn't
  change the worst-case query. With live search off, the server filters exactly
  as it did before.
- **The Search button is not rendered while live search is on**, since there is
  nothing left for it to submit; pressing Enter in the search box no longer
  reloads the page either. Reset stays, and clears the filter in place.

## [1.0.2] - 2026-07-22

### Added
- **"Clear history" button in the health check history modal.** Removes every
  stored check for that service after a confirmation prompt, then re-renders
  the modal in place. It clears the full stored history rather than only the
  24 hours on screen, so older rows don't reappear as the window moves
  forward. The service's current up/down status is left untouched and
  refreshes on the next worker pass.

### Fixed
- **Signing in no longer signs you out of other Flask apps on the same host.**
  The session cookie used Flask's generic default name, `session`. Cookies are
  scoped by host and path only — the port is ignored — so any other Flask app
  on the same hostname wrote to that same cookie, and each app then discarded
  the session it couldn't unsign with its own `SECRET_KEY`. The cookie is now
  named `webui_manager_session`, overridable via `SESSION_COOKIE_NAME` for
  anyone running several copies on one hostname. Upgrading invalidates
  existing WebUI Manager sessions once; log in again.

## [1.0.0] - 2026-07-16

### Added
- **SQLite backend.** Set `DB_TYPE=sqlite` to run fully self-contained without an
  external database; the file lives at `DB_PATH` (default:
  `data/webui_manager.sqlite`) and its directory is created automatically.
  `DATABASE_URL` still overrides everything, and engine options now follow the
  resolved URL rather than `DB_TYPE`, so a `DATABASE_URL` pointing at the other
  backend gets the correct connection settings.
- **Full schema auto-migration.** `AUTO_MIGRATE` (on by default) now syncs the
  live database against the model metadata on startup instead of applying a
  hand-maintained list of additive columns: missing columns (with sensible
  defaults), nullable changes, column type changes (e.g. widened VARCHARs),
  missing indexes and unique constraints, and MyISAM→InnoDB engine conversion.
  On SQLite only missing columns and indexes are applied (SQLite cannot MODIFY
  existing columns). Primary keys are never modified, and a failed statement is
  logged without blocking startup. The `migrations/` SQL scripts are now
  redundant and kept for reference only.

### Fixed
- **Logging in from a stale login page no longer fails with "Your session
  expired. Please try again."** A login page left open long enough could
  outlive the session its CSRF token was bound to (browser restart dropping
  the session cookie, the session being rotated in another tab), so the first
  submit bounced through the CSRF error handler and the user had to enter
  their credentials twice. The login and first-run setup forms now fetch a
  token bound to the current session (`GET /csrf-token`) right before
  submitting, so the first attempt succeeds. Without JavaScript the previous
  flash-and-redirect behavior still applies.

## [0.9.0] - 2026-07-03

### Added
- **Per-service "Exclude from health checks" toggle.** The create/edit service
  form now has a toggle (in the Availability Check section) that removes a service
  from the background checker entirely — useful for services that are
  intentionally shut down. Excluded services are skipped even when checks are
  explicitly requested, and their stale up/down dot is cleared from the dashboard.
  Backed by a new `web_ui.healthcheck_ignored` column.
- **Multiple email recipients.** The SMTP "To" field now accepts a comma-separated
  list of addresses; each is validated on save and every recipient receives the
  alert (both in the `To:` header and as individual envelope recipients).
- **Dashboard toggle for per-host service counts.** A new Settings option shows or
  hides the service-count badge next to each host group heading on the dashboard.
  Backed by a new `app_setting.show_host_service_counts` column.
- **Automatic additive migrations on startup.** The previously-unused
  `AUTO_MIGRATE` flag (on by default) is now wired up: additive columns that
  `db.create_all()` can't apply to an existing table are added automatically on
  boot, so upgrades no longer require running SQL by hand. The hand-written
  scripts in `migrations/` remain for anyone who sets `AUTO_MIGRATE=0`.
- **Repository footer** with the app icon, linking to the GitHub project, on every
  page.
- **SVG favicon** that stays crisp at browser-tab size, with the existing `.ico`
  as a fallback for older browsers.
- **Brand wordmark** on the login and first-run setup screens.
- New migration scripts: `migrations/add_show_host_service_counts.sql` and
  `migrations/add_healthcheck_ignored.sql`.

### Changed
- **The navbar now shows the brand wordmark** (`webuimanager.svg`) instead of a
  small icon plus "WebUI Manager" text.
- **Dashboard: the "Add Service" button moved into the search/filter bar**,
  right-aligned alongside Search and Reset. The Reset button also gained a reset
  icon.
- **The login and first-run setup screens now display the configured background
  image.** These pages live in the auth blueprint, which didn't load app settings,
  so the background never applied there; it now does.

### Fixed
- **Creating a service no longer returns a 500 even though the record saves.** The
  favicon-refresh step read ORM attributes that `commit()` had already expired,
  which could raise `ObjectDeletedError` after the row was persisted — surfacing as
  a 500 on an otherwise-successful create, then a confusing "already exists" on
  retry. The values needed for the background favicon refresh are now captured
  before the commit.
- **The navbar no longer sits below a gap on the Add/Edit Service page.** A UTF-8
  BOM at the start of several templates meant pages whose child template also
  began with a BOM emitted two BOMs before `<!doctype>`; the browser only strips
  the first, leaving a stray character that dropped just those pages into quirks
  mode — which reparented `<head>` into `<body>` and offset the sticky navbar by
  24px. The BOM was stripped from all affected templates.
- **Browser requests to `/favicon.ico` no longer 404.** A root route now serves the
  icon that browsers auto-request regardless of the `<link rel="icon">` tags.
