# Getting started — a one-page checklist

Everything runs on your own machine. **No AWS account, no credit card, no
cost.** Follow this top to bottom.

---

## Track A — Stage 1 offline (5 minutes)

Get the first flag by reversing a program. No cloud needed at all.

- [ ] Clone and enter the repo:
  ```bash
  git clone https://github.com/sarasignedin/cloud-ctf-lab.git
  cd cloud-ctf-lab
  ```
- [ ] Install Ghidra + Java 21 (see [docs/setup.md](docs/setup.md#install-ghidra-for-stage-1))
      and a C compiler if you don't have one.
- [ ] Build the practice binary (fake key, fully offline):
  ```bash
  make binary-example
  ```
- [ ] Reverse it in Ghidra: open [docs/stage1-ghidra.md](docs/stage1-ghidra.md)
      and work the hints one at a time.
- [ ] Check your flag:
  ```bash
  make check FLAG='FLAG{ghidra-found-me-...}'
  ```
- [ ] **Bonus:** do it again with an AI agent driving Ghidra —
      [docs/pyghidra-mcp.md](docs/pyghidra-mcp.md).

Stuck? [solutions/WALKTHROUGH.md](solutions/WALKTHROUGH.md) has every answer.

---

## Track B — the full cloud lab (~1 hour)

### Start the mini-cloud

- [ ] Install **Docker** (free) — or skip Docker and use plain Python.
      See [docs/setup.md](docs/setup.md).
- [ ] Start it and build the real Stage 1 binary:
  ```bash
  make up          # Docker  (or: make up-local in its own terminal)
  make binary
  ```

### Play

- [ ] Reverse the binary to recover the key: [docs/stage1-ghidra.md](docs/stage1-ghidra.md)
- [ ] Attacker, stages 2–4 (with `labctl`): [docs/red-team.md](docs/red-team.md)
- [ ] Switch sides and hunt yourself: [docs/blue-team.md](docs/blue-team.md)
- [ ] Bonus AWS hunting on free real data: [splunk/botsv3.md](splunk/botsv3.md)

### Stop / reset

- [ ] Stop the lab when you're done:
  ```bash
  make down
  ```
- [ ] Wipe generated flags, logs, and build output (fresh start next time):
  ```bash
  make clean
  ```

---

## Track C — real AWS (optional, pennies)

Want to run against genuine AWS instead of the simulator? Full steps in
[docs/aws-track.md](docs/aws-track.md). The short version:

- [ ] New AWS account on the Free plan, with a `ctf-admin` CLI profile.
- [ ] Deploy and build:
  ```bash
  cp terraform/terraform.tfvars.example terraform/terraform.tfvars   # set your email
  make aws-init && make aws-up && make aws-binary
  ```
- [ ] Play stages 2–4 with the real `aws` CLI; `make aws-logs` for the blue team.
- [ ] Tear down when done: `make aws-down`.

Cost is pennies (no EC2/NAT; a $1 budget alert is deployed). Details:
[docs/safety-and-cost.md](docs/safety-and-cost.md).

---

## Is any of this going to cost money?

The **local track** is completely free — no cloud account, nothing runs off
your machine. Docker Desktop is free for personal use; Docker Engine on Linux
is free and open source. No Docker? `make up-local` runs it with plain Python.

The **AWS track** (optional) needs an account with a card, but the lab itself
costs pennies and a $1 budget alert warns you if anything climbs.

## Verify everything works

Run the built-in self-test any time — it plays all four stages
automatically and checks the logs:

```bash
make playthrough
```

## Sharing

Send someone the repo. They run `make up && make binary` and get their own
randomized flags. Nobody needs an account and nothing costs anything.

## Safety reminder

The binary in `challenge/build/` and the file `cloud-sim/state.json` hold
your lab's key and answer flags (both git-ignored). The lab only talks to the
simulator on your own machine.

---

## Quick command reference

| Command | What it does |
|---|---|
| `make up` / `make down` | start / stop the mini-cloud (Docker) |
| `make up-local` | start it with plain Python |
| `make binary-example` | build Stage 1 with a fake key (offline) |
| `make binary` | build Stage 1 with your real lab key |
| `make easy` | easier-to-read build for Ghidra beginners |
| `make mcp` | start pyghidra-mcp for AI-assisted reversing |
| `make check FLAG='...'` | check a flag |
| `make hunt` | run the blue-team log hunts |
| `make playthrough` | end-to-end self-test |
| `make clean` | remove generated files |
