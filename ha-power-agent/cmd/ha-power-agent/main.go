// Command ha-power-agent exposes this PC's power state to Home Assistant over
// MQTT Auto-Discovery and executes remote Shutdown / Suspend via logind+polkit.
package main

import (
	"context"
	"flag"
	"fmt"
	"log/slog"
	"os"
	"time"

	"github.com/godbus/dbus/v5"

	"ha-power-agent/internal/agent"
	"ha-power-agent/internal/config"
	"ha-power-agent/internal/discovery"
	"ha-power-agent/internal/logind"
	"ha-power-agent/internal/mqttclient"
	"ha-power-agent/internal/sysinfo"
)

// version is set at build time: -ldflags "-X main.version=..."
var version = "dev"

func main() { os.Exit(run()) }

func run() int {
	showVersion := flag.Bool("version", false, "print version and exit")
	checkConfig := flag.Bool("check-config", false, "validate configuration from the environment and exit")
	flag.Parse()
	if *showVersion {
		fmt.Println(version)
		return 0
	}

	cfg, err := config.Load(os.Getenv)
	// Drop the secret from our environment as soon as it is parsed.
	_ = os.Unsetenv(config.EnvPassword)

	log := newLogger(cfg.LogLevel)
	if err != nil {
		log.Error("invalid configuration", "err", err)
		return 2
	}
	if *checkConfig {
		log.Info("configuration OK", "broker", cfg.BrokerURL, "node_id", cfg.NodeID,
			"topic_prefix", cfg.TopicPrefix, "auth", cfg.Username != "", "dry_run", cfg.DryRun)
		return 0
	}

	ctx, stop := agent.SignalContext(context.Background())
	defer stop()

	conn, err := dbus.ConnectSystemBus(dbus.WithContext(ctx))
	if err != nil {
		log.Error("cannot connect to system D-Bus", "err", err)
		return 1
	}
	defer conn.Close()

	var power agent.PowerController = logind.NewManager(conn)
	if cfg.DryRun {
		power = agent.DryRunPower{Log: log}
	}

	sleep, err := logind.WatchSleep(ctx, conn, log)
	if err != nil {
		log.Error("cannot watch PrepareForSleep", "err", err)
		return 1
	}

	topics := discovery.NewTopics(cfg.TopicPrefix, cfg.NodeID, cfg.DiscoveryPrefix)
	lastBoot := ""
	if bt, err := sysinfo.BootTime(); err == nil {
		lastBoot = bt.Format(time.RFC3339)
	} else {
		log.Warn("boot time unavailable; last_boot sensor disabled", "err", err)
	}

	msgs, err := discovery.Build(discovery.Params{
		NodeID:          cfg.NodeID,
		DiscoveryPrefix: cfg.DiscoveryPrefix,
		DeviceName:      cfg.DeviceName,
		SuggestedArea:   cfg.SuggestedArea,
		Version:         version,
		Topics:          topics,
		IncludeLastBoot: lastBoot != "",
	})
	if err != nil {
		log.Error("cannot build discovery payloads", "err", err)
		return 1
	}

	a, err := agent.New(agent.Options{
		Topics:    topics,
		Discovery: msgs,
		LastBoot:  lastBoot,
		NewClient: mqttclient.Factory(cfg, topics.Status, log),
		Power:     power,
		Sleep:     sleep,
		Logger:    log,
	})
	if err != nil {
		log.Error("cannot create agent", "err", err)
		return 1
	}

	log.Info("ha-power-agent starting", "version", version, "broker", cfg.BrokerURL,
		"node_id", cfg.NodeID, "status_topic", topics.Status, "dry_run", cfg.DryRun)
	if err := a.Run(ctx); err != nil {
		log.Error("agent stopped with error", "err", err)
		return 1
	}
	log.Info("ha-power-agent stopped cleanly")
	return 0
}

// newLogger writes logfmt to stderr; under journald (JOURNAL_STREAM set) the
// timestamp is dropped because the journal already records it.
func newLogger(level slog.Level) *slog.Logger {
	underJournal := os.Getenv("JOURNAL_STREAM") != ""
	return slog.New(slog.NewTextHandler(os.Stderr, &slog.HandlerOptions{
		Level: level,
		ReplaceAttr: func(groups []string, a slog.Attr) slog.Attr {
			if underJournal && len(groups) == 0 && a.Key == slog.TimeKey {
				return slog.Attr{}
			}
			return a
		},
	}))
}
