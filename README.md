# KindOps

Build and deploy a Go service on one local kind node. GitHub pushes go through ngrok and a signed local relay to Tekton. BuildKit publishes to Harbor. An isolated GitHub App commits the verified digest to main and Argo CD reconciles the deployment.

See the [operator guide](KindOps/README.md), [repository rules](KindOps/MONOREPO.md), [local dashboards](KindOps/DASHBOARDS.md) and [task list](KindOps/ROADMAP.md). Only trusted contributors may write to main. Branch protection is optional. Run package tests with `(cd KindOps && python3 -m unittest discover -s tests)`.

## Commands from the Git root

- `make doctor` checks Linux, tools, Docker, DNS, ports and resources without changing the host. Expect OK or INFO for optional tools. Use `sudoedit /etc/hosts` to add `127.0.0.1 harbor.test` if needed. Initial estimates are 4 GiB available memory and 15 GiB disk. Inspect busy ports with `ss -ltnp` and stop only your own processes.
- `make init` creates private state once. After OK, edit KindOps/.local/config.json as described in the guide. Keep directories at 0700, credentials at 0600 and secrets out of Git.
- `make fetch` checks [locked releases](docs/versions.md), renders Harbor offline and installs project-local kubectl and kustomize. Expect OK for each artifact.
- `make cluster` creates or verifies the single owned node and tests a disposable PVC. Expect OK twice on repeated runs. Inspect failed creations with `docker ps -a` and retain state for recovery.
- `make pki` verifies both server certificates. `make trust` configures node and pod DNS and node CA trust after [host setup](docs/dns.md). Expect all three DNS probes to pass.
- `make harbor` installs or upgrades Harbor and checks portal, API, registry and token service. Use admin and harborAdminPassword from KindOps/.local/harbor.json via a private password manager. Preserve this file for upgrades.
- `make registry` checks private lab and provisions separate ci and demo accounts. Expect OK. Run the [registry smoke test](docs/registry.md) and rotate robots before 30 days.
- `make tekton` installs locked releases, checks endpoints, read-only Dashboard and admission, then waits for a probe TaskRun to succeed.
- `make argocd` installs non-HA Argo CD. `make ui` forwards both UIs, `make ui-open` also opens the browser. `make ui-status` reports TCP availability and `make ui-check` verifies services. Use `make argo-login` only in a private TTY. Rotate the password in User Info and close the terminal. See [local addresses](KindOps/DASHBOARDS.md).
- `make access-test` applies scoped roles and checks the impersonation matrix. Expect OK. NetworkPolicy depends on CNI enforcement. Keep the listener ClusterIP only and require signed events plus checkout diff validation even on the internal network.
- `make demo-test` runs Go HTTP tests with the current SHA. Expect ok. Build locally with `docker build --build-arg REVISION="$(git rev-parse HEAD)" -t kindops-demo:local .` and run with `docker run --rm --read-only -p 127.0.0.1:18082:8080 kindops-demo:local`. Compare `curl -fsS http://127.0.0.1:18082/version` to HEAD.
- The initial main revision must contain both the Go source and `kubernetes/overlays/local`. The zero digest reserves the image field until promotion. Keep sync and webhook disabled during bootstrap. Render with `KindOps/.local/bin/kustomize build kubernetes/overlays/local`.
- Run `python3 -m unittest discover -s tests/checkout` for exact Git revision checks. Private checkout reads only the ci/source-reader token. Tasks run trusted code from separate ConfigMaps. Manual bootstrap supplies zero before only from the operator template.
- `make build-smoke` checks digest parsing, denial and server admission. Rootless BuildKit needs user namespaces and the declared unconfined seccomp/AppArmor profiles. Use only trusted input on this dedicated node. Never enable privileged mode. Verify a real build with `make run` after activation.
- Promotion uses a single-repository GitHub App with Contents write. Keep its numeric App ID and private key in `KindOps/.local/app.id` and `app.key`. The publisher verifies signed App identity, exact repository scope, fresh main and staged overlay. Existing branch rules must permit fast-forward writes. A stale result requires review before any retry.
