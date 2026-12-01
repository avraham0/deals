# Grocery Deals Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A static page, rebuilt daily by GitHub Actions and served on GitHub Pages, that ranks this week's deep discounts on shelf-stable groceries at AH, Jumbo, Spar, Vomar, Aldi and Lidl.

**Architecture:** A Python package fetches one aggregator page per chain and parses the product cards into `Deal`s. It computes an effective discount for each, keeps the shelf-stable ones, and renders one `index.html` with the deals embedded as JSON. Client-side JS filters by chain and threshold. The Actions workflow tests, builds and deploys to Pages.

**Tech Stack:** Python 3.12, `requests`, `beautifulsoup4`, `pytest`, stdlib `tomllib`/`zoneinfo`/`html`/`json`; GitHub Actions + Pages.

**Spec:** `docs/design.md`

## Global Constraints

- Project root: `/Users/gabor/dev/grocery-deals`, its own git repo, branch `main`. Not inside `core`.
- Source URL: `https://www.supermarktaanbiedingen.com/aanbiedingen/<slug>`. Slugs map to labels: `albert_heijn`→`AH`, `jumbo`→`Jumbo`, `spar`→`Spar`, `vomar`→`Vomar`, `aldi`→`Aldi`, `lidl`→`Lidl`.
- Exactly one request per chain per run. Send a `User-Agent` header with a 30s timeout.
- Discounts are fractions in `[0, 1]`, or `None` when unknown.
- The page's default threshold is ≥33%. It shows all chains by default, plus a separate "Discount unknown" section.
- Cron: `0 5 * * *` plus `workflow_dispatch`.
- Run tests locally with the project venv (`.venv/bin/pytest`), never the `python3` on PATH. That one is another project's venv.

## Review Focus

1. **A product card that appears twice on a page.** Expect it once in the output; dedupe by `url` (Task 2 test).
2. **Price strings with `&nbsp;`, empty text, a comma decimal (`1,83`) or a `€` sign.** These parse to a float or `None` and never raise (Task 2 test).
3. **An old price equal to or below the new price.** The discount is `None`, never zero or negative (Task 1 test).
4. **Dutch compounds and substrings in the shelf filter.** "Diverse soorten" must not trip a `vers` exclude. "Sperziebonen" (fresh) is excluded even though `bonen` is included (Task 3 test).
5. **A product name containing `</script>` or `<`.** It must not break the embedded JSON or inject markup (Task 4 test).

---

## File Structure

```
grocery-deals/
  requirements.txt           requests, beautifulsoup4, pytest
  deals/__init__.py
  deals/model.py             Deal dataclass
  deals/discount.py          deal text / prices -> effective discount
  deals/parse.py             aggregator HTML -> list[Deal]
  deals/shelf.py             shelf-stable classifier
  deals/keywords.toml        include / exclude keyword lists
  deals/render.py            list[Deal] -> index.html string
  deals/template.html        page shell (CSS + JS), placeholders filled by render.py
  deals/build.py             CLI: fetch all chains, filter, render, guard
  tests/fixtures/<slug>.html saved aggregator pages (from recon)
  tests/test_*.py
  .github/workflows/pages.yml
```

---

### Task 1: Scaffold, model and effective discount

**Files:**
- Create: `requirements.txt`, `.gitignore` (`.venv/`, `__pycache__/`, `site/`), `deals/__init__.py`, `deals/model.py`, `deals/discount.py`
- Test: `tests/test_discount.py`

**Interfaces:**
- Produces:
  - `@dataclass(frozen=True) class Deal: chain: str; name: str; detail: str; deal_text: str; old_price: float | None; price: float | None; url: str; image: str | None; discount: float | None`
  - `effective_discount(deal_text: str, old_price: float | None, price: float | None) -> float | None`

- [ ] **Step 1: `git init -b main`, create a venv (`python3.12 -m venv .venv`, falling back to `/usr/bin/python3 -m venv .venv`), and `pip install -r requirements.txt`.** Run `git init` in the project root, where `docs/` already exists, and commit `docs/` with the scaffold.

