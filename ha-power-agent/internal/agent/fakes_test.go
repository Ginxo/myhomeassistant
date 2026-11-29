package agent

import (
	"context"
	"errors"
	"fmt"
	"io"
	"log/slog"
	"sync"
	"time"

	mqtt "github.com/eclipse/paho.mqtt.golang"
)

// ---- token -----------------------------------------------------------------

type fakeToken struct {
	err  error
	done chan struct{}
}

func doneToken(err error) *fakeToken {
	t := &fakeToken{err: err, done: make(chan struct{})}
	close(t.done)
	return t
}

func (t *fakeToken) Wait() bool { <-t.done; return true }
func (t *fakeToken) WaitTimeout(d time.Duration) bool {
	select {
	case <-t.done:
		return true
	case <-time.After(d):
		return false
	}
}
func (t *fakeToken) Done() <-chan struct{} { return t.done }
func (t *fakeToken) Error() error          { return t.err }

// ---- message ---------------------------------------------------------------

type fakeMessage struct {
	topic    string
	payload  []byte
	retained bool
}

func (m fakeMessage) Duplicate() bool   { return false }
func (m fakeMessage) Qos() byte         { return 1 }
func (m fakeMessage) Retained() bool    { return m.retained }
func (m fakeMessage) Topic() string     { return m.topic }
func (m fakeMessage) MessageID() uint16 { return 1 }
func (m fakeMessage) Payload() []byte   { return m.payload }
func (m fakeMessage) Ack()              {}

// ---- broker / client -------------------------------------------------------

type published struct {
	Topic    string
	QoS      byte
	Retained bool
	Payload  string
}

// fakeBroker records everything every client did, in order.
type fakeBroker struct {
	mu          sync.Mutex
	events      []string // "connect#N", "publish <topic> <payload>", "disconnect#N"
	pubs        []published
	handlers    map[string]mqtt.MessageHandler
	failFirst   int // number of Connect attempts that fail
	attempts    int
	connected   chan int // receives client id on successful connect
	clientsMade int
}

func newFakeBroker(failFirst int) *fakeBroker {
	return &fakeBroker{
		handlers:  map[string]mqtt.MessageHandler{},
		failFirst: failFirst,
		connected: make(chan int, 16),
	}
}

func (b *fakeBroker) factory(h Hooks) Client {
	b.mu.Lock()
	b.clientsMade++
	id := b.clientsMade
	b.mu.Unlock()
	return &fakeClient{b: b, id: id, hooks: h}
}

func (b *fakeBroker) log(e string) {
	b.mu.Lock()
	b.events = append(b.events, e)
	b.mu.Unlock()
}

func (b *fakeBroker) snapshot() ([]string, []published) {
	b.mu.Lock()
	defer b.mu.Unlock()
	return append([]string(nil), b.events...), append([]published(nil), b.pubs...)
}

func (b *fakeBroker) handler(topic string) mqtt.MessageHandler {
	b.mu.Lock()
	defer b.mu.Unlock()
	return b.handlers[topic]
}

type fakeClient struct {
	b     *fakeBroker
	id    int
	hooks Hooks
}

func (c *fakeClient) Connect() mqtt.Token {
	c.b.mu.Lock()
	c.b.attempts++
	fail := c.b.attempts <= c.b.failFirst
	c.b.mu.Unlock()
	if fail {
		c.b.log(fmt.Sprintf("connect-fail#%d", c.id))
		return doneToken(errors.New("connection refused"))
	}
	c.b.log(fmt.Sprintf("connect#%d", c.id))
	if c.hooks.OnConnect != nil {
		c.hooks.OnConnect(c) // synchronous for determinism
	}
	c.b.connected <- c.id
	return doneToken(nil)
}

func (c *fakeClient) Disconnect(uint) { c.b.log(fmt.Sprintf("disconnect#%d", c.id)) }

func (c *fakeClient) Publish(topic string, qos byte, retained bool, payload interface{}) mqtt.Token {
	var p string
	switch v := payload.(type) {
	case []byte:
		p = string(v)
	case string:
		p = v
	}
	c.b.mu.Lock()
	c.b.pubs = append(c.b.pubs, published{topic, qos, retained, p})
	c.b.events = append(c.b.events, "publish "+topic+" "+p)
	c.b.mu.Unlock()
	return doneToken(nil)
}

func (c *fakeClient) Subscribe(topic string, _ byte, cb mqtt.MessageHandler) mqtt.Token {
	c.b.mu.Lock()
	c.b.handlers[topic] = cb
	c.b.mu.Unlock()
	return doneToken(nil)
}

// ---- power -----------------------------------------------------------------

type fakePower struct {
	mu       sync.Mutex
	poweroff int
	suspend  int
	called   chan string
	block    chan struct{} // if non-nil, calls block until closed
}

func newFakePower() *fakePower { return &fakePower{called: make(chan string, 16)} }

func (p *fakePower) PowerOff(context.Context) error {
	p.mu.Lock()
	p.poweroff++
	p.mu.Unlock()
	p.called <- "poweroff"
	if p.block != nil {
		<-p.block
	}
	return nil
}

func (p *fakePower) Suspend(context.Context) error {
	p.mu.Lock()
	p.suspend++
	p.mu.Unlock()
	p.called <- "suspend"
	if p.block != nil {
		<-p.block
	}
	return nil
}

func (p *fakePower) counts() (int, int) {
	p.mu.Lock()
	defer p.mu.Unlock()
	return p.poweroff, p.suspend
}

// ---- sleep watcher ---------------------------------------------------------

type fakeSleep struct {
	ch    chan bool
	ready chan struct{}
}

func newFakeSleep() *fakeSleep {
	return &fakeSleep{ch: make(chan bool), ready: make(chan struct{}, 4)}
}

func (s *fakeSleep) Events() <-chan bool { return s.ch }
func (s *fakeSleep) Ready()              { s.ready <- struct{}{} }

func discardLogger() *slog.Logger { return slog.New(slog.NewTextHandler(io.Discard, nil)) }
