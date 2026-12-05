.PHONY: help init up binary binary-example easy mcp solve-raw solve-pyghidra logs check down clean

help:
	@echo "make init            terraform init"
	@echo "make up              deploy the lab to your sandbox AWS account"
	@echo "make binary          build Stage 1 binary with the live lab key"
	@echo "make binary-example  build with AWS doc example key (no AWS needed)"
	@echo "make easy            build with symbols, -O0 (beginner mode)"
	@echo "make mcp             start pyghidra-mcp on 127.0.0.1:8000"
	@echo "make logs            pull CloudTrail into logs/cloudtrail.ndjson"
	@echo "make check FLAG=...  check a flag"
	@echo "make down            destroy everything (do this when done)"

init:
	terraform -chdir=terraform init

up:
	terraform -chdir=terraform apply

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

logs:
	python3 -I scripts/collect_cloudtrail.py

check:
	scripts/check_flag.sh '$(FLAG)'

down:
	terraform -chdir=terraform destroy
	rm -rf challenge/build

clean:
	rm -rf challenge/build ghidra/projects logs terraform/.build
