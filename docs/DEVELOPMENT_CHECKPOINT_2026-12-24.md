# Development checkpoint — 2026-12-24

**State:** Active development; not consumer release.

Local Windows develop checkpoint `6eaeab5`; active changes, remote ancestry beyond advertised tips unverified. Latest 0.2.7.dev0 portable and 30/30 replay-turn report passed; not independent live-reader proof. Long-scroll stitching remains open and one public-domain reader was inaccessible.

## Open work and acceptance criteria

- [Release readiness: verify Windows portable build and reader workflows](https://github.com/reycarrorg/page-capture/issues/10)
- [Continuous-scroll capture: detect overlap and prevent missing content](https://github.com/reycarrorg/page-capture/issues/11)

## Evidence and release policy

Reported local development results do not establish that GitHub's default branch, a downloadable package, or a physical device contains the changes. Keep source revision, repeatable test commands/results, supported platform, and known gaps with each future checkpoint. Do not mark a release ready until the applicable acceptance gates pass. Preserve existing licenses, notices, privacy boundaries and prior release history.

## GitHub tracker inventory (2026-12-24)

### Open issues (2)

- [#11 — Continuous-scroll capture: detect overlap and prevent missing content](https://github.com/reycarrorg/page-capture/issues/11) (open)
- [#10 — Release readiness: verify Windows portable build and reader workflows](https://github.com/reycarrorg/page-capture/issues/10) (open)

### Open pull requests (2)

- [#6 — 🧪 Add test for session directory fallback](https://github.com/reycarrorg/page-capture/pull/6) (open; last updated 2026-10-01; applicability, checks and merge readiness not yet reviewed)
- [#1 — Start native macOS core port](https://github.com/reycarrorg/page-capture/pull/1) (open; last updated 2026-09-16; applicability, checks and merge readiness not yet reviewed)

The macOS core port is a separate workstream from the Windows portable build. Verify applicability of the session-directory regression test against current source.

The list is a point-in-time inventory, not approval to merge. Review source diffs, ownership, checks and acceptance evidence separately. The live [Issues](https://github.com/reycarrorg/page-capture/issues) and [Pull requests](https://github.com/reycarrorg/page-capture/pulls) views are authoritative for current state.
