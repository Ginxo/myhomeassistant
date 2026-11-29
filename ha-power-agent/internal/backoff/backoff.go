// Package backoff implements capped exponential backoff with jitter.
package backoff

import (
	"math/rand/v2"
	"time"
)

// Config tunes the backoff. Zero values are replaced by sane defaults.
type Config struct {
	Min    time.Duration // first delay (default 1s)
	Max    time.Duration // cap (default 60s)
	Factor float64       // multiplier per attempt (default 2)
	Jitter float64       // +/- fraction applied to each delay, 0..1 (default 0.2)
}

// Backoff is not safe for concurrent use.
type Backoff struct {
	cfg  Config
	next time.Duration
	rnd  func() float64 // [0,1), injectable for tests
}

// New returns a Backoff with defaults applied.
func New(cfg Config) *Backoff {
	if cfg.Min <= 0 {
		cfg.Min = time.Second
	}
	if cfg.Max < cfg.Min {
		cfg.Max = 60 * time.Second
		if cfg.Max < cfg.Min {
			cfg.Max = cfg.Min
		}
	}
	if cfg.Factor < 1 {
		cfg.Factor = 2
	}
	if cfg.Jitter < 0 || cfg.Jitter > 1 {
		cfg.Jitter = 0.2
	}
	return &Backoff{cfg: cfg, next: cfg.Min, rnd: rand.Float64}
}

// Next returns the delay before the next attempt and advances the state.
func (b *Backoff) Next() time.Duration {
	base := b.next
	grown := time.Duration(float64(b.next) * b.cfg.Factor)
	if grown > b.cfg.Max || grown <= 0 { // <= 0 guards overflow
		grown = b.cfg.Max
	}
	b.next = grown

	if b.cfg.Jitter == 0 {
		return base
	}
	delta := (b.rnd()*2 - 1) * b.cfg.Jitter * float64(base) // [-j, +j) * base
	d := time.Duration(float64(base) + delta)
	if d < 0 {
		d = 0
	}
	return d
}

// Reset restarts the sequence from Min.
func (b *Backoff) Reset() { b.next = b.cfg.Min }
