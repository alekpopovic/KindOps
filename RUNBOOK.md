# KindOps installation and acceptance

## Trust boundary

Use one dedicated Linux amd64 development machine and a single trusted GitHub main branch. No hosted runner is needed. Only trusted contributors may push. Branch protection is optional. Restrict access to this machine, especially the Docker daemon, cluster administration and local ports. Do not build PRs. Never place an application credential inside the image context. A GitHub App Contents write token can modify the whole repository.

For an existing application first back up the tree, secrets and old deployment. Integrate this package under KindOps/, keep the application at the root and review Dockerfile, scripts, Makefile and manifests before merging. Adapt the build filter, context, service, tests and overlay together. Do not copy .local, use nested Git repositories or retain legacy gitops settings. Commit source and disabled-sync overlay together on main before enabling delivery.

## Clean Ubuntu setup

Tested offline on Ubuntu 26.04.1 amd64, Docker Engine 29.10.2, Git 2.53.0, Python 3.14.4, PyYAML 6.0.3, jsonschema 4.19.2, Go 1.22.5, Helm 3.15.3, kind 0.32.0 and ngrok 3.39.17. Install make, Bash, curl, jq, OpenSSL, ss, kubectl, Go, Python dependencies and those tools using trusted distribution sources. Optional tools include gh, tkn, ShellCheck and skopeo for registry testing. See [pins and sources](docs/versions.md). Use the locked tools for cluster operations. The lowest observed preflight availability was about 21 GiB memory and 422 GiB disk. The live minimum is unmeasured.

Use a clean clone on main. Start with no ambient KUBECONFIG and an empty Docker credential directory. The project uses KindOps/.local/kubeconfig and explicit kind-kindops. Check the remote privately. Do not embed tokens in its URL. Run from the Git root.

    git branch --show-current
    unset KUBECONFIG
    export DOCKER_CONFIG="$(mktemp -d)"
    make init
    make fetch
    make verify-offline
    make doctor

If DNS fails, run `sudoedit /etc/hosts` yourself and add `127.0.0.1 harbor.test`. Resolve collisions without killing unknown listeners. Check Docker access and available space. Run `make up` twice. Its order is doctor, init, fetch, cluster, pki, trust, harbor, registry, tekton, argocd, access-test. Expect a single node, successful storage probe, trusted TLS, private lab project and stable PVCs, healthy controllers and read-only Dashboard. Stop on any failure. Do not adopt a cluster with missing or different UID. Check [DNS](docs/dns.md) and [registry](docs/registry.md).

## Activation by the operator

1. Edit KindOps/.local/config.json privately. Use source alekpopovic/KindOps for this repository, main, assigned hostname, numeric bot sender ID and exact App login ending in [bot]. Check identity against a known signed event. Follow [GitHub activation](docs/github.md). Ensure only this repository is selected. Store app.id and app.key separately in KindOps/.local. Use dedicated read-only checkout.token, argo.token and relay.token for private sources. Keep ngrok.token separate. All state files containing secrets must have mode 0600. Keep state directory mode 0700.
2. From a clean updated main with source and manifests, install the trusted task code. The manual run below publishes to Harbor and can write to GitHub. Wait for the actual digest and promotion commit. Confirm the diff contains only the overlay. The initial all-zero digest and revision are intentional bootstrap values and must be replaced by the promoter before sync.

       make pipeline
       make build-smoke
       make run REVISION="$(git rev-parse HEAD)"
       git pull --ff-only origin main
       make sync-enable
       make listener

3. Run `make ui-open` in a dedicated terminal. Import only the development CA into a dedicated browser profile. Run `make ui-check`. Use a private terminal for `make argo-login`, then rotate the password. Verify [Argo](https://127.0.0.1:18443) login, Synced and Healthy at the promotion commit, [Harbor](https://harbor.test:30443) admin login and private project contents, and the manual run in [Tekton](http://127.0.0.1:19090). Verify the two forwards stop with Ctrl+C, restart after pod replacement and confirm Harbor works without the tunnel.
4. In separate terminals run `make relay` and then `make tunnel`. Confirm [local agent](http://127.0.0.1:4040) and `make ui-check`. Use `make webhook-url` to configure a single signed push webhook. Confirm ping and inspect Recent Deliveries. Keep admin ports local. Stop the tunnel when testing ends.
5. Run `make baseline` before a controlled source commit. Test and commit the change, capture the full source SHA and push only with `git push origin HEAD:refs/heads/main`. Run `make verify REVISION=<source-SHA>` after delivery. Inspect the promotion diff, webhook classification, new ReplicaSet, both pod versions and endpoints. Pull main fast-forward. Repeat with a fresh baseline, a second source change and a documentation commit ending in [skip ci] in one push. Use the final push SHA. Confirm exactly one build and one promotion per source and no bot builds.
6. Exercise [failure and rollback](docs/recovery.md). After tests run `make down`, verify persistence with `make up` and check the retained registry artifacts. Rotate the webhook key at both endpoints together, replace App keys and read tokens individually, reapply affected secrets and revoke old credentials. Back up local state encrypted. Never commit credentials or raw events.

## Acceptance matrix

| Case | Required observation |
|---|---|
| Signed bot only | 204, no build |
| Docs only | 204, no build |
| Manifest only | 204, no build |
| Source | One exact SHA build |
| Mixed push ending in skip marker | One build of the tip |
| Invalid HMAC | 403, no forwarding |
| Rename out of source | Build for deletion side |
| Delete source file | Build |
| Replay | No second forwarding or run |
| Invalid Git range | 503, no accepted record |
| Stale promotion | No desired state change |
| Rollback | Retained digest and revision, zero new runs |

The offline tests use temporary history, a local HTTP server, stubbed upstream and disposable credentials. They cannot establish admission, CNI enforcement, rootless operation, App permissions, real delivery or browser access. See [task evidence](KindOps/tracking/evidence/) before marking anything complete. Manual CI configuration changes require reapplying make pipeline and make listener and repeating the smoke tests.
