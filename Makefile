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

.PHONY: build-smoke
build-smoke:
	@cd KindOps && python3 -m unittest discover -s tests -p test_digest.py
	@PYTHONPATH=scripts python3 -c 'from config import kube; from pathlib import Path; kube("apply","--dry-run=server","-f","tekton/tasks/build.yaml"); print("OK build admission")'

.PHONY: pipeline run
pipeline:
	@python3 scripts/pipeline.py install
run:
	@python3 scripts/pipeline.py run

.PHONY: sync-enable
sync-enable:
	@python3 scripts/sync.py

.PHONY: listener
listener:
	@python3 scripts/listener.py

.PHONY: relay relay-reset
relay:
	@python3 scripts/relay.py
relay-reset:
	@python3 scripts/relay.py reset

.PHONY: tunnel webhook-url
tunnel:
	@python3 scripts/tunnel.py start
webhook-url:
	@python3 scripts/tunnel.py url

.PHONY: baseline e2e
baseline:
	@python3 scripts/verify.py baseline
e2e:
	@python3 scripts/verify.py e2e

.PHONY: diagnose check-rollback check-failure check-rejection
diagnose:
	@python3 scripts/recovery.py diagnose
check-rollback check-failure check-rejection:
	@python3 scripts/recovery.py $(@:check-%=%)

.PHONY: up down status destroy
up:
	@set -eu; for target in doctor init fetch cluster pki trust harbor registry tekton argocd access-test; do $(MAKE) --no-print-directory $$target; done
down destroy:
	@python3 scripts/lifecycle.py $@
status: ui-status
	@python3 scripts/lifecycle.py status

.PHONY: verify verify-offline
verify-offline: demo-test
	@python3 scripts/audit.py
	@cd KindOps && python3 -m unittest discover -s tests
	@python3 -m unittest discover -s tests/checkout
verify: verify-offline
	@$(MAKE) --no-print-directory doctor
	@$(MAKE) --no-print-directory ui-check
	@$(MAKE) --no-print-directory e2e
