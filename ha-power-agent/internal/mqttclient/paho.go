// Package mqttclient adapts paho.mqtt.golang to the agent.ClientFactory.
package mqttclient

import (
	"log/slog"
	"time"

	mqtt "github.com/eclipse/paho.mqtt.golang"

	"ha-power-agent/internal/agent"
	"ha-power-agent/internal/config"
	"ha-power-agent/internal/discovery"
)

// Options builds the paho options for one client. Exposed for tests.
func Options(cfg config.Config, statusTopic string, h agent.Hooks) *mqtt.ClientOptions {
	o := mqtt.NewClientOptions().
		AddBroker(cfg.BrokerURL).
		SetClientID(cfg.ClientID).
		SetCleanSession(true). // no queued commands replayed after downtime
		SetKeepAlive(cfg.KeepAlive).
		SetPingTimeout(10*time.Second).
		SetConnectTimeout(10*time.Second).
		SetWriteTimeout(5*time.Second).
		SetConnectRetry(false). // initial connect retries are handled by the agent (backoff + ctx)
		SetAutoReconnect(true). // transient drops after a successful connect
		SetMaxReconnectInterval(60*time.Second).
		SetOrderMatters(false).
		// LWT: broker publishes OFF (QoS 1, retained) if we vanish without DISCONNECT.
		SetWill(statusTopic, discovery.PayloadOff, 1, true)

	if cfg.Username != "" {
		o.SetUsername(cfg.Username)
		o.SetPassword(cfg.Password)
	}
	if h.OnConnect != nil {
		o.SetOnConnectHandler(func(c mqtt.Client) { h.OnConnect(c) })
	}
	if h.OnConnectionLost != nil {
		o.SetConnectionLostHandler(func(_ mqtt.Client, err error) { h.OnConnectionLost(err) })
	}
	return o
}

// Factory returns an agent.ClientFactory backed by paho.
func Factory(cfg config.Config, statusTopic string, log *slog.Logger) agent.ClientFactory {
	mqtt.ERROR = slog.NewLogLogger(log.Handler(), slog.LevelError)
	mqtt.CRITICAL = slog.NewLogLogger(log.Handler(), slog.LevelError)
	return func(h agent.Hooks) agent.Client {
		return mqtt.NewClient(Options(cfg, statusTopic, h))
	}
}
