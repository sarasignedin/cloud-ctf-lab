.PHONY: help seed up up-local down logs-clean binary binary-example easy mcp \
        solve-raw solve-pyghidra check hunt playthrough clean

help:
	@echo "make up              start the lab in Docker (docker compose up -d)"
	@echo "make up-local        start the lab with plain Python (no Docker)"
	@echo "make down            stop the lab"
	@echo "make seed            create randomized flags/keys (cloud-sim/state.json)"
	@echo "make binary          build Stage 1 binary with the lab key"
	@echo "make binary-example  build with AWS doc example key (no lab needed)"
	@echo "make easy            build with symbols, -O0 (beginner mode)"
	@echo "make mcp             start pyghidra-mcp for AI-assisted reversing"
	@echo "make check FLAG=...  check a flag"
	@echo "make hunt            run the blue-team jq hunts over the logs"
	@echo "make playthrough     scripted end-to-end self-test (used by CI)"
	@echo "make clean           remove build output, logs, and lab state"

seed:
	python3 -I scripts/seed.py

up: seed
	docker compose up -d --build
	@echo "lab running at http://127.0.0.1:8099  (stop with: make down)"

up-local: seed
	@echo "starting mini-cloud with Python on http://127.0.0.1:8099 (Ctrl-C to stop)"
	python3 cloud-sim/server.py

down:
	- docker compose down

binary:
	scripts/build_challenge.sh

binary-example:
	scripts/build_challenge.sh --example

easy:
	EASY=1 scripts/build_challenge.sh

mcp:
	scripts/start_pyghidra_mcp.sh

solve-raw:
	python3 -I solutions/extract_keys.py challenge/build/pk-updater

solve-pyghidra:
	python3 -I solutions/pyghidra_solve.py challenge/build/pk-updater

check:
	scripts/check_flag.sh '$(FLAG)'

hunt:
	splunk/jq-hunts.sh logs/cloudtrail.ndjson

playthrough:
	scripts/playthrough.sh

clean:
	- docker compose down
	rm -rf challenge/build ghidra/projects logs cloud-sim/state.json .labctl
