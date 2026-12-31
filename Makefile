.PHONY: doctor
doctor:
	@bash scripts/doctor.sh

.PHONY: init
init:
	@python3 scripts/config.py
