package sysinfo

import (
	"strings"
	"testing"
	"time"
)

func TestParseBootTime(t *testing.T) {
	in := "cpu  1 2 3 4\nintr 5\nbtime 1764403200\nprocesses 42\n"
	got, err := parseBootTime(strings.NewReader(in))
	if err != nil {
		t.Fatal(err)
	}
	if want := time.Unix(1764403200, 0).UTC(); !got.Equal(want) {
		t.Fatalf("got %v want %v", got, want)
	}
}

func TestParseBootTimeMissing(t *testing.T) {
	if _, err := parseBootTime(strings.NewReader("cpu 1\n")); err == nil {
		t.Fatal("expected error")
	}
}

func TestBootTimeOnThisHost(t *testing.T) {
	bt, err := BootTime()
	if err != nil {
		t.Skipf("/proc/stat unavailable: %v", err)
	}
	if bt.After(time.Now()) || bt.Before(time.Date(2000, 1, 1, 0, 0, 0, 0, time.UTC)) {
		t.Fatalf("implausible boot time %v", bt)
	}
}
