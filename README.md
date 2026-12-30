# ChanceFables

Is it as likely as it looks? A daily probability puzzle built around the mistakes everyone makes with chance: adding chances that should multiply, forgetting an overlap, turning a "given that" around, ignoring the base rate. Each puzzle has four choices; one is right, and each of the other three is exactly what a named mistake produces. It is the first game on the Math Fables shelf, and is built on [FablesCore](https://github.com/Collegeville/FablesCore).

> **Spoiler notice:** the puzzles and their answers are open content, and you're welcome to browse them. Reading ahead will spoil your own fun, so play first: [play ChanceFables](https://collegeville.github.io/ChanceFables/).

## Concepts

| Concept | Common mistakes |
| --- | --- |
| Counting outcomes (`basics`) | Merging HT and TH; adding outcomes instead of multiplying; leaving out the number itself in "or more" |
| At least one (`complements`) | Adding the chances of separate tries; confusing "at least one" with "every one" |
| Independence (`independence`) | The gambler's and hot-hand fallacies; adding or averaging for "both"; treating draws without replacement as independent |
| Or (`addition`) | Double counting the overlap; giving "and" for "or" |
| Given that (`conditional`) | Confusing P(A given B) with P(B given A); ignoring what you were told |
| Expected value (`expectation`) | Expecting the average to be a possible result; forgetting the cost to play; confusing the typical wait with the average |
| Bayes (`bayes`) | Ignoring the base rate; turning the test's accuracy around |
| Birthdays and pairs (`birthday`) | Counting people instead of pairs; comparing one person with everyone |
| Exactly k of n (`distributions`) | Forgetting the order factor; forgetting the misses |
| Mixed (Sunday capstones) | Several of these at once |

Every puzzle ends with a one-line moral. Players get two tries.

## Preview

In GitHub Desktop, choose **Repository > Show in Finder** and double-click `index.html`. Add `?date=2026-12-10` to the end of the address to play another day; the bank covers 2026-12-10 through 2027-03-07. To read every puzzle with its answer and explanation, double-click `review.html` instead.

## How the puzzles are made and checked

Nothing is typed as an answer: everything is computed, and computed twice.

- **Templates.** Puzzles come from the templates in `tools/templates.py`: 32 across the nine concepts at levels 1 to 3, and 5 Sunday capstones. Each draws a few values from a seeded random stream (the dice, the counts, the chances), works out the right answer by the usual formula, and works out each wrong choice by applying its named mistake.
- **The checker.** `tools/check.py` works out every right answer again, independently, by brute-force counting over every outcome with exact fractions (or, for the 365-day birthday problem and the average wait, by a different exact method). It rejects a draw, and draws new values, if the template's answer disagrees with the count, if a wrong choice is secretly right, if two choices are equal in words or in value, or if a chance falls outside 0 to 1. Percent choices too close to a rounding boundary are rejected too. The build prints how many draws each check rejected.
- **The builder.** `node tools/build-bank.js` (or ask Claude to) plans the weeks, sends every slot to the checker in one batch over stdin, and writes `puzzles/bank.js`. Python 3 is needed, with the standard library only.
- **Weeks.** Each week takes two templates from each of levels 1, 2 and 3, spread over the concepts, and climbs from Monday to Saturday by difficulty; Sunday is a capstone that mixes several ideas. In the daily track a template returns only after four weeks, with new values, and no two puzzles anywhere in the bank are alike.
- **Difficulty** is scored from the template's level, its reasoning steps and the size of its outcome space.
- **The bank** has thirteen weeks of daily puzzles, less the three days before launch (88, from Thursday 2026-12-10 through 2027-03-07) and 101 Unlimited puzzles: three from each template and one from each capstone, across every concept and three levels. `test/fixtures/bank-v1.json` pins the first edition: later editions append weeks and Unlimited puzzles and never change a published puzzle, its ID or its number. The three puzzles laid out for the days before launch are held for 2027-03-10, 22 and 23, which makes 91 daily puzzles in the file. **Every day is filled only through 2027-03-07**; after that, FablesCore replays the collection on days without a new puzzle, until more weeks are added.

To add puzzles: add templates, append a new block of weeks and Unlimited slots after the last ones (as CodeFables' editions do), rebuild, and pin the old bank in a new fixture.

## Publishing

`.github/workflows/publish.yml` runs just after midnight US Central every day, on every push to `main`, and on demand. It runs the tests, builds `dist/` with `tools/build-site.js`, and deploys to GitHub Pages. Only daily puzzles through today are published, so tomorrow's answers cannot be read from the site.

## One-time settings

On the GitHub website, in this repo:

1. **Settings > Pages > Source:** choose **GitHub Actions**.
2. **Settings > Actions > General > Workflow permissions:** tick **Allow GitHub Actions to create and approve pull requests**, so the FablesCore update workflow can open pull requests.

## FablesCore

The `fables-core` folder is a copy of FablesCore (see `fables-core/VERSION`). The **Update FablesCore** workflow checks weekly for a newer release and opens a pull request with it.

## Decisions

- Probability needs no algebra system: every answer is a count of equally likely outcomes, so the checker uses exact fractions and the standard library only (no sympy).
- Chances are shown as fractions in lowest terms, or as "About 9%" where a fraction would be unreadable; a percent choice is never too close to a rounding boundary.
- Two tries per puzzle.
- The color is a deep teal, darker and greener than DataFables' teal, so the two don't clash.

## Tests

`npm test` (Node 20 or later and python3). It rebuilds the bank, so every answer is counted again, and checks it matches the committed file; checks the bank against the core's rules; checks that every explanation names the mistake behind each wrong choice, that templates don't repeat within four weeks, and that the first edition is unchanged; plants errors to show the checker catches them; and checks the published-site build.

## License

Code is under the [MIT License](LICENSE). Documents, written content, images, audio, and video are under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/); see [LICENSE-CONTENT](LICENSE-CONTENT). © 2026 Michael A. Heroux.

## Image policy

No photos or likenesses of any real person, living or dead, appear in this repo or on anything built from it. All images are created together with Claude, so Michael A. Heroux owns them and they are licensed CC BY 4.0. The only exception is Michael himself: his standard professional portrait and an occasional informal photo. Any other exception needs Michael's explicit approval for that specific case. Future contributors, including AI coding sessions, must follow this policy.
