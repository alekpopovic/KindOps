.PHONY: doctor
doctor:
	@bash scripts/doctor.sh

.PHONY: init
init:
	@python3 scripts/config.py

.PHONY: fetch
fetch:
	@python3 scripts/fetch.py

.PHONY: cluster
cluster:
	@bash scripts/cluster.sh

.PHONY: pki trust
pki:
	@bash scripts/pki.sh
trust:
	@python3 scripts/trust.py

.PHONY: harbor
harbor:
	@python3 scripts/harbor.py

.PHONY: registry
registry:
	@python3 scripts/registry.py

.PHONY: tekton
tekton:
	@python3 scripts/controllers.py

.PHONY: argocd ui ui-open ui-status ui-check argo-login
argocd:
	@python3 scripts/ui.py install
ui:
	@python3 KindOps/dashboards.py
ui-open:
	@python3 KindOps/dashboards.py --open
ui-status:
	@python3 KindOps/dashboards.py --status
ui-check:
	@python3 scripts/ui.py check
argo-login:
	@python3 scripts/ui.py login

.PHONY: access-test
access-test:
	@python3 scripts/access.py

.PHONY: demo-test
demo-test:
	@env -u GOROOT CGO_ENABLED=0 go test -ldflags "-X main.revision=$$(git rev-parse HEAD)" ./...
