BINARY  := bin/ha-power-agent
VERSION ?= $(shell date -u +%Y.%m.%d)-$(shell git rev-parse --short HEAD 2>/dev/null || echo local)
LDFLAGS := -s -w -buildid= -X main.version=$(VERSION)

.PHONY: build test vet check e2e install uninstall clean

build:
	CGO_ENABLED=0 GOOS=linux go build -trimpath -ldflags '$(LDFLAGS)' -o $(BINARY) ./cmd/ha-power-agent
	@file $(BINARY) | grep -q 'statically linked' && echo "static binary OK: $(BINARY)"

test:
	go test -race -count=1 ./...

vet:
	go vet ./...
	@test -z "$$(gofmt -l .)" || (gofmt -l . && exit 1)

check: vet test build

install: build
	sudo ./scripts/install.sh

uninstall:
	sudo systemctl disable --now ha-power-agent.service || true
	sudo rm -f /usr/local/bin/ha-power-agent /etc/systemd/system/ha-power-agent.service \
	           /etc/polkit-1/rules.d/50-ha-power-agent.rules
	sudo systemctl daemon-reload
	@echo "kept /etc/ha-power-agent (credentials) and user ha-power-agent; remove manually if desired"

clean:
	rm -rf bin

# End-to-end: real binary + system D-Bus + embedded broker on 127.0.0.1:18830 (dry run, nothing is powered off).
e2e: build
	cd e2e && go run . $(CURDIR)/$(BINARY)
