# Single repository contract

Use the configured GitHub source and main only. Keep application code, Dockerfile, src/, tests/, Makefile, scripts/, tekton/{tasks,pipelines,triggers,rbac}/, kubernetes/{base,overlays/local}/ and argocd/application.yaml under the Git root. Preserve existing work. Package prompts, starter, tests, tracking and local state belong under KindOps/. Run make from the Git root.

## Before EventListener

1. Verify HMAC over original bytes, repository, push, refs/heads/main, deleted=false and both SHA formats. Only a signed ping gets 200 without a build. Keep the listener private and forward the signature and body unchanged.
2. Use KindOps/starter/policy.py with a dedicated full bare cache and separate read-only environment. Set origin to https://github.com/OWNER/REPO.git without credentials. Fetch full main and verify after belongs to it. Use git diff before after --no-renames -z for the net push including deletes and both rename paths. Ignore truncated commits arrays. Zero before starts an initial build. Missing history, objects or Git access must yield 503 with no deduplication write. Repair and Redeliver.
3. Exclude root README.md and kubernetes/, tekton/, argocd/, docs/, KindOps/ from build inputs. Build on everything else including unknown paths. Keep .dockerignore and tests aligned if dependencies change. Never include .git or KindOps/.local. Manually apply and smoke test CI-only changes.
4. Match signed sender.id and sender.login, actual Git subject and exact path for promotion. Require chore(deploy): update image to <40-hex-source-SHA> [skip ci] and only kubernetes/overlays/local/kustomization.yaml. Skip all non-input changes even without this match. Always build source changes regardless of author or message. Alert on unexpected signed bot changes. Git authorship cannot authenticate the sender.
5. SQLite deduplicates accepted bodies and PipelineRun names are deterministic by SHA. HTTP 202 proves acceptance only. Check history before repeating deleted runs and check missed deliveries after tunnel downtime. Crashes can cause repeated deliveries.

## Promotion

Checkout exact after. Require tests, BuildKit, Harbor push and digest verification before writing Git. Only an isolated promoter gets a short-lived Contents write token from a single-repository GitHub App. Restrict writes with repository rules where available. Contents write spans the repository. Use a trusted image and fresh checkout without hooks, plugins or execution of repository code. Reject symlinks along the overlay path.

Fetch fresh main before push. Require build SHA ancestry with no intervening input changes. Reject concurrent overlay changes to protect manual rollback and newer deployments. An identical SHA and digest is a no-op. Permit intervening documentation edits. From current main edit only kubernetes/overlays/local/kustomization.yaml with images.digest and an inline Kustomize patch for spec.template.metadata.annotations containing the source revision. Render and validate allowed fields and one staged file. Skip empty commits. Push HEAD:refs/heads/main fast-forward only, rechecking each time for at most three attempts. Branch protection is optional. Respect existing rules and report denied bot writes before activation.

Argo CD reads the same repository at main and kubernetes/overlays/local. Sync the promotion commit or a descendant with the same desired state. Pods report source SHA, distinct from promotion SHA. Delay auto-sync until a valid digest exists. Pause promotions for rollback, revert digest and annotation in Git and verify rollout. Manifest-only rollback must cause zero builds.
