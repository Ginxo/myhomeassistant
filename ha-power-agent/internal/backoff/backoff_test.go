package backoff

import (
	"testing"
	"time"
)

func TestExponentialAndCapped(t *testing.T) {
	b := New(Config{Min: time.Second, Max: 10 * time.Second, Factor: 2, Jitter: 0})
	want := []time.Duration{1, 2, 4, 8, 10, 10}
	for i, w := range want {
		if got := b.Next(); got != w*time.Second {
			t.Fatalf("step %d: got %v want %v", i, got, w*time.Second)
		}
	}
	b.Reset()
	if got := b.Next(); got != time.Second {
		t.Fatalf("after reset: %v", got)
	}
}

func TestJitterBounds(t *testing.T) {
	b := New(Config{Min: time.Second, Max: time.Second, Jitter: 0.2})
	for range 1000 {
		d := b.Next()
		if d < 800*time.Millisecond || d > 1200*time.Millisecond {
			t.Fatalf("jittered delay out of bounds: %v", d)
		}
	}
}

func TestDefaults(t *testing.T) {
	b := New(Config{})
	b.rnd = func() float64 { return 0.5 } // zero jitter offset
	if got := b.Next(); got != time.Second {
		t.Fatalf("default min: %v", got)
	}
	for range 20 {
		b.Next()
	}
	if got := b.Next(); got != 60*time.Second {
		t.Fatalf("default cap: %v", got)
	}
}
