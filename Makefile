.PHONY: test simulate pressure vm local
test:
	docker compose run --rm tests
simulate:
	mkdir -p results
	docker compose run --rm simulation
pressure:
	mkdir -p results
	docker compose --profile pressure run --rm pressure
vm:
	test -f lab/guest.qcow2
	docker compose --profile vm up --build vm
local:
	PYTHONPATH=src python3 -m unittest discover -s tests -v
	PYTHONPATH=src python3 lab/benchmark.py simulate results/simulation.json

.PHONY: matrix
matrix:
	python3 lab/run_matrix.py

.PHONY: probe
probe:
	docker compose run --rm hardware-probe

.PHONY: benchmark-monitor benchmark-monitor-docker
benchmark-monitor:
	mkdir -p reports
	PYTHONPATH=src python3 lab/monitor_benchmark.py > reports/monitor-benchmark.json
benchmark-monitor-docker:
	mkdir -p reports
	docker compose run --rm -T monitor-benchmark > reports/monitor-benchmark-docker.json
