// Package config loads the agent configuration from environment variables.
//
// systemd injects these variables from /etc/ha-power-agent/env through
// EnvironmentFile=, so secrets never appear in the unit, the binary or argv.
package config

import (
	"errors"
	"fmt"
	"log/slog"
	"net/url"
	"regexp"
	"strconv"
	"strings"
	"time"
)

// Environment variable names.
const (
	EnvBrokerURL       = "MQTT_BROKER"
	EnvUsername        = "MQTT_USER"
	EnvPassword        = "MQTT_PASSWORD"
	EnvClientID        = "MQTT_CLIENT_ID"
	EnvKeepAlive       = "MQTT_KEEPALIVE_SECONDS"
	EnvNodeID          = "NODE_ID"
	EnvTopicPrefix     = "MQTT_PREFIX"
	EnvDiscoveryPrefix = "HA_DISCOVERY_PREFIX"
	EnvDeviceName      = "HA_DEVICE_NAME"
	EnvSuggestedArea   = "HA_SUGGESTED_AREA"
	EnvDryRun          = "AGENT_DRY_RUN"
	EnvLogLevel        = "AGENT_LOG_LEVEL"
)

// Required lists the variables that have no default: everything that
// identifies a broker, an account or a machine must come from the env file.
var Required = []string{
	EnvBrokerURL, EnvUsername, EnvPassword, EnvNodeID,
	EnvTopicPrefix, EnvDeviceName, EnvSuggestedArea,
}

// Defaults for the optional, installation-independent settings.
const (
	DefaultDiscoveryPrefix = "homeassistant"
	DefaultKeepAlive       = 30 * time.Second
)

// Config is the fully validated runtime configuration.
type Config struct {
	BrokerURL       string
	Username        string
	Password        string
	ClientID        string
	KeepAlive       time.Duration
	NodeID          string
	TopicPrefix     string
	DiscoveryPrefix string
	DeviceName      string
	SuggestedArea   string
	DryRun          bool
	LogLevel        slog.Level
}

// Home Assistant requires node_id / object_id to be [a-zA-Z0-9_-].
var idPattern = regexp.MustCompile(`^[A-Za-z0-9_-]+$`)

// Load reads and validates the configuration using getenv (os.Getenv in
// production, a map lookup in tests).
func Load(getenv func(string) string) (Config, error) {
	get := func(key, def string) string {
		if v := strings.TrimSpace(getenv(key)); v != "" {
			return v
		}
		return def
	}

	var missing []string
	for _, key := range Required {
		if strings.TrimSpace(getenv(key)) == "" {
			missing = append(missing, key)
		}
	}
	if len(missing) > 0 {
		return Config{}, fmt.Errorf("missing required environment variables: %s", strings.Join(missing, ", "))
	}

	cfg := Config{
		BrokerURL:       get(EnvBrokerURL, ""),
		Username:        get(EnvUsername, ""),
		Password:        getenv(EnvPassword), // never trimmed: may legitimately contain spaces
		NodeID:          get(EnvNodeID, ""),
		TopicPrefix:     strings.Trim(get(EnvTopicPrefix, ""), "/"),
		DiscoveryPrefix: strings.Trim(get(EnvDiscoveryPrefix, DefaultDiscoveryPrefix), "/"),
		DeviceName:      get(EnvDeviceName, ""),
		SuggestedArea:   get(EnvSuggestedArea, ""),
		KeepAlive:       DefaultKeepAlive,
	}
	cfg.ClientID = get(EnvClientID, "ha-power-agent-"+cfg.NodeID)

	var errs []error

	if u, err := url.Parse(cfg.BrokerURL); err != nil || u.Host == "" {
		errs = append(errs, fmt.Errorf("%s: invalid broker URL %q", EnvBrokerURL, cfg.BrokerURL))
	} else {
		switch u.Scheme {
		case "tcp", "mqtt", "ssl", "tls", "mqtts", "ws", "wss":
		default:
			errs = append(errs, fmt.Errorf("%s: unsupported scheme %q", EnvBrokerURL, u.Scheme))
		}
		if u.User != nil {
			errs = append(errs, fmt.Errorf("%s: credentials must not be embedded in the URL; use %s/%s", EnvBrokerURL, EnvUsername, EnvPassword))
		}
	}

	if !idPattern.MatchString(cfg.NodeID) {
		errs = append(errs, fmt.Errorf("%s: %q must match [A-Za-z0-9_-]+", EnvNodeID, cfg.NodeID))
	}
	for key, topic := range map[string]string{EnvTopicPrefix: cfg.TopicPrefix, EnvDiscoveryPrefix: cfg.DiscoveryPrefix} {
		if topic == "" || strings.ContainsAny(topic, "+#\x00") {
			errs = append(errs, fmt.Errorf("%s: %q must be non-empty and contain no MQTT wildcards", key, topic))
		}
	}
	if v := get(EnvKeepAlive, ""); v != "" {
		n, err := strconv.Atoi(v)
		if err != nil || n < 5 || n > 3600 {
			errs = append(errs, fmt.Errorf("%s: %q must be an integer between 5 and 3600", EnvKeepAlive, v))
		} else {
			cfg.KeepAlive = time.Duration(n) * time.Second
		}
	}

	if v := get(EnvDryRun, ""); v != "" {
		b, err := strconv.ParseBool(v)
		if err != nil {
			errs = append(errs, fmt.Errorf("%s: %q is not a boolean", EnvDryRun, v))
		}
		cfg.DryRun = b
	}

	switch strings.ToLower(get(EnvLogLevel, "info")) {
	case "debug":
		cfg.LogLevel = slog.LevelDebug
	case "info":
		cfg.LogLevel = slog.LevelInfo
	case "warn", "warning":
		cfg.LogLevel = slog.LevelWarn
	case "error":
		cfg.LogLevel = slog.LevelError
	default:
		errs = append(errs, fmt.Errorf("%s: must be debug|info|warn|error", EnvLogLevel))
	}

	return cfg, errors.Join(errs...)
}