- [ ] **Step 2: Write failing tests** in `tests/test_discount.py`, using `pytest.approx` where fractional:
  - `effective_discount("25% korting", None, None) == 0.25`
  - `effective_discount("1+1 gratis", None, None) == 0.5`, and the same for `"1+1 GRATIS"`
  - `effective_discount("2+1 gratis", None, None) == approx(1/3)`
  - `effective_discount("3+2 gratis", None, None) == approx(0.4)`. Generic rule: `a+b gratis` → `b/(a+b)`.
  - `effective_discount("2e halve prijs", None, None) == 0.25`
  - `effective_discount("", 1.83, 0.99) == approx(1 - 0.99/1.83)`
  - `effective_discount("", 1.00, 1.00) is None` and `effective_discount("", 0.90, 1.00) is None` (Review Focus 3)
  - `effective_discount("2 voor 5.50", None, None) is None`; likewise `"voor 1.49Vers uit onze oven"` and `"€1 korting"`
  - Precedence: explicit deal text beats prices. `effective_discount("1+1 gratis", 2.0, 1.9) == 0.5`

- [ ] **Step 3: Run `.venv/bin/pytest tests/test_discount.py -v`.** Expect FAIL (import error).

- [ ] **Step 4: Implement `Deal` and `effective_discount`.** Use case-insensitive regexes over `deal_text`: `(\d+)\s*%\s*korting`, `(\d+)\s*\+\s*(\d+)\s*gratis`, `2e\s+halve\s+prijs`. Fall back to prices only when both are set and `old_price > price`.

- [ ] **Step 5: Run the tests.** Expect PASS.

- [ ] **Step 6: Commit** `feat: effective discount from deal text and prices`

### Task 2: Parse aggregator pages

**Files:**
- Create: `deals/parse.py`, `tests/fixtures/{albert_heijn,jumbo,spar,vomar,aldi,lidl}.html` (copy from `/private/tmp/claude-501/-Users-gabor-GolandProjects-core/9be66945-d8e2-433a-9e5b-03c5fb2d7be5/scratchpad/recon/`, or re-fetch with curl if gone)
- Test: `tests/test_parse.py`

**Interfaces:**
- Consumes: `Deal`, `effective_discount`
- Produces: `parse_chain_page(html: str, chain: str) -> list[Deal]`, where `chain` is the display label (`"AH"`, ...). Also `parse_price(text: str) -> float | None`.

Card markup (verified 2026-12-01): `li[id^="product-"] > div.card > a.product-title[href]`, which contains `img.card_productimage[src]`, `h3.card_title`, `p.card_text`, `span.card_prijs-oud` (old price, may be `&nbsp;`) and `span.card_prijs` (deal text like `1+1 gratis`, a price like `0.99`, or empty).

- [ ] **Step 1: Write failing tests:**
  - `parse_price` returns `0.99` for `"0.99"`, `1.83` for `" 1,83 "`, `2.5` for `"€2.50"`, and `None` for `"\xa0"`, `""` and `"1+1 gratis"` (Review Focus 2).
  - The AH fixture yields a deal with `name == "AH Mandarijnen net 1 kilo"`, `deal_text` containing `"1+1 gratis"`, `discount == 0.5` and `url == "https://www.supermarktaanbiedingen.com/aanbieding/ah-mandarijnen-net-1-kilo-1-1-gratis"`.
  - The Lidl fixture yields `"GRAND ITALIA Penne tradizionali"` with `old_price == 1.83`, `price == 0.99` and `discount == approx(1 - 0.99/1.83)`.
  - Every fixture parses to at least 50 deals, except Spar (≥ 20). URLs are unique within each result (Review Focus 1).
  - A synthetic HTML string containing the same `li` card twice parses to exactly 1 deal.

- [ ] **Step 2: Run.** Expect FAIL.

- [ ] **Step 3: Implement with BeautifulSoup (`html.parser`).** `deal_text` is `card_prijs` text when it isn't a bare price, joined with `card_text`. `price` is `parse_price(card_prijs)`. `detail` is the `card_text` text. Make `url` absolute. Dedupe by `url`, keeping the first.

