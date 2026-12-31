package main

import (
	"net/http/httptest"
	"testing"
)

func TestVersion(t *testing.T) {
	if revision == "development" {
		revision = "0123456789012345678901234567890123456789"
	}
	for path, want := range map[string]string{"/healthz": "ok", "/version": revision} {
		w := httptest.NewRecorder()
		handler().ServeHTTP(w, httptest.NewRequest("GET", path, nil))
		if w.Code != 200 || w.Body.String() != want || want == "development" {
			t.Fatal(path, w.Body.String())
		}
	}
}
