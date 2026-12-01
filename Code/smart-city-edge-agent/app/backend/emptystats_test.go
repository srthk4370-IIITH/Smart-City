package main

import "testing"

// 2026-12-02 board panic: a re-run of a batched fast-path incident built a prompt for a sensor with no readings;
// ComputeStats did make([]float64, n-1) with n = 0 and the backend died ("makeslice: len out of range").
func TestComputeStatsEmptyWindow(t *testing.T) {
	defer func() {
		if r := recover(); r != nil {
			t.Fatalf("ComputeStats(empty) panicked: %v", r)
		}
	}()
	_ = ComputeStats(nil, 0)
	_ = ComputeStats([]float64{}, 1)
	if s := ComputeStats([]float64{5}, 0); s.MaxJump != 0 {
		t.Fatalf("single reading: max jump %v", s.MaxJump)
	}
}
