# KindOps operator guide

Keep this directory under the application Git root alongside Dockerfile. Use one repository and main only. Back up existing work and secrets separately before integrating into another project. Check existing Kustomize files before editing. Start at 01 for this layout and discard legacy gitops configuration.

## Review workflow

From the root, verify the branch and run the package tests.

    git branch --show-current
    cd KindOps
    python3 -m unittest discover -s tests
    python3 run.py status
    python3 run.py next
    python3 run.py run

The runner needs an authenticated Codex CLI. It selects reasoning effort per task and runs one prompt from the parent directory. Review the diff and tracking/evidence/01.md before running `python3 run.py done 01` yourself. Repeat with the next number. Resolve any blocked checks before marking complete. In interactive mode read AGENTS.md, MONOREPO.md, DASHBOARDS.md and the next numbered prompt. See [ROADMAP](ROADMAP.md).

## Activation

1. Prepare Linux, Docker Engine, Git, Python 3.10+, kind, kubectl, Helm, jq, curl, OpenSSL and ngrok. Run make targets from the Git root. After `make init`, set source to OWNER/REPO, branch to main, domain to the assigned hostname and bot_login and bot_id to the exact GitHub sender login and numeric sender ID. Application and installation IDs are different.
2. Install the GitHub App for this repository alone. Only the promoter gets write access. Branch protection is optional. Existing rules must allow fast-forward promotion. Use separate read-only credentials for relay, checkout and Argo CD.
3. Run the first build manually at a known SHA before enabling the webhook. Verify Harbor digest and promotion commit before enabling Argo CD sync. Start [local dashboards](DASHBOARDS.md).
4. The relay uses a full bare cache at KindOps/.local/source.git with origin https://github.com/OWNER/REPO.git and noninteractive read-only access. It accepts up to 2 MiB and serializes processing. Inspect Recent Deliveries for delays.
5. Run `make tunnel` and create one HTTPS push webhook at /github with JSON, SSL verification and the exact secret shared by KindOps/.local/webhook.secret and github-hook. Verify a ping and two source pushes. Expect one build and one promotion each, zero recursive builds and the new /version on both pods.

See [webhook validation](https://docs.github.com/en/webhooks/using-webhooks/validating-webhook-deliveries), [interceptors](https://tekton.dev/docs/triggers/interceptors/), [Dashboard](https://tekton.dev/docs/dashboard/tutorial/), [Harbor](https://github.com/goharbor/harbor-helm), [Argo CD](https://argo-cd.readthedocs.io/en/stable/user-guide/auto_sync/) and [ngrok inspection](https://ngrok.com/docs/gateway/agent/web-inspection-interface).
