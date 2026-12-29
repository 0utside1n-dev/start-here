# Source families and release rights

- Scope: **maintainer reference**, not a user's operating rules or registration gate.
- Canonical public source disposition: [catalog/sources.json](../catalog/sources.json).
- Use `python tools/workspace.py sources` from the source checkout or a verified installed bundle.
  - Lists exact file digests and declared source family/license; an installed bundle reports its selected subset, not the complete source tree.
  - Unknown, missing, duplicate or ambiguous source paths and unclassified external documentation links are refused.
  - The separate [capability catalog](../catalog/index.md) supplies module versions, scope, status and fallback. A rights declaration does not qualify a capability or a provider.
- Use `python tools/workspace.py sources --privacy` for a limited read-only publication screen.
  - Optional `--private-terms /path/outside/this/checkout/terms.txt`: one private literal term per line, never commit that file. Findings identify file (redacted if its name matches), line and class, never matching text; the detailed inventory is withheld on findings and privacy-mode errors suppress raw values.
  - Generic patterns in the source catalog cover selected credential shapes and private document references; binary files, history, metadata, provider tokens not covered by patterns, user-specific identifiers, licensing, and actual permission require separate inspection.
  - This is not a substitute for a mature secret scanner such as Gitleaks, exact revision review, or an actual release/readback receipt. No automatic install, push, or new consumer prerequisite.
- Rights dispositions:
  - New generic kit content: MIT declaration in [LICENSE](../LICENSE); code and documentation are independently expressed generic patterns.
  - Earlier private work: concepts and portable contracts may be re-expressed; no private source text, history, names, account bindings, or license-covered substantial portions are distributed without an explicit rights and provenance decision.
  - External references and candidates: links only. No upstream code copied, vendored or installed by this source map. Verify actual source revision, license, attribution and scope before reuse.
  - Rendered banner: original diagram; optional regeneration uses [Pillow](https://pillow.readthedocs.io/en/stable/about.html) and [DejaVu Sans](https://dejavu-fonts.github.io/License.html). The library and font files are not bundled. The linked upstream terms govern their own distribution; verify versions/terms before vendoring.
- Maintainer workflow:
  1. Identify exact source and rights basis; retain private provenance separately in the authorized workspace.
  2. Update existing family disposition for each added/removed file or link; record actual license and notice obligations before including copied content.
  3. Run source coverage, privacy checks and affected functional tests against the exact candidate. Review binary assets and history separately.
  4. Compare published revision to the tested revision. Unrun checks and unqualified external references stay explicit.
