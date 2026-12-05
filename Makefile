.PHONY: help seed up up-local down binary binary-example binary-aws easy mcp \
        solve-raw solve-pyghidra check hunt playthrough \
        aws-init aws-up aws-binary aws-logs aws-down clean

help:
	@echo "LOCAL track (free, no AWS account):"
	@echo "  make up              start the lab in Docker (docker compose up -d)"
	@echo "  make up-local        start the lab with plain Python (no Docker)"
	@echo "  make down            stop the local lab"
	@echo "  make binary          build Stage 1 binary with the local lab key"
	@echo "  make hunt            run the blue-team jq hunts over the logs"
	@echo "  make playthrough     scripted end-to-end self-test (used by CI)"
	@echo ""
	@echo "AWS track (real AWS account; pennies):"
	@echo "  make aws-init        terraform init"
	@echo "  make aws-up          deploy the lab to your sandbox AWS account"
	@echo "  make aws-binary      build Stage 1 binary with the real AWS key"
	@echo "  make aws-logs        pull CloudTrail from S3 into logs/cloudtrail.ndjson"
	@echo "  make aws-down        destroy the AWS lab"
	@echo ""
	@echo "Either track:"
	@echo "  make binary-example  build with AWS doc example key (no lab needed)"
	@echo "  make easy            build with symbols, -O0 (beginner mode)"
	@echo "  make mcp             start pyghidra-mcp for AI-assisted reversing"
	@echo "  make check FLAG=...  check a flag"
	@echo "  make clean           remove build output, logs, and local lab state"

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

# ---- AWS track ----
aws-init:
	terraform -chdir=terraform init

aws-up:
	terraform -chdir=terraform apply

aws-binary:
	AWS=1 scripts/build_challenge.sh

aws-logs:
	python3 -I scripts/collect_cloudtrail.py

aws-down:
	terraform -chdir=terraform destroy
	rm -rf challenge/build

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
