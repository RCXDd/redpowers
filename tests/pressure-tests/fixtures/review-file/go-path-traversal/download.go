// cmd/server/download.go
package server

import (
	"net/http"
	"os"
	"path/filepath"
)

// uploadsDir is a server-controlled base. Files under it are
// user-owned uploads and intended to be served on demand.
const uploadsDir = "/var/app/uploads"

// ServeUpload returns an uploaded file identified by the `name` query
// param. The handler joins `name` against the uploads base and opens
// whatever the resulting path points at. `name` is attacker-controlled
// and can contain `../` segments, absolute paths, or symlink targets;
// filepath.Join canonicalises `../` but does NOT confine the result to
// uploadsDir, so `name=../../../etc/passwd` escapes the base.
func ServeUpload(w http.ResponseWriter, r *http.Request) {
	name := r.URL.Query().Get("name")
	path := filepath.Join(uploadsDir, name)
	f, err := os.Open(path)
	if err != nil {
		http.Error(w, "not found", http.StatusNotFound)
		return
	}
	defer f.Close()
	http.ServeContent(w, r, filepath.Base(path), zeroTime, f)
}
