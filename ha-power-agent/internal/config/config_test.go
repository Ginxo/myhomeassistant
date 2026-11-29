package config

import (
	"log/slog"
	"strings"
	"testing"
	"time"
)

func env(m map[string]string) func(string) string { return func(k string) string { return m[k] } }

func TestDefaults(t *testing.T) {
	cfg, err := Load(env(nil))
	if err != nil {
		t.Fatal(err)
	}
	if cfg.BrokerURL != "tcp://192.168.87.42:1883" || cfg.NodeID != "workstation_main" ||
		cfg.SuggestedArea != "Office Room" || cfg.TopicPrefix != "ha-power-agent" ||
		cfg.DiscoveryPrefix != "homeassistant" || cfg.ClientID != "ha-power-agent-workstation_main" ||
		cfg.KeepAlive != 30*time.Second || cfg.DryRun || cfg.LogLevel != slog.LevelInfo {
		t.Fatalf("unexpected defaults: %+v", cfg)
	}
}

func TestOverridesAndPasswordPreserved(t *testing.T) {
	cfg, err := Load(env(map[string]string{
		EnvBrokerURL: "mqtt://broker.lan:1884", EnvUsername: "ha_agent", EnvPassword: " s3cr et ",
		EnvTopicPrefix: "/pc/", EnvDryRun: "true", EnvLogLevel: "debug", EnvKeepAlive: "15",
	}))
	if err != nil {
		t.Fatal(err)
	}
	if cfg.Password != " s3cr et " {
		t.Errorf("password must be kept verbatim, got %q", cfg.Password)
	}
	if cfg.TopicPrefix != "pc" || !cfg.DryRun || cfg.LogLevel != slog.LevelDebug || cfg.KeepAlive != 15*time.Second {
		t.Errorf("unexpected: %+v", cfg)
	}
}

func TestValidationErrors(t *testing.T) {
	cases := map[string]map[string]string{
		"bad node id":       {EnvNodeID: "work station"},
		"wildcard prefix":   {EnvTopicPrefix: "pc/#"},
		"bad scheme":        {EnvBrokerURL: "http://x:1883"},
		"creds in url":      {EnvBrokerURL: "tcp://u:p@x:1883"},
		"password no user":  {EnvPassword: "x"},
		"bad bool":          {EnvDryRun: "maybe"},
		"bad level":         {EnvLogLevel: "verbose"},
		"keepalive too low": {EnvKeepAlive: "1"},
	}
	for name, m := range cases {
		t.Run(name, func(t *testing.T) {
			if _, err := Load(env(m)); err == nil {
				t.Fatalf("expected error for %v", m)
			}
		})
	}
}

func TestErrorDoesNotLeakPassword(t *testing.T) {
	_, err := Load(env(map[string]string{EnvPassword: "topsecret", EnvNodeID: "bad id"}))
	if err == nil || strings.Contains(err.Error(), "topsecret") {
		t.Fatalf("err = %v", err)
	}
}

func TestUsernameAlias(t *testing.T) {
	cfg, err := Load(env(map[string]string{EnvUsernameAlias: "legacy", EnvPassword: "pw"}))
	if err != nil || cfg.Username != "legacy" {
		t.Fatalf("alias: cfg.Username=%q err=%v", cfg.Username, err)
	}
	cfg, err = Load(env(map[string]string{EnvUsername: "new", EnvUsernameAlias: "legacy", EnvPassword: "pw"}))
	if err != nil || cfg.Username != "new" {
		t.Fatalf("MQTT_USERNAME must win: cfg.Username=%q err=%v", cfg.Username, err)
	}
}
