# Narrative Harness 0.5.0

A local, model-independent state and acceptance workflow for long-form Chinese screenplays (`feature`, `series`, `short-drama`, `animation`) and fiction (`novel`). Starting from an approved outline, the host orchestrates isolated writer, extractor, and reviewer agents while the harness persists outlines, entities, author policies, history, and accepted prose. Tool source, installed skill, and project workspaces remain separate.

Requires Python 3.10+. No third-party runtime dependencies. Run `python scripts/harness.py --help`, or install with `python -m pip install .` and use `harness`.

Clone `main`, which has carried this layout since v0.4.0:

```text
git clone https://github.com/mudden2380078550-creator/write-chinese-long-screenplay.git narrative-harness
cd narrative-harness
```

The previous layout is retained inside the repository as `legacy/`; historical tags and releases are unchanged. Do not copy the entire new repository into a skills directory; use the installer below. The old root-level dsh plugin layout is not the current entry point.

The lifecycle is `project new → import stage/apply → [batch plan] → unit prepare → writer draft → unit lint → extractor → unit submit → unit check → reviewer → unit accept → export`. `unit prepare` writes a creative-only `writer_brief.md` alongside `context.md` so the writer agent does not split attention on JSON schemas or checking rules. Units also support optional `beats`, `hook`, `state_hint`, and `target_length` fields; `batch plan` groups units whose shared entities are covered by `state_hint` into parallel drafting waves while keeping extraction, checking, and acceptance serial. `unit lint` and screenplay `unit check` enforce deterministic heading/action/dialogue checks without prescribing any platform-specific length or genre rules unless configured by the author.

Author policies are separate from story entities. Required context never silently truncates. Declared ability costs are applied once. Acceptance checks revisions, candidate hashes and review coverage, and commits prose and state using a recoverable journal. Repeated acceptance is idempotent. Old chapters can be revalidated without applying costs again; `revision fork` creates an independent rewrite workspace. v0.5.0 opens v0.4.0 lock files without migration (`COMPATIBLE_VERSIONS`), though projects using new unit fields cannot be opened with 0.4.0.

Install the self-contained adapter with `python scripts/install_skill.py --destination <skills>/write-chinese-long-screenplay --backup-root <backups>`. Existing skill files are backed up first. Legacy v2 scripts are retained, while v3 projects use the unified launcher.

Then ask the host to use `write-chinese-long-screenplay`, create a project outside the tool directory, and structure your source package into characters, abilities, author policies and an outline. The host fills proposals; unresolved decisions still require review. Back up books before upgrades and use `project migrate --help` for copy-only v2 migration. Internal development 0.3.0 projects retain their old tool/version lock; do not hand-edit locks to bypass compatibility checks. Synchronize each book separately from the tool and avoid concurrent cross-device writers.

This release continues GPL-3.0-only; see [LICENSE](LICENSE), [NOTICE.md](NOTICE.md), and [CHANGELOG.md](CHANGELOG.md).

Semantic review is an explicit host/author attestation, not an automatic guarantee. The lock protects one local host, not distributed writers. Windows verification has been run locally; the included Windows/Linux/macOS CI matrix must execute before claiming cross-platform validation. Legacy migration preserves source files and labels unknown history; legacy state requires review before further drafting.

Run `python -B -m unittest discover -s tests -v` and `python -B -m unittest discover -s legacy/tests -v`. See [the Chinese guide](README.md), [protocol examples](integrations/write-chinese-long-screenplay/references/harness-workflow.md), [the multi-agent screenplay sample](examples/multi-agent-sample/README.md), and [provenance notice](NOTICE.md).
