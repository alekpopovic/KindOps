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