- [ ] **Step 4: Run.** Expect PASS.

- [ ] **Step 5: Commit** `feat: parse aggregator product cards`

### Task 3: Shelf-stable filter

**Files:**
- Create: `deals/shelf.py`, `deals/keywords.toml`
- Test: `tests/test_shelf.py`

**Interfaces:**
- Produces: `is_shelf_stable(name: str, detail: str) -> bool`

Rule: lowercase `name + " " + detail`. The product is shelf-stable if any `include` term is a substring and no `exclude` term is a substring; exclude wins. `keywords.toml` has two arrays, `include` and `exclude`, loaded once via `tomllib` and `importlib.resources`. Seed `include` with: blik, conserven, tomaten in, gepelde tomaten, passata, tomatenpuree, bonen, kikkererwten, linzen, mais, pasta, spaghetti, penne, macaroni, fusilli, noedels, rijst, couscous, bloem, olie, olijfolie, azijn, koffie, thee, pindakaas, jam, honing, soep, bouillon, tonijn, sardines, ketchup, mayonaise, mosterd, kruiden, suiker, havermout, muesli, cornflakes, crackers, beschuit, toiletpapier, keukenpapier, wasmiddel, vaatwastabletten, tandpasta, shampoo, douchegel. Seed `exclude` with: versafdeling, vers uit, verse, gekoeld, diepvries, sperzie, tuinbonen, snoepgroente, kip, gehakt, vlees, vis ` ` (the word "vis" plus a space), zalm, garnalen, kaas, melk, yoghurt, brood, taart, vlaai, gebak, salade, sushi, bloemen, kerstster, plant.

- [ ] **Step 1: Write failing tests** as a `pytest.mark.parametrize` table of `(name, detail, expected)`:
  - True: `("Grand Italia Penne tradizionali", "500 g")`, `("AH Kidneybonen", "blik 400 g")`, `("Bellarom Espresso koffiebonen", "1,2 kg")`, `("Page toiletpapier", "24 rollen")`, `("Hak bruine bonen", "Diverse soorten")` (Review Focus 4: "diverse" must not trip anything)
  - False: `("AH Sperziebonen", "300 g")`, `("AH Mandarijnen net 1 kilo", "")`, `("AH Liefde & Passie speltbrood heel", "Vers uit onze oven")`, `("Milbona Geraspte kaas jong belegen", "250 g")`, `("Select & go Sushi family tray", "462.5 g")`, `("AH Kerststerren potmaat", "")`

- [ ] **Step 2: Run.** Expect FAIL.

- [ ] **Step 3: Implement.** Adjust the seed lists only as far as needed to pass the table.

- [ ] **Step 4: Run.** Expect PASS.

- [ ] **Step 5: Commit** `feat: shelf-stable keyword filter`

### Task 4: Render the page

**Files:**
- Create: `deals/render.py`, `deals/template.html`
- Test: `tests/test_render.py`

**Interfaces:**
- Consumes: `Deal`
- Produces: `render_page(deals: list[Deal], updated_at: datetime) -> str`

`template.html` holds two placeholders, `__UPDATED_AT__` and `__DEALS_JSON__`. The JSON sits inside `<script id="deals" type="application/json">`. `render_page` HTML-escapes the timestamp, formatted `%a %-d %b %H:%M` in Europe/Amsterdam. It serialises the deals with `json.dumps` and replaces `<` with `<` so no name can close the script tag. The JS builds:
- Header: the "Grocery deals" title, "updated …", chain chips (all on, toggleable) and a threshold `<select>` with 25 / 33 / 50, default 33.
- Ranked list: deals with `discount >= threshold`, sorted by discount descending. Each row shows the rounded percentage, name, detail, deal text (or `€old → €new`), the chain badge, and a link to `url`.
- "Discount unknown" section: deals with `discount === null` for the selected chains, sorted by chain then name.
- A mobile-first layout with no horizontal scroll at 360px, and light/dark via `prefers-color-scheme`. Remember chips and threshold in `localStorage`, wrapped in try/catch.

