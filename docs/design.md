# Grocery deals: design

## Intent

A page to open on my phone before shopping. It lists this week's deep discounts on
shelf-stable staples (canned tomatoes, beans, pasta, rice and the like) at Albert Heijn,
Jumbo, Spar, Vomar, Aldi and Lidl, so I can stock up when something is 1+1 or similar.

## Goals

- Covers all six chains.
- Normalises every deal to one effective-discount number and ranks by it.
- Shows only long-shelf-life products.
- Hides deals below 33% by default.
- Refreshes on its own; nothing to run by hand.
- Readable on a phone in the store.

## Non-goals

- Price history, or detecting a fake "was" price.
- Notifications, shopping lists, accounts.
- Fresh, chilled or frozen products.

## Anti-goals

- A broken scraper that silently shows an empty or stale page, which reads as "no deals
  this week". The page shows when it was last updated, and the job fails loudly when a
  chain returns zero deals.

## Approaches

| Approach | Trade-off |
|---|---|
| Local script writes an HTML file | Simplest build, but laptop-only and must be run by hand |
| **GitHub Actions + GitHub Pages (picked)** | Free, opens on a phone, no upkeep; needs a public repo (it only shows supermarket offers) |
| Claude scheduled agent fills an artifact page | No repo, but costs tokens per run and results vary week to week |

Picked GitHub Actions + Pages because the page is used on a phone in the store and
nothing should need running by hand.

## Design

**Source.** `https://www.supermarktaanbiedingen.com/aanbiedingen/<chain>` for
`albert_heijn`, `jumbo`, `spar`, `vomar`, `aldi`, `lidl`. These are server-rendered
HTML, and robots.txt allows them. That is 6 requests per run.

**Parse.** For each product, read the name, the size text, the deal text, and the
old and new price when the page shows them.

**Effective discount:**

| Deal text | Discount |
|---|---|
| `N% korting` | N% |
| `1+1 gratis` | 50% |
| `2+1 gratis` | 33% |
| `2e halve prijs` | 25% |
| old price → new price (mostly Lidl, Aldi) | `1 - new/old` |
| `X voor €Y`, `voor €Y`, `€N korting` | unknown |

**Shelf-stable filter.** A keyword include list (blik, tomaten, bonen, kikkererwten,
linzen, pasta, rijst, olie, koffie, thee, pindakaas, conserven, and so on) plus an
exclude list (vers, gekoeld, diepvries, vlees, kaas, brood, fruit and vegetable names).
The lists live in one data file, so they are easy to tune. Builder's call: household
non-food (toilet paper, detergent) counts as shelf-stable.

**Page.** One static `index.html`. The ranked list comes first, sorted by discount
(highest first). Below it is a separate "Discount unknown" section for the `X voor €Y`
deals. Chain filter chips and a threshold control are client-side JS, defaulting to
all chains and ≥33%.

```
Grocery deals            updated Mon 1 Dec 06:02
[AH][Jumbo][Spar][Vomar][Aldi][Lidl]   min 33% ▾

50%  AH Cherrytomaten in blik 400g   1+1 gratis   AH
50%  Jumbo Kidneybonen 400g          1+1 gratis   Jumbo
46%  Grand Italia Penne 500g         €1.83 → €0.99 Lidl
33%  Lassie Toverrijst 400g          2+1 gratis   Vomar
...
Discount unknown
     Heinz Tomato Ketchup            2 voor €5.00 AH
```

**Schedule.** GitHub Actions cron runs daily at 05:00 UTC, plus `workflow_dispatch`.
Daily because chains start their weeks on different days (Vomar on Wednesday). The job
builds the page and deploys it with the official Pages actions.

**Stack.** Python 3.12, `requests` and `beautifulsoup4`, tested with `pytest`.
The tests run against saved HTML fixtures and cover discount parsing and the
shelf-stable filter.

## Left to the builder

- The exact HTML selectors per chain page.
- The initial keyword lists.
- Page styling (mobile-first, light and dark).
- Repo name and creating it with `gh`.
