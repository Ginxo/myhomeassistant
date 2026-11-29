// Package discovery builds the MQTT topics and Home Assistant MQTT
// Auto-Discovery payloads for the agent.
//
// Design notes:
//   - The Power binary_sensor has NO availability_topic: when the PC is off or
//     suspended HA shows "off" (from the retained OFF / LWT), not "unavailable".
//   - The buttons DO use the status topic as availability, so they are greyed
//     out while the PC cannot receive commands.
package discovery

import (
	"encoding/json"
	"fmt"
)

// Payloads shared by the agent and HA.
const (
	PayloadOn     = "ON"
	PayloadOff    = "OFF"
	PayloadPress  = "PRESS"
	PayloadOnline = "online" // HA birth message on <discovery_prefix>/status
)

// Topics groups every MQTT topic the agent uses.
type Topics struct {
	Status      string // <prefix>/<node_id>/status          (ON/OFF, retained, LWT)
	CmdPowerOff string // <prefix>/<node_id>/command/poweroff (PRESS, never retained)
	CmdSuspend  string // <prefix>/<node_id>/command/suspend  (PRESS, never retained)
	LastBoot    string // <prefix>/<node_id>/last_boot        (RFC 3339, retained)
	HABirth     string // <discovery_prefix>/status           (HA online/offline)
}

// NewTopics derives all topics from the prefixes and node id.
func NewTopics(topicPrefix, nodeID, discoveryPrefix string) Topics {
	base := topicPrefix + "/" + nodeID
	return Topics{
		Status:      base + "/status",
		CmdPowerOff: base + "/command/poweroff",
		CmdSuspend:  base + "/command/suspend",
		LastBoot:    base + "/last_boot",
		HABirth:     discoveryPrefix + "/status",
	}
}

// Params describes the device to announce.
type Params struct {
	NodeID          string
	DiscoveryPrefix string
	DeviceName      string
	SuggestedArea   string
	Version         string
	Topics          Topics
	IncludeLastBoot bool
}

// Message is one retained discovery config message.
type Message struct {
	Topic   string
	Payload []byte
}

// Device is the HA device block shared by all entities.
type Device struct {
	Identifiers   []string `json:"identifiers"`
	Name          string   `json:"name"`
	Manufacturer  string   `json:"manufacturer"`
	Model         string   `json:"model"`
	SWVersion     string   `json:"sw_version,omitempty"`
	SuggestedArea string   `json:"suggested_area,omitempty"`
}

// Origin tells HA which software produced the discovery message.
type Origin struct {
	Name      string `json:"name"`
	SWVersion string `json:"sw_version,omitempty"`
}

// Entity is a superset of the fields used by the supported platforms. Every
// optional field is omitempty so that, in particular, the binary_sensor never
// carries availability keys.
type Entity struct {
	Name                string `json:"name"`
	UniqueID            string `json:"unique_id"`
	DeviceClass         string `json:"device_class,omitempty"`
	EntityCategory      string `json:"entity_category,omitempty"`
	Icon                string `json:"icon,omitempty"`
	StateTopic          string `json:"state_topic,omitempty"`
	PayloadOn           string `json:"payload_on,omitempty"`
	PayloadOff          string `json:"payload_off,omitempty"`
	CommandTopic        string `json:"command_topic,omitempty"`
	PayloadPress        string `json:"payload_press,omitempty"`
	AvailabilityTopic   string `json:"availability_topic,omitempty"`
	PayloadAvailable    string `json:"payload_available,omitempty"`
	PayloadNotAvailable string `json:"payload_not_available,omitempty"`
	QoS                 int    `json:"qos,omitempty"`
	Device              Device `json:"device"`
	Origin              Origin `json:"origin"`
}

// Build returns the retained discovery messages for all entities.
func Build(p Params) ([]Message, error) {
	if p.NodeID == "" || p.DiscoveryPrefix == "" || p.Topics.Status == "" {
		return nil, fmt.Errorf("discovery: incomplete params")
	}

	device := Device{
		Identifiers:   []string{"ha_power_agent_" + p.NodeID},
		Name:          p.DeviceName,
		Manufacturer:  "ha-power-agent",
		Model:         "Linux workstation",
		SWVersion:     p.Version,
		SuggestedArea: p.SuggestedArea,
	}
	origin := Origin{Name: "ha-power-agent", SWVersion: p.Version}

	type item struct {
		component, objectID string
		entity              Entity
	}
	items := []item{
		{"binary_sensor", "power", Entity{
			Name:        "Power",
			DeviceClass: "power",
			StateTopic:  p.Topics.Status,
			PayloadOn:   PayloadOn,
			PayloadOff:  PayloadOff,
			QoS:         1,
		}},
		{"button", "shutdown", Entity{
			Name:                "Shutdown",
			Icon:                "mdi:power",
			CommandTopic:        p.Topics.CmdPowerOff,
			PayloadPress:        PayloadPress,
			AvailabilityTopic:   p.Topics.Status,
			PayloadAvailable:    PayloadOn,
			PayloadNotAvailable: PayloadOff,
			QoS:                 1,
		}},
		{"button", "suspend", Entity{
			Name:                "Suspend",
			Icon:                "mdi:power-sleep",
			CommandTopic:        p.Topics.CmdSuspend,
			PayloadPress:        PayloadPress,
			AvailabilityTopic:   p.Topics.Status,
			PayloadAvailable:    PayloadOn,
			PayloadNotAvailable: PayloadOff,
			QoS:                 1,
		}},
	}
	if p.IncludeLastBoot && p.Topics.LastBoot != "" {
		items = append(items, item{"sensor", "last_boot", Entity{
			Name:           "Last boot",
			DeviceClass:    "timestamp",
			EntityCategory: "diagnostic",
			StateTopic:     p.Topics.LastBoot,
			QoS:            1,
		}})
	}

	msgs := make([]Message, 0, len(items))
	for _, it := range items {
		e := it.entity
		e.UniqueID = p.NodeID + "_" + it.objectID
		e.Device = device
		e.Origin = origin
		payload, err := json.Marshal(e)
		if err != nil {
			return nil, fmt.Errorf("discovery: marshal %s/%s: %w", it.component, it.objectID, err)
		}
		msgs = append(msgs, Message{
			Topic:   fmt.Sprintf("%s/%s/%s/%s/config", p.DiscoveryPrefix, it.component, p.NodeID, it.objectID),
			Payload: payload,
		})
	}
	return msgs, nil
}