- [ ] **Step 1: Write failing tests:**
  - The output contains `updated` plus the formatted time for `datetime(2026, 12, 1, 5, 2, tzinfo=UTC)`, which renders as `Tue 1 Dec 06:02`.
  - A deal named `Evil </script><b>x` round-trips. Extract the `#deals` script contents, `json.loads` them, and the name is equal. The raw output contains no `</script><b>` (Review Focus 5).
  - The JSON objects contain the keys `chain, name, detail, deal_text, old_price, price, url, image, discount`.

- [ ] **Step 2: Run.** Expect FAIL.

- [ ] **Step 3: Implement `render.py` and `template.html`.**

- [ ] **Step 4: Run.** Expect PASS. Then render the fixture deals to `site/index.html`, open it in a browser at phone width, and check that the chips, the threshold and the unknown section work.

- [ ] **Step 5: Commit** `feat: render deals page`

### Task 5: Build CLI with empty-chain guard

**Files:**
- Create: `deals/build.py`
- Test: `tests/test_build.py`

**Interfaces:**
- Consumes: `parse_chain_page`, `is_shelf_stable`, `render_page`
- Produces: `CHAINS: dict[str, str]` (slug→label, from Global Constraints), `fetch(slug: str) -> str`, `build(fetch: Callable[[str], str], out_dir: Path, now: datetime) -> list[Deal]`, and `main() -> int`, run as `python -m deals.build site`.

`build` fetches every chain. It raises `RuntimeError(f"{label}: 0 deals parsed")` if any chain parses to zero deals, before writing anything. Otherwise it filters with `is_shelf_stable` and writes `out_dir/index.html`. `fetch` uses `requests.get(..., headers={"User-Agent": ...}, timeout=30)` with `raise_for_status()`.

- [ ] **Step 1: Write failing tests**, with a fake `fetch` that serves fixtures:
  - With all six fixtures, `index.html` exists and the returned deals include the Lidl penne. No returned deal fails `is_shelf_stable`.
  - When `jumbo` returns `"<html></html>"`, `RuntimeError` matches `"Jumbo: 0 deals"` and no `index.html` is written.

- [ ] **Step 2: Run.** Expect FAIL.

- [ ] **Step 3: Implement.**

- [ ] **Step 4: Run the full suite (`.venv/bin/pytest -v`).** Expect all PASS. Then run one live `.venv/bin/python -m deals.build site` and check that the page lists real shelf-stable deals from all six chains.

- [ ] **Step 5: Commit** `feat: build CLI with empty-chain guard`

### Task 6: GitHub Actions + Pages

**Files:**
- Create: `.github/workflows/pages.yml`, `README.md` (3 lines: what it is, the live URL, how to run locally)

Workflow triggers: `schedule: cron "0 5 * * *"`, `workflow_dispatch` and `push` to `main`. Permissions: `contents: read`, `pages: write`, `id-token: write`. Concurrency group `pages`. One `build` job: `actions/checkout@v4`, `actions/setup-python@v5` (3.12), `pip install -r requirements.txt`, `pytest`, `python -m deals.build site`, then `actions/upload-pages-artifact@v3` (path `site`). A `deploy` job needs `build` and runs `actions/deploy-pages@v4` in environment `github-pages`. A failed build doesn't deploy, so the last good page stays live and the failure shows up in Actions.

- [ ] **Step 1: Write the workflow and README. Commit** `ci: daily build and deploy to GitHub Pages`.

- [ ] **Step 2: Create the public GitHub repo `grocery-deals` and push `main`.** `gh` is not installed on this machine. Either `brew install gh && gh auth login`, then `gh repo create grocery-deals --public --source . --push`, or the user creates it on github.com and the remote gets added. This step needs the user.

- [ ] **Step 3: Enable Pages with source "GitHub Actions":** `gh api -X POST repos/{owner}/grocery-deals/pages -f build_type=workflow`, or via Settings → Pages.

- [ ] **Step 4: Trigger `gh workflow run pages.yml`.** Wait for success, then open `https://<owner>.github.io/grocery-deals/` on a phone-width viewport and confirm deals from all six chains.
