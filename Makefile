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
