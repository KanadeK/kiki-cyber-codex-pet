# Character selection and duplicate research

Research date: **2026-07-30**, Asia/Shanghai.

This is a point-in-time reproducible selection record. A zero-result public
search cannot prove that no private, deleted, or unindexed project exists. It
does establish that no matching public GitHub repository was discoverable
through the documented queries at the time of selection.

## Constraints

The selected project had to:

1. use a real, already-existing anime-style or adjacent 2D character;
2. avoid characters already used by the owner's earlier pet repositories or
   earlier project discussions;
3. avoid a character already implemented as a public Codex pet on GitHub;
4. permit redistribution and adaptation of the visual work;
5. support a useful repository beyond a static asset or interface shell;
6. have a credible discovery path, without pretending that star counts can be
   guaranteed.

## Existing-project baseline

The local repositories under `D:\我的\GitHub` were inspected before selection.
The relevant prior pets were:

| Existing project | Identity | Why it excludes overlap |
| --- | --- | --- |
| `baiyan-codex-pet` | Original Baiyan character | Original character and v2-style asset packaging already covered |
| `feibi-jiubi-codex-pet` | Phoebe from Wuthering Waves | Licensed-game anime character already covered |
| `yueya-tuanzi-codex-pet` | Real cat based pet | Real-animal source pipeline already covered |

Kiki is neither an original invented character, a Wuthering Waves character,
nor a real-animal portrait adaptation.

## Public GitHub checks

The [`codex-pet` topic](https://github.com/topics/codex-pet?o=asc&s=stars)
reported 101 public repositories in the snapshot checked on 2026-07-30.
It already contained anime or game characters such as Rei, Mai Sakurajima,
Robin, JoJo-themed pets, and Mini P.E.K.K.A. Those categories were treated as
occupied rather than copied.

Candidate checks included:

| Candidate | Query or evidence | Decision |
| --- | --- | --- |
| Kasane Teto | Broad search found [`Ke0nXD/teto-codex-pet`](https://github.com/Ke0nXD/teto-codex-pet) | Rejected as already implemented |
| Common anime leads | Topic scan showed Rei, Mai, Robin, JoJo, and other public pets | Rejected as crowded or duplicated |
| Kiki the Cyber Squirrel | [Exact repository query](https://github.com/search?q=%22Kiki+the+Cyber+Squirrel%22+codex-pet&type=repositories) returned zero repositories | Selected |

The full name matters. There are unrelated characters named Kiki, including a
Studio Ghibli character. The repository, pet ID, manifest name, metadata, and
search terms consistently use **Kiki the Cyber Squirrel** or
`kiki-cyber-squirrel` to prevent that collision.

## Existing-character and license proof

The [official Krita mascot page](https://krita.org/en/about/mascot/) states
that Kiki the Cyber Squirrel:

- is Krita's mascot and first appeared in 2013;
- was designed by Tyson Tan;
- is an anthropomorphic squirrel robot with flower pupils and bud-shaped ears;
- is intentionally open to unique artist interpretations;
- has artwork dual-licensed under GNU GPL and Creative Commons BY-SA.

That makes Kiki a documented existing anime-style character with unusually
clear adaptation rights. The two source images retained in
`artwork/references/` came from that official page and KDE's official CDN.
Their derived atlas remains CC BY-SA 4.0 with attribution in `NOTICE.md`.

## Discovery thesis

No implementation can guarantee stars or traffic. This project is designed to
earn attention through several testable advantages:

1. **An adjacent established audience.** The public KDE/Krita mirror had about
   9.8k GitHub stars in the research snapshot, and Kiki is recognizable to
   digital artists and open-source contributors.
2. **A meaningful community bridge.** A Krita mascot inside a coding agent
   connects art tooling, animation, agent UI, and reproducible open-source
   release engineering.
3. **Reusable engineering.** The strict validator, deterministic packager,
   safe installer, rollback model, and browser runtime remain useful examples
   even to people who choose another pet.
4. **Inspectable media.** GitHub Pages runs the exact shipped package, while
   GIF previews, contact sheets, direction sheets, and machine-readable QA
   make the repository easy to evaluate and share.
5. **Search coverage.** Repository topics should include `codex-pet`,
   `openai-codex`, `krita`, `kiki`, `desktop-pet`, `spritesheet`, `webp`,
   `animation`, and `developer-tools`.
6. **Distribution surfaces.** A tagged Release, Pages demo, bilingual README,
   checksum, and clean install flow reduce the effort required for gallery or
   awesome-list maintainers to evaluate it.

Metrics to watch after publication are unique repository visitors, Pages
views, Release downloads, stars, forks, and external gallery links. These are
outcomes to measure, not claims made in advance.

## Why this is not a shell

The acceptance boundary includes:

- a real 8×11 v2 atlas with 73 animated or directional cells plus one neutral cell;
- nine distinct status animations and sixteen ordered gaze directions;
- interactive playback driven by the shipped package;
- executable example scenarios;
- security checks for ZIP traversal and symlink content;
- validate-before-write install, backup, rollback, and recoverable uninstall;
- Python and JavaScript tests across Windows and Linux;
- byte-reproducible packaging and a single release gate;
- CI, Pages, a tagged GitHub Release, checksum, and online verification.

If any item is absent or failing, the project is not considered released.
